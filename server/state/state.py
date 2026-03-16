"""
Estado compartilhado entre todos os agents do grafo.
Cada campo é populado por um agent específico e consumido pelo synthesizer.
"""

from typing import Annotated, Any
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class ChannelAnalysisState(TypedDict):
    # --- Input ---
    channel_id: str                          # ID ou URL do canal do YouTube

    # --- Dados brutos coletados (preenchidos pelas tools) ---
    videos_data: list[dict[str, Any]]        # Lista de vídeos com metadados básicos

    # --- Análises por agent ---
    title_analysis: dict[str, Any]           # Padrões e insights sobre títulos
    thumbnail_analysis: dict[str, Any]       # Características visuais das thumbnails
    comments_analysis: dict[str, Any]        # O que os usuários estão comentando
    transcript_analysis: dict[str, Any]      # Análise do conteúdo/texto dos vídeos

    # --- Síntese final ---
    final_insights: dict[str, Any]           # Recomendações para criação de novo conteúdo

    # --- Controle de fluxo ---
    messages: Annotated[list[BaseMessage], add_messages]
    error: str | None                        # Erros que ocorreram durante a execução
