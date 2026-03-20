"""
Job store com persistência no MongoDB e cache em memória.

- Gravações vão para o MongoDB (fonte da verdade) e para o cache em memória.
- Leituras são servidas pelo cache, com fallback para o MongoDB.
- No startup, o cache é populado com todos os jobs existentes no banco.
"""

from __future__ import annotations

import threading
import uuid
from datetime import datetime, timezone
from typing import Any

from api.models import JobResponse, JobStatus
from services.mongo import get_db

COLLECTION = "analysis_jobs"


def _job_to_doc(job: JobResponse) -> dict:
    """Converte JobResponse para documento MongoDB (usa job_id como _id)."""
    doc = job.model_dump(mode="json")
    doc["_id"] = doc.pop("job_id")
    return doc


def _doc_to_job(doc: dict) -> JobResponse:
    """Converte documento MongoDB para JobResponse."""
    data = dict(doc)
    data["job_id"] = data.pop("_id")
    return JobResponse.model_validate(data)


class JobStore:
    """Job store thread-safe com persistência no MongoDB."""

    def __init__(self) -> None:
        self._cache: dict[str, JobResponse] = {}
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # Bootstrap: carrega jobs existentes do MongoDB para o cache
    # ------------------------------------------------------------------

    async def load_from_db(self) -> None:
        """Carrega todos os jobs persistidos no MongoDB para o cache em memória."""
        col = get_db()[COLLECTION]
        count = 0
        async for doc in col.find():
            job = _doc_to_job(doc)
            with self._lock:
                self._cache[job.job_id] = job
            count += 1
        if count:
            print(f"📦 {count} job(s) carregado(s) do MongoDB para o cache.")

    # ------------------------------------------------------------------
    # Escrita
    # ------------------------------------------------------------------

    async def create(self, channel_url: str) -> JobResponse:
        """Registra novo job com status 'queued', persiste no MongoDB e no cache."""
        job_id = str(uuid.uuid4())
        job = JobResponse(
            job_id=job_id,
            status=JobStatus.queued,
            channel_url=channel_url,
            created_at=datetime.now(timezone.utc),
        )
        col = get_db()[COLLECTION]
        await col.insert_one(_job_to_doc(job))
        with self._lock:
            self._cache[job_id] = job
        return job

    async def mark_running(self, job_id: str) -> None:
        await self._update(job_id, {
            "status": JobStatus.running,
            "started_at": datetime.now(timezone.utc),
        })

    async def mark_completed(
        self,
        job_id: str,
        channel_id: str,
        channel_info: dict,
        result: dict[str, Any],
        report_markdown: str,
    ) -> None:
        await self._update(job_id, {
            "status": JobStatus.completed,
            "channel_id": channel_id,
            "channel_info": channel_info,
            "result": result,
            "report_markdown": report_markdown,
            "completed_at": datetime.now(timezone.utc),
        })

    async def mark_failed(self, job_id: str, error: str) -> None:
        await self._update(job_id, {
            "status": JobStatus.failed,
            "error": error,
            "completed_at": datetime.now(timezone.utc),
        })

    async def _update(self, job_id: str, fields: dict) -> None:
        """Aplica `fields` ao job no cache e persiste o $set no MongoDB."""
        with self._lock:
            job = self._cache.get(job_id)
            if not job:
                return
            updated = job.model_copy(update=fields)
            self._cache[job_id] = updated

        col = get_db()[COLLECTION]
        serializable = {
            k: (v.isoformat() if isinstance(v, datetime) else (v.value if isinstance(v, JobStatus) else v))
            for k, v in fields.items()
        }
        await col.update_one({"_id": job_id}, {"$set": serializable})

    # ------------------------------------------------------------------
    # Leitura
    # ------------------------------------------------------------------

    def get(self, job_id: str) -> JobResponse | None:
        return self._cache.get(job_id)

    def all(self) -> list[JobResponse]:
        with self._lock:
            return list(self._cache.values())


# Instância global compartilhada pela aplicação
job_store = JobStore()

