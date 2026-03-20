"""
Serviço de Análise — orquestra o grafo LangGraph e persiste os resultados.

Responsabilidade: receber um channel_url, executar os agents,
formatar o resultado e atualizar o job via JobService.
"""

from __future__ import annotations

import asyncio
import os
import sys
from datetime import datetime, timezone

from services.job_service import job_service
from tools.youtube_tools import get_channel_info


# ---------------------------------------------------------------------------
# LLM e grafo: singletons inicializados uma vez no startup
# ---------------------------------------------------------------------------

_llm = None
_graph = None


def _init_llm():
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


def get_graph():
    """Inicializa (lazy) o LLM e o grafo LangGraph. Reutiliza entre requests."""
    global _llm, _graph
    if _graph is None:
        from graph.workflow import build_graph
        _llm = _init_llm()
        _graph = build_graph(_llm)
    return _graph


# ---------------------------------------------------------------------------
# Formatadores de resultado
# ---------------------------------------------------------------------------


def build_json_output(result: dict) -> dict:
    """
    Constrói o payload JSON estruturado a partir do resultado da análise.
    Destinado ao consumo por agents futuros (ex: gerador de títulos).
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
    lines = [f"# Análise de Canal YouTube: `{channel_id}`\n"]

    sections = [
        ("title_analysis",      "🔤 Análise de Títulos"),
        ("thumbnail_analysis",  "🖼️ Análise de Thumbnails"),
        ("comments_analysis",   "💬 Análise de Comentários"),
        ("transcript_analysis", "📄 Análise de Transcrições"),
        ("final_insights",      "🚀 Insumos para o Próximo Vídeo"),
    ]

    for key, heading in sections:
        analysis = result.get(key, {})
        lines.append(f"## {heading}\n")
        content = analysis.get("raw_response", "_Análise não disponível._")
        lines.append(content)
        lines.append("\n---\n")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Execução do grafo
# ---------------------------------------------------------------------------


def _execute_graph(channel_url: str) -> dict:
    """Executa o grafo LangGraph de forma síncrona (chamado via asyncio.to_thread)."""
    graph = get_graph()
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


async def run_analysis(job_id: str, channel_url: str) -> None:
    """
    Ponto de entrada para execução em background.
    Atualiza o status do job durante todo o ciclo: running → completed | failed.
    """
    await job_service.mark_running(job_id)
    try:
        result = await asyncio.to_thread(_execute_graph, channel_url)

        channel_id = result.get("channel_id", "canal_youtube")
        channel_info = get_channel_info(channel_id)

        await job_service.mark_completed(
            job_id=job_id,
            channel_id=channel_id,
            channel_info=channel_info,
            result=build_json_output(result),
            report_markdown=build_markdown_report(result),
        )
    except Exception as exc:
        await job_service.mark_failed(job_id, error=str(exc))
