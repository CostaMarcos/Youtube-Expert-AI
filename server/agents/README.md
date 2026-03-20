# 🤖 Agents — `server/agents/`

Cada arquivo define um **nó do grafo LangGraph**. Todos os agents analistas executam em **paralelo** (via Send API) e convergem no `synthesizer`.

---

## Padrão comum a todos os agents analistas

1. Define `SYSTEM_PROMPT` (string) — instrução de papel e tarefa para o LLM
2. Define `TOOLS` (lista) — tools LangChain que o agent pode usar
3. Define `<nome>_node(state, llm) -> dict` — função de nó que executa o loop ReAct

O loop ReAct é gerenciado por `run_agent_loop` (em `tools/tool_executor.py`):
- LLM decide se chama uma tool ou retorna análise final
- Se tool call → executa → alimenta resultado de volta ao LLM
- Repete até sem tool calls (máx. 10 iterações)

---

## `title_analyst.py`

**Nó:** `title_analyst`
**Objetivo:** Correlacionar padrões de títulos com número de visualizações.

### Função

#### `title_analyst_node(state: ChannelAnalysisState, llm: BaseChatModel) -> dict`
Nó do grafo para análise de títulos.

- **Lê do estado:** `state["channel_id"]`, `state["messages"]`
- **Escreve no estado:** `title_analysis`, `messages`
- **Tools usadas:** `get_channel_videos`, `get_video_stats`
- **Injetado por:** `graph/workflow.py` via `functools.partial(title_analyst_node, llm=llm)`
- **Chamado por:** LangGraph automaticamente após o nó `supervisor`

**Saída (`title_analysis`):**
```python
{
    "agent": "title_analyst",
    "status": "completed",
    "raw_response": "<análise em texto do LLM>"
}
```

---

## `thumbnail_analyst.py`

**Nó:** `thumbnail_analyst`
**Objetivo:** Identificar padrões visuais de thumbnails de alto CTR.

### Função

#### `thumbnail_analyst_node(state: ChannelAnalysisState, llm: BaseChatModel) -> dict`
Nó do grafo para análise de thumbnails.

- **Lê do estado:** `state["channel_id"]`, `state["messages"]`
- **Escreve no estado:** `thumbnail_analysis`, `messages`
- **Tools usadas:** `get_channel_videos`, `get_video_stats`, `analyze_thumbnail_visual`
- **Injetado por:** `graph/workflow.py` via `functools.partial(thumbnail_analyst_node, llm=llm)`
- **Chamado por:** LangGraph automaticamente após o nó `supervisor`

**Saída (`thumbnail_analysis`):**
```python
{
    "agent": "thumbnail_analyst",
    "status": "completed",
    "raw_response": "<análise em texto do LLM>"
}
```

---

## `comments_analyst.py`

**Nó:** `comments_analyst`
**Objetivo:** Entender sentimentos, dúvidas e demandas da audiência.

### Função

#### `comments_analyst_node(state: ChannelAnalysisState, llm: BaseChatModel) -> dict`
Nó do grafo para análise de comentários.

- **Lê do estado:** `state["channel_id"]`, `state["messages"]`
- **Escreve no estado:** `comments_analysis`, `messages`
- **Tools usadas:** `get_channel_videos`, `get_video_comments`
- **Injetado por:** `graph/workflow.py` via `functools.partial(comments_analyst_node, llm=llm)`
- **Chamado por:** LangGraph automaticamente após o nó `supervisor`

**Saída (`comments_analysis`):**
```python
{
    "agent": "comments_analyst",
    "status": "completed",
    "raw_response": "<análise em texto do LLM>"
}
```

---

## `transcript_analyst.py`

**Nó:** `transcript_analyst`
**Objetivo:** Analisar estrutura de roteiros e tópicos dos vídeos de maior desempenho.

### Função

#### `transcript_analyst_node(state: ChannelAnalysisState, llm: BaseChatModel) -> dict`
Nó do grafo para análise de transcrições.

- **Lê do estado:** `state["channel_id"]`, `state["messages"]`
- **Escreve no estado:** `transcript_analysis`, `messages`
- **Tools usadas:** `get_channel_videos`, `get_video_stats`, `get_video_transcript`
- **Injetado por:** `graph/workflow.py` via `functools.partial(transcript_analyst_node, llm=llm)`
- **Chamado por:** LangGraph automaticamente após o nó `supervisor`

**Saída (`transcript_analysis`):**
```python
{
    "agent": "transcript_analyst",
    "status": "completed",
    "raw_response": "<análise em texto do LLM>"
}
```

---

## `synthesizer.py`

**Nó:** `synthesizer`
**Objetivo:** Consolidar todas as análises em um JSON estruturado pronto para consumo.

### Funções

#### `_parse_json_response(raw: str) -> dict`
Função auxiliar interna (não é nó do grafo).

- Remove blocos de markdown (` ```json ``` `) da resposta do LLM
- Tenta `json.loads` na string limpa
- Fallback: usa regex para encontrar o primeiro `{...}` válido na string
- **Usado por:** `synthesizer_node`

#### `synthesizer_node(state: ChannelAnalysisState, llm: BaseChatModel) -> dict`
Nó final do grafo. Recebe todas as análises e gera insumos estruturados.

- **Lê do estado:** `title_analysis`, `thumbnail_analysis`, `comments_analysis`, `transcript_analysis`, `channel_id`, `messages`
- **Escreve no estado:** `final_insights`, `messages`
- **Não usa tools** — apenas invoca o LLM com o contexto consolidado
- **Injetado por:** `graph/workflow.py` via `functools.partial(synthesizer_node, llm=llm)`
- **Chamado por:** LangGraph automaticamente após todos os 4 agents analistas

**Saída (`final_insights`):**
```python
{
    "agent": "synthesizer",
    "status": "completed",  # ou "parse_error" se o JSON falhar
    "channel_id": "UCxxxxxx",
    "raw_response": "<JSON bruto retornado pelo LLM>",
    # campos do schema JSON estruturado:
    "title_patterns": {...},
    "thumbnail_patterns": {...},
    "audience_analysis": {...},
    "content_structure": {...},
    "next_video_recommendations": {...}
}
```

**Schema completo do JSON gerado** → ver `SYSTEM_PROMPT` em `synthesizer.py` ou a seção `result` em [`server/api/README.md`](../api/README.md).

---

## Dependências entre arquivos

```
title_analyst.py     ──→  tools/youtube_tools.py  (get_channel_videos, get_video_stats)
                     ──→  tools/tool_executor.py   (build_tools_map, run_agent_loop)
                     ──→  state/state.py            (ChannelAnalysisState)

thumbnail_analyst.py ──→  tools/youtube_tools.py  (get_channel_videos, get_video_stats, analyze_thumbnail_visual)
                     ──→  tools/tool_executor.py   (build_tools_map, run_agent_loop)
                     ──→  state/state.py

comments_analyst.py  ──→  tools/youtube_tools.py  (get_channel_videos, get_video_comments)
                     ──→  tools/tool_executor.py   (build_tools_map, run_agent_loop)
                     ──→  state/state.py

transcript_analyst.py──→  tools/youtube_tools.py  (get_channel_videos, get_video_stats, get_video_transcript)
                     ──→  tools/tool_executor.py   (build_tools_map, run_agent_loop)
                     ──→  state/state.py

synthesizer.py       ──→  state/state.py
```

Todos os agents são importados por `graph/workflow.py`.
