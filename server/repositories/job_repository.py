"""
Repositório de jobs de análise — CRUD no MongoDB.

Responsabilidade exclusiva: persistência dos documentos na coleção `analysis_jobs`.
Nenhuma lógica de negócio ou cache aqui.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from api.models import JobResponse, JobStatus
from repositories.mongo import get_db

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


class JobRepository:
    """Operações de persistência para a coleção analysis_jobs."""

    async def insert(self, job: JobResponse) -> None:
        """Persiste um novo job no banco."""
        col = get_db()[COLLECTION]
        await col.insert_one(_job_to_doc(job))

    async def update(self, job_id: str, fields: dict[str, Any]) -> None:
        """Aplica um $set parcial no documento do job."""
        col = get_db()[COLLECTION]
        serializable = {
            k: (v.isoformat() if isinstance(v, datetime) else (v.value if isinstance(v, JobStatus) else v))
            for k, v in fields.items()
        }
        await col.update_one({"_id": job_id}, {"$set": serializable})

    async def find_all(self) -> list[JobResponse]:
        """Retorna todos os jobs persistidos."""
        col = get_db()[COLLECTION]
        jobs: list[JobResponse] = []
        async for doc in col.find():
            jobs.append(_doc_to_job(doc))
        return jobs

    async def find_completed(self) -> list[JobResponse]:
        """Retorna apenas jobs com status 'completed'."""
        col = get_db()[COLLECTION]
        jobs: list[JobResponse] = []
        async for doc in col.find({"status": "completed"}):
            jobs.append(_doc_to_job(doc))
        return jobs

    async def delete(self, job_id: str) -> bool:
        """Remove o job pelo ID. Retorna True se encontrado e removido."""
        col = get_db()[COLLECTION]
        result = await col.delete_one({"_id": job_id})
        return result.deleted_count > 0


job_repository = JobRepository()


