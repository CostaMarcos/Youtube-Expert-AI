"""
Job store em memória para rastrear execuções da análise de canal.

Em produção, substitua por Redis ou banco de dados para persistência entre restarts.
"""

from __future__ import annotations

import threading
import uuid
from datetime import datetime, timezone
from typing import Any

from api.models import JobResponse, JobStatus


class JobStore:
    """Thread-safe store de jobs em memória."""

    def __init__(self) -> None:
        self._jobs: dict[str, JobResponse] = {}
        self._lock = threading.Lock()

    def create(self, channel_url: str) -> JobResponse:
        """Registra um novo job com status 'queued' e retorna o objeto criado."""
        job_id = str(uuid.uuid4())
        job = JobResponse(
            job_id=job_id,
            status=JobStatus.queued,
            channel_url=channel_url,
            created_at=datetime.now(timezone.utc),
        )
        with self._lock:
            self._jobs[job_id] = job
        return job

    def get(self, job_id: str) -> JobResponse | None:
        return self._jobs.get(job_id)

    def all(self) -> list[JobResponse]:
        with self._lock:
            return list(self._jobs.values())

    def mark_running(self, job_id: str) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job:
                self._jobs[job_id] = job.model_copy(update={
                    "status": JobStatus.running,
                    "started_at": datetime.now(timezone.utc),
                })

    def mark_completed(
        self,
        job_id: str,
        channel_id: str,
        result: dict[str, Any],
        output_files: dict[str, str],
    ) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job:
                self._jobs[job_id] = job.model_copy(update={
                    "status": JobStatus.completed,
                    "channel_id": channel_id,
                    "result": result,
                    "output_files": output_files,
                    "completed_at": datetime.now(timezone.utc),
                })

    def mark_failed(self, job_id: str, error: str) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job:
                self._jobs[job_id] = job.model_copy(update={
                    "status": JobStatus.failed,
                    "error": error,
                    "completed_at": datetime.now(timezone.utc),
                })


# Instância global compartilhada pela aplicação
job_store = JobStore()
