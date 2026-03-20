"""
API FastAPI para análise de canais do YouTube via agents LangGraph.

Endpoints:
    GET  /health                  → status da aplicação
    POST /api/analyze             → inicia análise de um canal (retorna job_id)
    GET  /api/analyze/{job_id}    → consulta status/resultado de um job
    GET  /api/jobs                → lista todos os jobs
    GET  /api/channels            → lista canais com análise concluída
"""

from __future__ import annotations

import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from api.models import (
    AnalyzeRequest,
    ChannelListResponse,
    ChannelSummary,
    JobCreatedResponse,
    JobListResponse,
    JobResponse,
)
from repositories.mongo import connect_db, disconnect_db
from repositories.job_repository import job_repository
from services.job_service import job_service
from services.analysis_service import get_graph, run_analysis


# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI):
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    await connect_db(mongo_uri)
    await job_service.load_from_db()

    # Pré-aquece o grafo no startup para evitar latência no primeiro request
    await asyncio.to_thread(get_graph)

    yield

    await disconnect_db()


app = FastAPI(
    title="YouTube Channel Analyzer",
    description="Analisa canais do YouTube com agents LangGraph e gera insumos para criação de vídeos.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@app.get("/health", tags=["Infra"])
async def health():
    return {"status": "ok", "jobs_tracked": len(job_service.all())}


@app.post(
    "/api/analyze",
    response_model=JobCreatedResponse,
    status_code=202,
    tags=["Análise"],
    summary="Inicia a análise de um canal do YouTube",
)
async def start_analysis(request: AnalyzeRequest):
    """
    Dispara a análise em background e retorna imediatamente com um `job_id`.

    Use **GET /api/analyze/{job_id}** para acompanhar o progresso e obter o resultado.
    """
    job = await job_service.create(channel_url=request.channel_url)
    asyncio.create_task(run_analysis(job.job_id, request.channel_url))
    return JobCreatedResponse(
        job_id=job.job_id,
        status=job.status,
        channel_url=job.channel_url,
    )


@app.delete(
    "/api/analyze/{job_id}",
    status_code=204,
    tags=["Análise"],
    summary="Remove uma análise",
)
async def delete_analysis(job_id: str):
    """Remove o job do cache e do banco de dados."""
    deleted = await job_service.delete(job_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' não encontrado.")


@app.get(
    "/api/analyze/{job_id}",
    response_model=JobResponse,
    tags=["Análise"],
    summary="Consulta o status e resultado de um job",
)
async def get_analysis(job_id: str):
    """
    Retorna o status atual do job. Quando `status == "completed"`,
    o campo `result` contém os dados estruturados da análise.
    """
    job = job_service.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' não encontrado.")
    return job


@app.get(
    "/api/jobs",
    response_model=JobListResponse,
    tags=["Análise"],
    summary="Lista todos os jobs de análise",
)
async def list_jobs():
    jobs = job_service.all()
    return JobListResponse(total=len(jobs), jobs=jobs)


@app.get(
    "/api/channels",
    response_model=ChannelListResponse,
    tags=["Análise"],
    summary="Lista canais com análise concluída",
)
async def list_completed_channels():
    """
    Retorna todos os canais cujos jobs foram concluídos com `status == "completed"`.
    """
    completed = await job_repository.find_completed()
    channels = [
        ChannelSummary(
            job_id=job.job_id,
            channel_url=job.channel_url,
            channel_id=job.channel_id,
            completed_at=job.completed_at,
            channel_info=job.channel_info,
        )
        for job in completed
    ]
    return ChannelListResponse(total=len(channels), channels=channels)
