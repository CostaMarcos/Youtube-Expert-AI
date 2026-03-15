"""
Agent especializado em analisar títulos de vídeos correlacionando
padrões de escrita com o número de visualizações.

Objetivo: identificar quais estruturas de título geram mais engajamento.
"""

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.language_models import BaseChatModel

from state.state import ChannelAnalysisState
from tools.youtube_tools import get_channel_videos, get_video_stats
from tools.tool_executor import build_tools_map, run_agent_loop

SYSTEM_PROMPT = """Você é um especialista em análise de títulos de vídeos do YouTube.

Sua tarefa é analisar os títulos dos vídeos de um canal e correlacionar padrões
com o número de visualizações, identificando:

- Palavras e expressões de alto desempenho
- Estruturas de títulos mais eficazes (pergunta, lista, como fazer, etc.)
- Comprimento ideal de título
- Uso de números, emojis e pontuação
- Padrões temporais (títulos que envelhecem bem vs. trending)
- Top 10 vídeos com mais views e características dos seus títulos

Use as tools disponíveis para buscar os dados do canal e, após coletar
as informações, gere insights acionáveis para criação de novos títulos.
"""

# Tools disponíveis para este agent
TOOLS = [get_channel_videos, get_video_stats]


def title_analyst_node(state: ChannelAnalysisState, llm: BaseChatModel) -> dict:
    """
    Nó do grafo responsável pela análise de títulos.
    Executa um loop ReAct: invoca o LLM, executa as tool calls retornadas
    e repete até o LLM gerar a análise final sem mais tool calls.

    Args:
        state: Estado compartilhado do grafo.
        llm: Modelo de linguagem configurado externamente.

    Returns:
        Dicionário com 'title_analysis' e 'messages' atualizados.
    """
    llm_with_tools = llm.bind_tools(TOOLS)
    tools_map = build_tools_map(TOOLS)

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        *state.get("messages", []),
        HumanMessage(
            content=(
                f"Analise os títulos dos vídeos do canal '{state['channel_id']}'. "
                "Use get_channel_videos para buscar os vídeos e get_video_stats "
                "se precisar de mais detalhes. Depois, apresente os insights."
            )
        ),
    ]

    final_response, new_messages = run_agent_loop(
        llm_with_tools, messages, tools_map
    )

    title_analysis = {
        "agent": "title_analyst",
        "status": "completed",
        "raw_response": final_response.content,
    }

    return {
        "title_analysis": title_analysis,
        "messages": new_messages,
    }
