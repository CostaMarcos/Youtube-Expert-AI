"""
API FastAPI para análise de canais do YouTube via agents LangGraph.

Endpoints:
    GET  /health                  → status da aplicação
    POST /api/analyze             → inicia análise de um canal (retorna job_id)
    GET  /api/analyze/{job_id}    → consulta status/resultado de um job
    GET  /api/jobs                → lista todos os jobs
"""

from __future__ import annotations

import asyncio
import json
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from langgraph.graph.state import CompiledStateGraph

from api.jobs import job_store
from api.models import AnalyzeRequest, JobCreatedResponse, JobListResponse, JobResponse


# ---------------------------------------------------------------------------
# LLM singleton: inicializado uma vez no startup para reutilização
# ---------------------------------------------------------------------------

_llm = None
_graph = None


def _get_graph() -> CompiledStateGraph:
    """Inicializa (lazy) o LLM e o grafo LangGraph. Reutiliza entre requests."""
    global _llm, _graph
    if _graph is None:
        from main import get_llm
        from graph.workflow import build_graph
        _llm = get_llm()
        _graph = build_graph(_llm)
    return _graph


# ---------------------------------------------------------------------------
# Worker: executa a análise em background
# ---------------------------------------------------------------------------

async def _run_analysis_job(job_id: str, channel_url: str) -> None:
    """Executa run_analysis em thread pool para não bloquear o event loop."""
    job_store.mark_running(job_id)
    try:
        result = await asyncio.to_thread(_execute_analysis, channel_url)

        channel_id = result.get("channel_id", "canal_youtube")
        safe_name = channel_id.rstrip("/").split("/")[-1].lstrip("@") or "canal_youtube"
        base_name = f"analise_{safe_name}"

        os.makedirs("outputs", exist_ok=True)

        # Salva relatório Markdown
        from main import build_markdown_report, build_json_output
        md_path = f"outputs/{base_name}.md"
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(build_markdown_report(result))

        # Salva dados estruturados JSON
        json_path = f"outputs/{base_name}_analysis.json"
        structured = build_json_output(result)
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(structured, f, ensure_ascii=False, indent=2)

        job_store.mark_completed(
            job_id=job_id,
            channel_id=channel_id,
            result=structured,
            output_files={"markdown": md_path, "json": json_path},
        )

    except Exception as exc:
        job_store.mark_failed(job_id, error=str(exc))


def _execute_analysis(channel_url: str) -> dict:
    """Executa o grafo LangGraph de forma síncrona (chamado via asyncio.to_thread)."""
    graph = _get_graph()

    initial_state = {
        "channel_id": channel_url,
        "videos_data": [],
        "title_analyst": {},
        "thumbnail_analyst": {},
        "comments_analyst": {},
        "transcript_analyst": {},
        "final_insights": {},
        "synthesizer": {},
        "messages": [],
        "error": None,
    }
    return graph.invoke(initial_state)


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Pré-aquece o grafo no startup para evitar latência no primeiro request
    await asyncio.to_thread(_get_graph)
    yield


app = FastAPI(
    title="YouTube Channel Analyzer",
    description="Analisa canais do YouTube com agents LangGraph e gera insumos para criação de vídeos.",
    version="1.0.0",
    lifespan=lifespan,
)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/health", tags=["Infra"])
async def health():
    return {"status": "ok", "jobs_tracked": len(job_store.all())}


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
    job = job_store.create(channel_url=request.channel_url)
    asyncio.create_task(_run_analysis_job(job.job_id, request.channel_url))
    return JobCreatedResponse(
        job_id=job.job_id,
        status=job.status,
        channel_url=job.channel_url,
    )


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
    job = job_store.get(job_id)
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
    jobs = job_store.all()
    return JobListResponse(total=len(jobs), jobs=jobs)
