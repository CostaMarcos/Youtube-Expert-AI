"""
Agent especializado em analisar o conteúdo textual (transcrições) dos vídeos,
identificando estrutura, tópicos abordados, linguagem e gaps de conteúdo.

Objetivo: entender como o conteúdo é estruturado e quais temas performam melhor.
"""

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.language_models import BaseChatModel

from state.state import ChannelAnalysisState
from tools.youtube_tools import get_channel_videos, get_video_transcript, get_video_stats
from tools.tool_executor import build_tools_map, run_agent_loop

SYSTEM_PROMPT = """Você é um especialista em análise de conteúdo e roteiros para YouTube.

Sua tarefa é analisar as transcrições dos vídeos de um canal e correlacionar
a estrutura e conteúdo com o desempenho (visualizações), identificando:

- Estrutura narrativa predominante (problema → solução, tutorial, storytelling, etc.)
- Tópicos e subtópicos mais abordados
- Gancho de abertura: como os vídeos de sucesso começam
- Chamadas para ação (CTAs) mais utilizadas
- Duração média e ritmo do conteúdo
- Palavras-chave e termos recorrentes nos vídeos de maior sucesso
- Gaps: temas relevantes ao nicho ainda não explorados
- Tom e voz da narração (formal, descontraído, educativo, etc.)

Use as tools disponíveis: primeiro liste os vídeos com get_channel_videos,
use get_video_stats para priorizar os de maior desempenho, e depois extraia
as transcrições com get_video_transcript. Gere um guia para roteiros otimizados.
"""

# Tools disponíveis para este agent
TOOLS = [get_channel_videos, get_video_stats, get_video_transcript]


def transcript_analyst_node(state: ChannelAnalysisState, llm: BaseChatModel) -> dict:
    """
    Nó do grafo responsável pela análise de transcrições dos vídeos.
    Executa um loop ReAct: invoca o LLM, executa as tool calls retornadas
    e repete até o LLM gerar a análise final sem mais tool calls.

    Args:
        state: Estado compartilhado do grafo.
        llm: Modelo de linguagem configurado externamente.

    Returns:
        Dicionário com 'transcript_analysis' e 'messages' atualizados.
    """
    llm_with_tools = llm.bind_tools(TOOLS)
    tools_map = build_tools_map(TOOLS)

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        *state.get("messages", []),
        HumanMessage(
            content=(
                f"Analise as transcrições dos vídeos do canal '{state['channel_id']}'. "
                "Use get_channel_videos para listar os vídeos, get_video_stats para "
                "identificar os de maior desempenho, e get_video_transcript para "
                "extrair as transcrições. Depois, apresente os insights de conteúdo."
            )
        ),
    ]

    final_response, new_messages = run_agent_loop(
        llm_with_tools, messages, tools_map
    )

    transcript_analysis = {
        "agent": "transcript_analyst",
        "status": "completed",
        "raw_response": final_response.content,
    }

    return {
        "transcript_analysis": transcript_analysis,
        "messages": new_messages,
    }
