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
import sys
from datetime import datetime, timezone

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from langgraph.graph.state import CompiledStateGraph

from api.jobs import job_store, COLLECTION
from api.models import AnalyzeRequest, ChannelListResponse, ChannelSummary, JobCreatedResponse, JobListResponse, JobResponse
from services.mongo import connect_db, disconnect_db, get_db

from tools.youtube_tools import get_channel_info

# ---------------------------------------------------------------------------
# LLM singleton: inicializado uma vez no startup para reutilização
# ---------------------------------------------------------------------------

_llm = None
_graph = None


def get_llm():
    """Inicializa e retorna o modelo de linguagem."""
    from langchain_openai import ChatOpenAI

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_api_key_here":
        print("❌ Configure OPENAI_API_KEY no arquivo .env")
        sys.exit(1)

    return ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.2,
        api_key=api_key,
    )


def _get_graph() -> CompiledStateGraph:
    """Inicializa (lazy) o LLM e o grafo LangGraph. Reutiliza entre requests."""
    global _llm, _graph
    if _graph is None:
        from graph.workflow import build_graph
        _llm = get_llm()
        _graph = build_graph(_llm)
    return _graph


# ---------------------------------------------------------------------------
# Utils: Funções auxiliares para execução do job de análise em background (thread pool)
# ---------------------------------------------------------------------------


def build_json_output(result: dict) -> dict:
    """
    Constrói o payload JSON estruturado a partir do resultado da análise.
    Este arquivo é destinado ao consumo por agents futuros (ex: gerador de títulos).
    """
    final_insights = result.get("final_insights", {})

    return {
        "channel_id": result.get("channel_id", "N/A"),
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
        "schema_version": "1.0",
        "title_patterns": final_insights.get("title_patterns", {}),
        "thumbnail_patterns": final_insights.get("thumbnail_patterns", {}),
        "audience_analysis": final_insights.get("audience_analysis", {}),
        "content_structure": final_insights.get("content_structure", {}),
        "next_video_recommendations": final_insights.get("next_video_recommendations", {}),
    }


def build_markdown_report(result: dict) -> str:
    """Constrói um relatório completo em Markdown a partir do resultado da análise."""
    channel_id = result.get("channel_id", "N/A")
    lines = [
        f"# Análise de Canal YouTube: `{channel_id}`\n",
    ]

    sections = [
        ("title_analysis",     "🔤 Análise de Títulos"),
        ("thumbnail_analysis", "🖼️ Análise de Thumbnails"),
        ("comments_analysis",  "💬 Análise de Comentários"),
        ("transcript_analysis","📄 Análise de Transcrições"),
        ("final_insights",    "🚀 Insumos para o Próximo Vídeo"),
    ]

    for key, heading in sections:
        analysis = result.get(key, {})
        lines.append(f"## {heading}\n")
        content = analysis.get("raw_response", "_Análise não disponível._")
        lines.append(content)
        lines.append("\n---\n")

    lines.append("## 🚀 Insumos para o Próximo Vídeo\n")
    lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Worker: executa a análise em background
# ---------------------------------------------------------------------------


async def _run_analysis_job(job_id: str, channel_url: str) -> None:
    """Executa run_analysis em thread pool para não bloquear o event loop."""
    await job_store.mark_running(job_id)
    try:

        result = await asyncio.to_thread(_execute_analysis, channel_url)

        channel_id = result.get("channel_id", "canal_youtube")
        channel_info = get_channel_info(channel_id)

        await job_store.mark_completed(
            job_id=job_id,
            channel_id=channel_id,
            channel_info=channel_info,
            result=build_json_output(result),
            report_markdown=build_markdown_report(result),
        )

    except Exception as exc:
        await job_store.mark_failed(job_id, error=str(exc))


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
    # Conecta ao MongoDB e carrega jobs existentes para o cache
    mongo_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    await connect_db(mongo_uri)
    await job_store.load_from_db()

    # Pré-aquece o grafo no startup para evitar latência no primeiro request
    await asyncio.to_thread(_get_graph)

    yield

    await disconnect_db()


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
    job = await job_store.create(channel_url=request.channel_url)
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


@app.get(
    "/api/channels",
    response_model=ChannelListResponse,
    tags=["Análise"],
    summary="Lista canais com análise concluída",
)
async def list_completed_channels():
    """
    Retorna todos os canais cujos jobs foram concluídos com `status == "completed"`,
    consultando diretamente a coleção `analysis_jobs` no MongoDB.
    """
    col = get_db()[COLLECTION]
    channels: list[ChannelSummary] = []
    async for doc in col.find({"status": "completed"}, {"_id": 1, "channel_url": 1, "channel_id": 1, "completed_at": 1, "channel_info": 1}):
        channels.append(ChannelSummary(
            job_id=doc["_id"],
            channel_url=doc.get("channel_url", ""),
            channel_id=doc.get("channel_id"),
            completed_at=doc.get("completed_at"),
            channel_info=doc.get("channel_info"),
        ))
    return ChannelListResponse(total=len(channels), channels=channels)
