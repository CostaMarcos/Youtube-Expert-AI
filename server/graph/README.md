# 🔀 Graph — `server/graph/`

Define e compila o grafo LangGraph que orquestra toda a análise de canal.

---

## `workflow.py`

### Arquitetura do Grafo

```
START
  │
  ▼
supervisor ──→ route_to_analysts (conditional edge)
                    │
        ┌───────────┼───────────┬────────────┐
        ▼           ▼           ▼            ▼
 title_analyst  thumbnail_  comments_  transcript_
                 analyst     analyst     analyst
        │           │           │            │
        └───────────┴───────────┴────────────┘
                          │
                          ▼
                      synthesizer
                          │
                          ▼
                         END
```

Os 4 agents analistas rodam em **paralelo** usando o `Send` API do LangGraph.

---

### Funções

#### `supervisor_node(state: ChannelAnalysisState) -> dict`
Nó passagem antes da distribuição do trabalho. Retorna `{}` (sem modificar o estado).

- **Chamado por:** LangGraph após `START`
- **Propósito:** Ponto de ancoragem para as `conditional_edges` que disparam os agents em paralelo
- **Registrado em:** `builder.add_node("supervisor", supervisor_node)`

#### `route_to_analysts(state: ChannelAnalysisState) -> list[Send]`
Função de roteamento que distribui o trabalho entre os 4 agents em paralelo.

- Cria um `Send` para cada agent analista, passando `channel_id` e `messages`
- **Retorna:** lista de 4 objetos `Send` (um por agent)
- **Chamada por:** LangGraph como aresta condicional saindo do `supervisor`
- **Registrada em:** `builder.add_conditional_edges("supervisor", route_to_analysts, [...])`

```python
# O que route_to_analysts retorna:
[
    Send("title_analyst",     {"channel_id": ..., "messages": [...]}),
    Send("thumbnail_analyst", {"channel_id": ..., "messages": [...]}),
    Send("comments_analyst",  {"channel_id": ..., "messages": [...]}),
    Send("transcript_analyst",{"channel_id": ..., "messages": [...]}),
]
```

#### `build_graph(llm: BaseChatModel) -> CompiledStateGraph`
Factory que constrói e compila o grafo completo, injetando o LLM nos nós.

- Cria um `StateGraph(ChannelAnalysisState)`
- Registra todos os nós com `builder.add_node`
- Usa `functools.partial` para injetar `llm` nos agents sem expô-lo no estado
- Define todas as arestas (edges)
- Retorna `builder.compile()` — grafo pronto para `graph.invoke({...})`

**Chamada por:** `api/app.py` em `_get_graph()` (lazy, singleton)

**Parâmetros:**
- `llm`: Qualquer `BaseChatModel` (ex: `ChatOpenAI(model="gpt-4o-mini")`)

**Retorno:** Grafo compilado pronto para `graph.invoke(initial_state)`

---

### Injeção de LLM via `functools.partial`

Todos os agents recebem o LLM como parâmetro `llm` na função de nó.
O grafo usa `functools.partial` para fixar esse parâmetro antes de registrar o nó:

```python
builder.add_node(
    "title_analyst",
    functools.partial(title_analyst_node, llm=llm),
)
```

Isso permite trocar o modelo (GPT-4o → Claude → Gemini) apenas em `api/app.py`, sem tocar nos agents.

---

### Registro de Arestas

| De | Para | Tipo |
|---|---|---|
| `START` | `supervisor` | `add_edge` |
| `supervisor` | `title_analyst`, `thumbnail_analyst`, `comments_analyst`, `transcript_analyst` | `add_conditional_edges` (via `route_to_analysts`) |
| `title_analyst` | `synthesizer` | `add_edge` |
| `thumbnail_analyst` | `synthesizer` | `add_edge` |
| `comments_analyst` | `synthesizer` | `add_edge` |
| `transcript_analyst` | `synthesizer` | `add_edge` |
| `synthesizer` | `END` | `add_edge` |

---

### Dependências

```
workflow.py  ──→  state/state.py              (ChannelAnalysisState)
             ──→  agents/title_analyst.py     (title_analyst_node)
             ──→  agents/thumbnail_analyst.py (thumbnail_analyst_node)
             ──→  agents/comments_analyst.py  (comments_analyst_node)
             ──→  agents/transcript_analyst.py(transcript_analyst_node)
             ──→  agents/synthesizer.py       (synthesizer_node)
```

`workflow.py` é importado por `api/app.py` em `_get_graph()`.
