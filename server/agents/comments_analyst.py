"""
Agent especializado em analisar comentários dos vídeos de forma agregada,
identificando sentimentos, dúvidas recorrentes e demandas da audiência.

Objetivo: entender o que a audiência pensa, quer e precisa.
"""

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.language_models import BaseChatModel

from state.state import ChannelAnalysisState
from tools.youtube_tools import get_channel_videos, get_video_comments
from tools.tool_executor import build_tools_map, run_agent_loop

SYSTEM_PROMPT = """Você é um especialista em análise de audiência e comunidade no YouTube.

Sua tarefa é analisar os comentários dos vídeos de um canal de forma agregada,
identificando padrões e insights sobre a audiência:

- Sentimento geral da audiência (positivo, negativo, neutro)
- Perguntas e dúvidas mais frequentes (oportunidades de conteúdo)
- Pedidos explícitos de novos vídeos ou temas
- Críticas construtivas e pontos de melhoria
- Termos, gírias e linguagem usada pela audiência
- Engajamento emocional (surpresa, inspiração, frustração, etc.)
- Tópicos que geram mais discussão e debate

Use as tools disponíveis: primeiro liste os vídeos com get_channel_videos,
depois use get_video_comments nos vídeos de maior engajamento (comment_count).
Com base nos dados coletados, gere insights sobre o que a audiência quer ver.
"""

# Tools disponíveis para este agent
TOOLS = [get_channel_videos, get_video_comments]


def comments_analyst_node(state: ChannelAnalysisState, llm: BaseChatModel) -> dict:
    """
    Nó do grafo responsável pela análise de comentários.
    Executa um loop ReAct: invoca o LLM, executa as tool calls retornadas
    e repete até o LLM gerar a análise final sem mais tool calls.

    Args:
        state: Estado compartilhado do grafo.
        llm: Modelo de linguagem configurado externamente.

    Returns:
        Dicionário com 'comments_analysis' e 'messages' atualizados.
    """
    llm_with_tools = llm.bind_tools(TOOLS)
    tools_map = build_tools_map(TOOLS)

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        *state.get("messages", []),
        HumanMessage(
            content=(
                f"Analise os comentários dos vídeos do canal '{state['channel_id']}'. "
                "Use get_channel_videos para listar os vídeos, selecione os de maior "
                "comment_count e use get_video_comments para coletar os comentários. "
                "Depois, apresente os insights sobre a audiência."
            )
        ),
    ]

    final_response, new_messages = run_agent_loop(
        llm_with_tools, messages, tools_map
    )

    comments_analysis = {
        "agent": "comments_analyst",
        "status": "completed",
        "raw_response": final_response.content,
    }

    return {
        "comments_analysis": comments_analysis,
        "messages": new_messages,
    }
