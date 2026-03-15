"""
Agent especializado em analisar thumbnails correlacionando características
visuais com o desempenho (visualizações, CTR) dos vídeos.

Objetivo: identificar padrões visuais de thumbnails de alto desempenho.
"""

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.language_models import BaseChatModel

from state.state import ChannelAnalysisState
from tools.youtube_tools import get_channel_videos, analyze_thumbnail_visual, get_video_stats
from tools.tool_executor import build_tools_map, run_agent_loop

SYSTEM_PROMPT = """Você é um especialista em design e análise de thumbnails para YouTube.

Sua tarefa é analisar as thumbnails dos vídeos de um canal e correlacionar suas
características visuais com o número de visualizações, identificando:

- Paleta de cores predominante nos vídeos de sucesso
- Presença de rostos (expressões faciais, emoções)
- Uso de texto nas thumbnails (quantidade, fonte, posição)
- Composição visual (objetos, cenário, disposição)
- Nível de contraste e brilho
- Estilo geral (minimalista, busy, colorido, etc.)
- Padrões visuais exclusivos do canal vs. tendências do nicho

Use as tools disponíveis: primeiro busque os vídeos do canal com get_channel_videos,
identifique os de maior desempenho, e analise suas thumbnails com analyze_thumbnail_visual.
Depois, gere um guia visual para criação de novas thumbnails de alto CTR.
"""

# Tools disponíveis para este agent
TOOLS = [get_channel_videos, get_video_stats, analyze_thumbnail_visual]


def thumbnail_analyst_node(state: ChannelAnalysisState, llm: BaseChatModel) -> dict:
    """
    Nó do grafo responsável pela análise de thumbnails.
    Executa um loop ReAct: invoca o LLM, executa as tool calls retornadas
    e repete até o LLM gerar a análise final sem mais tool calls.

    Args:
        state: Estado compartilhado do grafo.
        llm: Modelo de linguagem configurado externamente.

    Returns:
        Dicionário com 'thumbnail_analysis' e 'messages' atualizados.
    """
    llm_with_tools = llm.bind_tools(TOOLS)
    tools_map = build_tools_map(TOOLS)

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        *state.get("messages", []),
        HumanMessage(
            content=(
                f"Analise as thumbnails dos vídeos do canal '{state['channel_id']}'. "
                "Use get_channel_videos para listar os vídeos, priorize os de maior "
                "view_count e use analyze_thumbnail_visual nas thumbnails deles. "
                "Depois, apresente os padrões visuais identificados e um guia de criação."
            )
        ),
    ]

    final_response, new_messages = run_agent_loop(
        llm_with_tools, messages, tools_map
    )

    thumbnail_analysis = {
        "agent": "thumbnail_analyst",
        "status": "completed",
        "raw_response": final_response.content,
    }

    return {
        "thumbnail_analysis": thumbnail_analysis,
        "messages": new_messages,
    }
