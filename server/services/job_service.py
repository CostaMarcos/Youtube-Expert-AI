"""
Serviço de Jobs — cache em memória + regras de status.

Responsabilidade: manter o estado dos jobs em cache (leitura rápida)
e delegar a persistência ao JobRepository.
"""

from __future__ import annotations

import threading
import uuid
from datetime import datetime, timezone
from typing import Any

from api.models import JobResponse, JobStatus
from repositories.job_repository import job_repository


class JobService:
    """Gerencia o ciclo de vida dos jobs com cache thread-safe e persistência via repositório."""

    def __init__(self) -> None:
        self._cache: dict[str, JobResponse] = {}
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # Bootstrap
    # ------------------------------------------------------------------

    async def load_from_db(self) -> None:
        """Popula o cache com todos os jobs persistidos no MongoDB."""
        jobs = await job_repository.find_all()
        with self._lock:
            for job in jobs:
                self._cache[job.job_id] = job
        if jobs:
            print(f"📦 {len(jobs)} job(s) carregado(s) do MongoDB para o cache.")

    # ------------------------------------------------------------------
    # Escrita
    # ------------------------------------------------------------------

    async def create(self, channel_url: str) -> JobResponse:
        """Cria um novo job com status 'queued', persiste e adiciona ao cache."""
        job = JobResponse(
            job_id=str(uuid.uuid4()),
            status=JobStatus.queued,
            channel_url=channel_url,
            created_at=datetime.now(timezone.utc),
        )
        await job_repository.insert(job)
        with self._lock:
            self._cache[job.job_id] = job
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
        """Aplica campos no cache e delega o $set ao repositório."""
        with self._lock:
            job = self._cache.get(job_id)
            if not job:
                return
            self._cache[job_id] = job.model_copy(update=fields)

        await job_repository.update(job_id, fields)

    # ------------------------------------------------------------------
    # Leitura
    # ------------------------------------------------------------------

    def get(self, job_id: str) -> JobResponse | None:
        return self._cache.get(job_id)

    def all(self) -> list[JobResponse]:
        with self._lock:
            return list(self._cache.values())

    async def delete(self, job_id: str) -> bool:
        """Remove o job do cache e do banco. Retorna False se não existir."""
        with self._lock:
            if job_id not in self._cache:
                return False
            del self._cache[job_id]
        return await job_repository.delete(job_id)


job_service = JobService()
