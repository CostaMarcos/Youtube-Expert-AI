"""
Modelos Pydantic para request/response da API de análise de canais do YouTube.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class JobStatus(str, Enum):
    queued = "queued"
    running = "running"
    completed = "completed"
    failed = "failed"


# ---------------------------------------------------------------------------
# Request
# ---------------------------------------------------------------------------

class AnalyzeRequest(BaseModel):
    channel_url: str = Field(
        ...,
        description="URL ou ID do canal do YouTube. Aceita: UCxxxxxx, @nomedocanal, https://youtube.com/@canal",
        examples=["@GutoGalego", "https://youtube.com/@GutoGalego", "UCxxxxxxxxxxxxxxxxxxxxxx"],
    )

    @field_validator("channel_url")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        return v.strip()


# ---------------------------------------------------------------------------
# Response: job criado
# ---------------------------------------------------------------------------

class JobCreatedResponse(BaseModel):
    job_id: str
    status: JobStatus
    channel_url: str
    message: str = "Análise iniciada. Use GET /api/analyze/{job_id} para acompanhar."


# ---------------------------------------------------------------------------
# Response: status/resultado do job
# ---------------------------------------------------------------------------

class JobResponse(BaseModel):
    job_id: str
    status: JobStatus
    channel_url: str
    channel_id: str | None = None
    result: dict[str, Any] | None = Field(
        default=None,
        description="Resultado estruturado da análise (populado quando status=completed)",
    )
    report_markdown: str | None = Field(
        default=None,
        description="Relatório completo em Markdown (populado quando status=completed)",
    )
    error: str | None = None
    channel_info: dict[str, Any] | None = None
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None


# ---------------------------------------------------------------------------
# Response: listagem de jobs
# ---------------------------------------------------------------------------

class JobListResponse(BaseModel):
    total: int
    jobs: list[JobResponse]


# ---------------------------------------------------------------------------
# Response: canais analisados (completed)
# ---------------------------------------------------------------------------

class ChannelSummary(BaseModel):
    job_id: str
    channel_url: str
    channel_id: str | None = None
    completed_at: datetime | None = None
    channel_info: dict[str, Any] | None = None


class ChannelListResponse(BaseModel):
    total: int
    channels: list[ChannelSummary]
