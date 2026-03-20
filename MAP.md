# 🗺️ Mapa do Projeto — agents-Yt

Guia de navegação rápida. Cada seção aponta para o diretório correspondente e seu arquivo de documentação detalhada.

---

## Visão Geral da Arquitetura

```
agents-Yt/
├── server/                  ← Backend Python (FastAPI + LangGraph)
│   ├── api/                 ← Endpoints HTTP, modelos Pydantic, job store
│   ├── agents/              ← Nós do grafo LangGraph (analistas + synthesizer)
│   ├── graph/               ← Definição e compilação do grafo
│   ├── state/               ← Estado compartilhado entre os nós
│   ├── tools/               ← Tools LangChain (YouTube API, Vision, etc.)
│   └── services/            ← Serviços de infraestrutura (MongoDB)
└── frontend/                ← Frontend Next.js (React + TypeScript)
    ├── app/                 ← Páginas Next.js (App Router)
    ├── components/          ← Componentes React reutilizáveis
    ├── hooks/               ← Custom hooks
    ├── services/            ← Chamadas à API REST
    ├── store/               ← Estado global (Zustand)
    └── types/               ← Tipos TypeScript compartilhados
```

---

## 📂 Categorias

### 🤖 Agents
**Localização:** `server/agents/`
**Documentação:** [`server/agents/README.md`](server/agents/README.md)

Os nós do grafo LangGraph. Cada agent é especializado em uma dimensão de análise e executa um loop ReAct (raciocínio + uso de tools).

| Arquivo | Agent | Responsabilidade |
|---|---|---|
| `title_analyst.py` | `title_analyst_node` | Correlaciona títulos com visualizações |
| `thumbnail_analyst.py` | `thumbnail_analyst_node` | Padrões visuais de thumbnails de alto CTR |
| `comments_analyst.py` | `comments_analyst_node` | Sentimentos e demandas da audiência |
| `transcript_analyst.py` | `transcript_analyst_node` | Estrutura e conteúdo dos roteiros |
| `synthesizer.py` | `synthesizer_node` | Consolida todas as análises em JSON estruturado |

---

### 🛠️ Tools
**Localização:** `server/tools/`
**Documentação:** [`server/tools/README.md`](server/tools/README.md)

Ferramentas LangChain que os agents utilizam para coletar dados do YouTube.

| Arquivo | Conteúdo |
|---|---|
| `youtube_tools.py` | Tools `@tool` para YouTube Data API v3, Vision e Transcripts |
| `tool_executor.py` | Loop ReAct genérico: `run_agent_loop`, `execute_tool_calls`, `build_tools_map` |

---

### 🔀 Graph
**Localização:** `server/graph/`
**Documentação:** [`server/graph/README.md`](server/graph/README.md)

Definição e compilação do grafo LangGraph. Orquestra a execução paralela dos agents.

| Arquivo | Funções principais |
|---|---|
| `workflow.py` | `build_graph(llm)`, `supervisor_node`, `route_to_analysts` |

---

### 📦 State
**Localização:** `server/state/`
**Documentação:** [`server/state/README.md`](server/state/README.md)

Estado compartilhado (`TypedDict`) entre todos os nós do grafo.

| Arquivo | Conteúdo |
|---|---|
| `state.py` | `ChannelAnalysisState` — schema completo com todos os campos |

---

### 🌐 API
**Localização:** `server/api/`
**Documentação:** [`server/api/README.md`](server/api/README.md)

Camada HTTP (FastAPI). Recebe requisições, gerencia jobs assíncronos e persiste resultados.

| Arquivo | Conteúdo |
|---|---|
| `app.py` | Aplicação FastAPI, endpoints, worker assíncrono |
| `jobs.py` | `JobStore` — cache em memória + persistência MongoDB |
| `models.py` | Modelos Pydantic para request/response |

---

### 🗄️ Services
**Localização:** `server/services/`
**Documentação:** [`server/services/README.md`](server/services/README.md)

Serviços de infraestrutura desacoplados da lógica de negócio.

| Arquivo | Conteúdo |
|---|---|
| `mongo.py` | `connect_db`, `disconnect_db`, `get_db` — conexão com MongoDB via Motor |

---

### 🖥️ Frontend
**Localização:** `frontend/`
**Documentação:** [`frontend/MAP.md`](frontend/MAP.md)

Interface Next.js com App Router. Permite disparar análises e visualizar resultados.

| Diretório/Arquivo | Conteúdo |
|---|---|
| `app/page.tsx` | Página inicial — formulário de análise + lista de canais |
| `app/analysis/[channelId]/page.tsx` | Página de resultado por canal |
| `components/` | UI atômica (`Button`, `Card`, `Input`, etc.) e compostos de análise |
| `hooks/useAnalysis.ts` | Hook que orquestra polling e atualização de estado |
| `services/api.ts` | Funções de chamada à API REST |
| `store/analysisStore.ts` | Estado global Zustand |
| `types/analysis.ts` | Interfaces TypeScript para toda a camada de dados |

---

## 🔑 Variáveis de Ambiente

| Variável | Obrigatória | Onde é usada |
|---|---|---|
| `OPENAI_API_KEY` | ✅ | `server/api/app.py` (init LLM), `server/tools/youtube_tools.py` (Vision) |
| `YOUTUBE_API_KEY` | ✅ | `server/tools/youtube_tools.py` (`_get_youtube_client`) |
| `MONGODB_URI` | ⚠️ Padrão: `mongodb://localhost:27017` | `server/api/app.py` (lifespan) |
| `NEXT_PUBLIC_API_URL` | ⚠️ Padrão: `http://localhost:8000` | `frontend/services/api.ts` |

---

## 🚀 Como Rodar

```bash
# Backend
cd server
pip install -r ../requirements.txt
uvicorn server:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

---

## 📋 Fluxo de uma Análise

```
POST /api/analyze  →  job_store.create()  →  asyncio.create_task(_run_analysis_job)
                                                        ↓
                                           graph.invoke({channel_id})
                                                        ↓
                              supervisor → [title | thumbnail | comments | transcript] (paralelo)
                                                        ↓
                                                  synthesizer
                                                        ↓
                                           job_store.mark_completed()
                                                        ↓
GET /api/analyze/{job_id}  →  job_store.get(job_id)  →  retorna result + report_markdown
```
