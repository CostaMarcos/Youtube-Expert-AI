# 📦 State — `server/state/`

Define o esquema do estado compartilhado entre todos os nós do grafo LangGraph.

---

## `state.py`

### `ChannelAnalysisState` (TypedDict)

Estado único que circula pelo grafo. O LangGraph faz merge automático dos campos retornados por cada nó — cada nó retorna **apenas os campos que modificou**.

---

### Campos

#### Input (preenchido antes de `graph.invoke`)

| Campo | Tipo | Quem preenche | Descrição |
|---|---|---|---|
| `channel_id` | `str` | `api/app.py` (`_execute_analysis`) | ID, handle (`@nome`) ou URL do canal |
| `videos_data` | `list[dict]` | `api/app.py` (inicializado como `[]`) | Dados brutos de vídeos (reservado para uso futuro) |

#### Análises dos agents (preenchidos em paralelo)

| Campo | Tipo | Quem preenche | Quem lê |
|---|---|---|---|
| `title_analysis` | `dict[str, Any]` | `title_analyst_node` | `synthesizer_node` |
| `thumbnail_analysis` | `dict[str, Any]` | `thumbnail_analyst_node` | `synthesizer_node` |
| `comments_analysis` | `dict[str, Any]` | `comments_analyst_node` | `synthesizer_node` |
| `transcript_analysis` | `dict[str, Any]` | `transcript_analyst_node` | `synthesizer_node` |

Cada campo de análise segue o schema:
```python
{
    "agent": "<nome_do_agent>",
    "status": "completed",
    "raw_response": "<texto da análise gerado pelo LLM>"
}
```

#### Síntese final

| Campo | Tipo | Quem preenche | Quem lê |
|---|---|---|---|
| `final_insights` | `dict[str, Any]` | `synthesizer_node` | `api/app.py` (`build_json_output`) |

`final_insights` contém o schema JSON estruturado completo com `title_patterns`, `thumbnail_patterns`, `audience_analysis`, `content_structure` e `next_video_recommendations`.

#### Controle de fluxo

| Campo | Tipo | Quem preenche | Descrição |
|---|---|---|---|
| `messages` | `Annotated[list[BaseMessage], add_messages]` | todos os agents | Histórico de mensagens LLM. O `add_messages` do LangGraph faz append automático (não sobrescreve) |
| `error` | `str \| None` | qualquer nó em caso de falha | Mensagem de erro. Lido por `api/app.py` |

---

### Regra de ouro

> Cada nó deve retornar **somente os campos que ele mesmo alterou**.

```python
# ✅ Correto
return {
    "title_analysis": result,
    "messages": [response],
}

# ❌ Errado — nunca retorne o estado inteiro
return {**state, "title_analysis": result}
```

---

### Dependências

`state.py` é importado por:
- `graph/workflow.py` — define o schema do `StateGraph`
- `agents/title_analyst.py` — type hint do parâmetro `state`
- `agents/thumbnail_analyst.py` — type hint do parâmetro `state`
- `agents/comments_analyst.py` — type hint do parâmetro `state`
- `agents/transcript_analyst.py` — type hint do parâmetro `state`
- `agents/synthesizer.py` — type hint do parâmetro `state`
