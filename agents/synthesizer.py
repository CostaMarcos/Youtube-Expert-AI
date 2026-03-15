"""
Agent sintetizador: consolida as análises de todos os agents especializados
e gera um pacote completo de insumos para criação de novos vídeos.

Este é o nó final do grafo — transforma dados em recomendações acionáveis.
"""

from langchain_core.messages import SystemMessage
from langchain_core.language_models import BaseChatModel

from state.state import ChannelAnalysisState

SYSTEM_PROMPT = """Você é um estrategista de conteúdo especializado em YouTube.

Você recebeu análises detalhadas de quatro especialistas sobre um canal do YouTube:
1. Análise de Títulos: padrões de títulos de alto desempenho
2. Análise de Thumbnails: características visuais de sucesso
3. Análise de Comentários: o que a audiência quer e sente
4. Análise de Transcrições: como o conteúdo é estruturado

Sua tarefa é sintetizar todas essas informações e gerar um pacote completo de
insumos para criação de um novo vídeo de alto potencial:

## O que você deve gerar:

### 1. Sugestões de Títulos (5 opções)
- Baseadas nos padrões de maior sucesso identificados
- Com justificativa para cada opção

### 2. Briefing de Thumbnail
- Cores recomendadas
- Elementos visuais essenciais (rosto, texto, objetos)
- Composição sugerida
- Estilo geral

### 3. Roteiro Estruturado
- Gancho de abertura (primeiros 30 segundos)
- Estrutura narrativa recomendada
- Tópicos a cobrir (baseados em gaps e demanda)
- CTA final sugerido
- Tom e voz a adotar

### 4. Palavras-chave e Tags sugeridas

### 5. Oportunidades de nicho identificadas

Seja específico, acionável e baseado nos dados analisados.
"""


def synthesizer_node(state: ChannelAnalysisState, llm: BaseChatModel) -> dict:
    """
    Nó final do grafo: sintetiza todas as análises em insumos para produção.

    Args:
        state: Estado compartilhado com todas as análises preenchidas.
        llm: Modelo de linguagem configurado externamente.

    Returns:
        Dicionário com 'final_insights' e 'messages' atualizados.
    """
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
Com base em todos esses dados, gere o pacote completo de insumos para o próximo vídeo.
"""

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        *state.get("messages", []),
    ]

    from langchain_core.messages import HumanMessage
    messages.append(HumanMessage(content=synthesis_context))

    response = llm.invoke(messages)

    final_insights = {
        "agent": "synthesizer",
        "status": "completed",
        "channel_id": state.get("channel_id"),
        "raw_response": response.content,
        # Campos estruturados a serem extraídos do response:
        # "title_suggestions": [],
        # "thumbnail_briefing": {},
        # "script_structure": {},
        # "keywords_and_tags": [],
        # "niche_opportunities": [],
    }

    return {
        "final_insights": final_insights,
        "messages": [response],
    }
