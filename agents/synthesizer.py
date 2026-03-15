"""
Agent sintetizador: consolida as análises de todos os agents especializados
e gera um pacote completo de insumos para criação de novos vídeos.

Este é o nó final do grafo — transforma dados em recomendações acionáveis.
A saída estruturada em JSON serve como base de conhecimento para agents futuros
(ex: gerador de títulos, gerador de roteiros).
"""

import json
import re

from langchain_core.messages import SystemMessage
from langchain_core.language_models import BaseChatModel

from state.state import ChannelAnalysisState

SYSTEM_PROMPT = """Você é um estrategista de conteúdo especializado em YouTube.

Você recebeu análises detalhadas de quatro especialistas sobre um canal do YouTube.
Sua tarefa é sintetizar tudo e retornar EXCLUSIVAMENTE um JSON válido — sem texto antes ou depois.

O JSON deve seguir exatamente este schema:

{
  "title_patterns": {
    "best_hooks": ["lista de palavras/expressões de abertura que mais performam"],
    "optimal_length": {"min": <int chars>, "max": <int chars>},
    "use_numbers": <bool>,
    "use_emojis": <bool>,
    "top_performers": [
      {"title": "<título>", "views": <int>, "hook": "<palavra inicial>"}
    ],
    "avoid": ["padrões a evitar"],
    "insights": ["insights acionáveis sobre títulos"]
  },
  "thumbnail_patterns": {
    "color_palette": ["cores predominantes"],
    "key_elements": ["elementos visuais essenciais (rosto, texto, ícone, etc.)"],
    "composition_style": "<descrição da composição>",
    "text_style": "<estilo do texto nas thumbnails>",
    "insights": ["insights acionáveis sobre thumbnails"]
  },
  "audience_analysis": {
    "main_demands": ["o que a audiência mais pede/quer"],
    "sentiment": "<positivo|neutro|negativo|misto>",
    "content_gaps": ["tópicos que a audiência quer mas o canal não cobre bem"],
    "audience_profile": "<descrição do perfil da audiência>"
  },
  "content_structure": {
    "avg_duration": "<duração média estimada>",
    "hook_style": "<como os vídeos de sucesso abrem>",
    "narrative_structure": ["passos da estrutura narrativa mais usada"],
    "tone": "<tom predominante do canal>"
  },
  "next_video_recommendations": {
    "title_suggestions": [
      {"title": "<título sugerido>", "rationale": "<por que este título>"}
    ],
    "thumbnail_briefing": {
      "colors": ["cores recomendadas"],
      "elements": ["elementos visuais essenciais"],
      "composition": "<descrição da composição sugerida>"
    },
    "script_outline": {
      "hook": "<gancho de abertura — primeiros 30 segundos>",
      "structure": ["passo 1", "passo 2", "..."],
      "topics_to_cover": ["tópico 1", "tópico 2"],
      "cta": "<chamada para ação final>",
      "tone": "<tom recomendado>"
    },
    "keywords_and_tags": ["palavra-chave 1", "palavra-chave 2"],
    "niche_opportunities": ["oportunidade 1", "oportunidade 2"]
  }
}

Seja específico e baseado nos dados recebidos. Retorne apenas o JSON, sem markdown, sem explicações.
"""


def _parse_json_response(raw: str) -> dict:
    """Extrai e parseia o JSON da resposta do LLM, tolerando markdown code blocks."""
    # Remove blocos ```json ... ``` se presentes
    clean = re.sub(r"```(?:json)?\s*", "", raw).replace("```", "").strip()
    try:
        return json.loads(clean)
    except json.JSONDecodeError:
        # Tenta encontrar o primeiro objeto JSON válido na string
        match = re.search(r"\{.*\}", clean, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
    return {}


def synthesizer_node(state: ChannelAnalysisState, llm: BaseChatModel) -> dict:
    """
    Nó final do grafo: sintetiza todas as análises em insumos estruturados para produção.

    A saída em `final_insights` segue um schema JSON fixo, permitindo que agents
    futuros (ex: gerador de títulos) consumam os dados diretamente.

    Args:
        state: Estado compartilhado com todas as análises preenchidas.
        llm: Modelo de linguagem configurado externamente.

    Returns:
        Dicionário com 'final_insights' e 'messages' atualizados.
    """
    from langchain_core.messages import HumanMessage

    synthesis_context = f"""
## Canal analisado: {state.get('channel_id', 'N/A')}

### Análise de Títulos:
{state.get('title_analysis', {}).get('raw_response', 'Não disponível')}

### Análise de Thumbnails:
{state.get('thumbnail_analysis', {}).get('raw_response', 'Não disponível')}

### Análise de Comentários:
{state.get('comments_analysis', {}).get('raw_response', 'Não disponível')}

### Análise de Transcrições:
{state.get('transcript_analysis', {}).get('raw_response', 'Não disponível')}

---
Retorne o JSON estruturado com base em todos esses dados.
"""

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        *state.get("messages", []),
        HumanMessage(content=synthesis_context),
    ]

    response = llm.invoke(messages)
    structured_data = _parse_json_response(response.content)

    final_insights = {
        "agent": "synthesizer",
        "status": "completed" if structured_data else "parse_error",
        "channel_id": state.get("channel_id"),
        "raw_response": response.content,
        **structured_data,
    }

    return {
        "final_insights": final_insights,
        "messages": [response],
    }
