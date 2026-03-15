"""
Grafo LangGraph principal para análise de canais do YouTube.

Arquitetura:
                    ┌─────────────────┐
                    │   START / Input │
                    │  (channel_id)   │
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │    supervisor   │
                    │  (distribui     │
                    │   o trabalho)   │
                    └──┬──┬──┬──┬─────┘
                       │  │  │  │
          ┌────────────┘  │  │  └────────────────┐
          │      ┌────────┘  └────────┐          │
          ▼      ▼                    ▼          ▼
  ┌────────────┐ ┌──────────────┐ ┌──────────┐ ┌─────────────┐
  │   title    │ │  thumbnail   │ │ comments │ │ transcript  │
  │  analyst   │ │   analyst    │ │ analyst  │ │   analyst   │
  └─────┬──────┘ └──────┬───────┘ └────┬─────┘ └───────┬─────┘
        │               │              │               │
        └───────────────┴──────────────┴───────────────┘
                                 │
                        ┌────────▼────────┐
                        │   synthesizer   │
                        │ (gera insumos   │
                        │  para o vídeo)  │
                        └────────┬────────┘
                                 │
                              ┌──▼──┐
                              │ END │
                              └─────┘

Os 4 agents analistas rodam em PARALELO usando o Send API do LangGraph.
"""

import functools
from typing import Literal

from langchain_core.language_models import BaseChatModel
from langgraph.graph import StateGraph, START, END
from langgraph.constants import Send

from state.state import ChannelAnalysisState
from agents.title_analyst import title_analyst_node
from agents.thumbnail_analyst import thumbnail_analyst_node
from agents.comments_analyst import comments_analyst_node
from agents.transcript_analyst import transcript_analyst_node
from agents.synthesizer import synthesizer_node


# ---------------------------------------------------------------------------
# Nó supervisor: decide quais agents disparar em paralelo
# ---------------------------------------------------------------------------

def supervisor_node(state: ChannelAnalysisState) -> dict:
    """
    Nó supervisor: ponto de passagem antes de distribuir o trabalho.
    A distribuição real é feita por route_to_analysts via conditional edges.
    """
    return {}


def route_to_analysts(state: ChannelAnalysisState) -> list[Send]:
    """
    Função de roteamento que distribui o trabalho entre os 4 agents
    analistas em paralelo usando o Send API do LangGraph.
    """
    channel_id = state["channel_id"]

    return [
        Send("title_analyst",     {"channel_id": channel_id, "messages": state.get("messages", [])}),
        Send("thumbnail_analyst", {"channel_id": channel_id, "messages": state.get("messages", [])}),
        Send("comments_analyst",  {"channel_id": channel_id, "messages": state.get("messages", [])}),
        Send("transcript_analyst",{"channel_id": channel_id, "messages": state.get("messages", [])}),
    ]


# ---------------------------------------------------------------------------
# Factory: constrói o grafo injetando o LLM nos nós
# ---------------------------------------------------------------------------

def build_graph(llm: BaseChatModel) -> StateGraph:
    """
    Constrói e compila o grafo de análise de canal do YouTube.

    Args:
        llm: Instância do modelo de linguagem (ex: ChatOpenAI).

    Returns:
        Grafo compilado pronto para execução.

    Exemplo de uso:
        from langchain_openai import ChatOpenAI
        llm = ChatOpenAI(model="gpt-4o", temperature=0)
        graph = build_graph(llm)
        result = graph.invoke({"channel_id": "UCxxxxxx"})
    """
    # Cria o grafo com o estado compartilhado
    builder = StateGraph(ChannelAnalysisState)

    # --- Nó Supervisor ---
    builder.add_node("supervisor", supervisor_node)

    # --- Nós dos Agents Analistas (injeção de LLM via functools.partial) ---
    builder.add_node(
        "title_analyst",
        functools.partial(title_analyst_node, llm=llm),
    )
    builder.add_node(
        "thumbnail_analyst",
        functools.partial(thumbnail_analyst_node, llm=llm),
    )
    builder.add_node(
        "comments_analyst",
        functools.partial(comments_analyst_node, llm=llm),
    )
    builder.add_node(
        "transcript_analyst",
        functools.partial(transcript_analyst_node, llm=llm),
    )

    # --- Nó Synthesizer ---
    builder.add_node(
        "synthesizer",
        functools.partial(synthesizer_node, llm=llm),
    )

    # --- Arestas do grafo ---

    # START → Supervisor
    builder.add_edge(START, "supervisor")

    # Supervisor → 4 agents em paralelo (via Send API)
    builder.add_conditional_edges(
        "supervisor",
        route_to_analysts,
        ["title_analyst", "thumbnail_analyst", "comments_analyst", "transcript_analyst"],
    )

    # 4 agents → Synthesizer (todos convergem aqui)
    builder.add_edge("title_analyst",     "synthesizer")
    builder.add_edge("thumbnail_analyst", "synthesizer")
    builder.add_edge("comments_analyst",  "synthesizer")
    builder.add_edge("transcript_analyst","synthesizer")

    # Synthesizer → END
    builder.add_edge("synthesizer", END)

    return builder.compile()
