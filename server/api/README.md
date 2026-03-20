# 🌐 API — `server/api/`

Camada HTTP do backend. Expõe endpoints FastAPI para disparar análises, consultar jobs e listar canais analisados.

---

## `app.py`

Aplicação FastAPI principal. Gerencia o ciclo de vida, os endpoints e a execução assíncrona dos jobs.

### Globals / Singleton

| Variável | Tipo | Descrição |
|---|---|---|
| `_llm` | `BaseChatModel \| None` | Instância singleton do LLM (inicializada no primeiro request) |
| `_graph` | `CompiledStateGraph \| None` | Grafo LangGraph compilado (inicializado no primeiro request) |

### Funções auxiliares

#### `get_llm() -> ChatOpenAI`
Inicializa e retorna o modelo de linguagem (`gpt-4o-mini`, `temperature=0.2`).
- Lê `OPENAI_API_KEY` do ambiente; encerra o processo com `sys.exit(1)` se não configurada
- **Chamada por:** `_get_graph()`

#### `_get_graph() -> CompiledStateGraph`
Retorna o grafo compilado (lazy + singleton). Inicializa LLM e grafo apenas uma vez.
- **Chamada por:** `_execute_analysis`, e pelo `lifespan` para pré-aquecimento no startup

#### `build_json_output(result: dict) -> dict`
Constrói o payload JSON estruturado a partir do resultado bruto do grafo.
- Extrai os campos de `final_insights` e adiciona `analyzed_at` e `schema_version`
- **Retorna:** dict com `channel_id`, `analyzed_at`, `schema_version`, `title_patterns`, `thumbnail_patterns`, `audience_analysis`, `content_structure`, `next_video_recommendations`
- **Chamada por:** `_run_analysis_job` para salvar no job store

#### `build_markdown_report(result: dict) -> str`
Constrói um relatório completo em Markdown com todas as análises.
- Itera sobre `title_analysis`, `thumbnail_analysis`, `comments_analysis`, `transcript_analysis`, `final_insights`
- **Chamada por:** `_run_analysis_job` para salvar no job store

#### `_run_analysis_job(job_id: str, channel_url: str) -> None` *(async)*
Worker assíncrono que executa a análise completa em background.
1. Marca o job como `running`
2. Chama `_execute_analysis` em thread pool (`asyncio.to_thread`) para não bloquear o event loop
3. Busca `channel_info` via `get_channel_info`
4. Marca o job como `completed` com resultado e relatório
5. Em caso de erro, marca como `failed`
- **Chamada por:** endpoint `POST /api/analyze` via `asyncio.create_task`

#### `_execute_analysis(channel_url: str) -> dict`
Executa o grafo LangGraph de forma **síncrona** (chamado dentro de `asyncio.to_thread`).
- Monta o `initial_state` e chama `graph.invoke(initial_state)`
- **Retorna:** estado final do grafo após a execução completa

### Lifespan (startup/shutdown)

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db(mongo_uri)   # conecta MongoDB
    await job_store.load_from_db()  # carrega jobs existentes no cache
    await asyncio.to_thread(_get_graph)  # pré-aquece o grafo
    yield
    await disconnect_db()
```

### Endpoints

| Método | Rota | Função | Descrição |
|---|---|---|---|
| `GET` | `/health` | `health()` | Status da aplicação e total de jobs rastreados |
| `POST` | `/api/analyze` | `start_analysis(request)` | Inicia análise em background, retorna `job_id` imediatamente (HTTP 202) |
| `GET` | `/api/analyze/{job_id}` | `get_analysis(job_id)` | Consulta status e resultado de um job específico |
| `GET` | `/api/jobs` | `list_jobs()` | Lista todos os jobs (todos os status) |
| `GET` | `/api/channels` | `list_completed_channels()` | Lista canais com análise concluída, consultando MongoDB diretamente |

---

## `jobs.py`

Job store thread-safe com cache em memória e persistência no MongoDB.

### Constantes

| Constante | Valor | Descrição |
|---|---|---|
| `COLLECTION` | `"analysis_jobs"` | Nome da coleção MongoDB. Usado em `app.py` para queries diretas |

### Funções auxiliares internas

#### `_job_to_doc(job: JobResponse) -> dict`
Converte `JobResponse` para documento MongoDB (usa `job_id` como `_id`).
- **Usado por:** `JobStore.create` e `JobStore._update`

#### `_doc_to_job(doc: dict) -> JobResponse`
Converte documento MongoDB para `JobResponse`.
- **Usado por:** `JobStore.load_from_db`

### Classe `JobStore`

Job store thread-safe. Mantém um cache `dict[str, JobResponse]` protegido por `threading.Lock`.

#### `load_from_db() -> None` *(async)*
Carrega todos os jobs persistidos no MongoDB para o cache em memória.
- **Chamado por:** `lifespan` no startup da aplicação

#### `create(channel_url: str) -> JobResponse` *(async)*
Registra novo job com status `queued`, persiste no MongoDB e adiciona ao cache.
- Gera `job_id` via `uuid.uuid4()`
- **Chamado por:** endpoint `POST /api/analyze`

#### `mark_running(job_id: str) -> None` *(async)*
Atualiza status para `running` e define `started_at`.
- **Chamado por:** `_run_analysis_job` em `app.py`

#### `mark_completed(job_id, channel_id, channel_info, result, report_markdown) -> None` *(async)*
Atualiza status para `completed` e salva resultado, relatório e `completed_at`.
- **Chamado por:** `_run_analysis_job` em `app.py` após sucesso

#### `mark_failed(job_id: str, error: str) -> None` *(async)*
Atualiza status para `failed` e salva mensagem de erro.
- **Chamado por:** `_run_analysis_job` em `app.py` no bloco `except`

#### `_update(job_id: str, fields: dict) -> None` *(async)*
Método base de atualização: aplica campos no cache e faz `$set` no MongoDB.
- **Chamado por:** `mark_running`, `mark_completed`, `mark_failed`

#### `get(job_id: str) -> JobResponse | None`
Leitura do cache por `job_id`.
- **Chamado por:** endpoint `GET /api/analyze/{job_id}`

#### `all() -> list[JobResponse]`
Retorna todos os jobs do cache.
- **Chamado por:** endpoint `GET /api/jobs` e `GET /health`

### Instância global

```python
job_store = JobStore()  # singleton compartilhado pela aplicação
```

---

## `models.py`

Modelos Pydantic para validação de request/response da API.

### Enum

#### `JobStatus`
Valores possíveis: `queued`, `running`, `completed`, `failed`

### Request

#### `AnalyzeRequest`
| Campo | Tipo | Descrição |
|---|---|---|
| `channel_url` | `str` | ID, handle ou URL do canal. Whitespace é removido automaticamente via `field_validator` |

### Responses

#### `JobCreatedResponse`
Retornado por `POST /api/analyze` (HTTP 202).

| Campo | Tipo |
|---|---|
| `job_id` | `str` |
| `status` | `JobStatus` |
| `channel_url` | `str` |
| `message` | `str` (default: instrução de polling) |

#### `JobResponse`
Retornado por `GET /api/analyze/{job_id}` e usado internamente pelo `JobStore`.

| Campo | Tipo | Descrição |
|---|---|---|
| `job_id` | `str` | |
| `status` | `JobStatus` | |
| `channel_url` | `str` | |
| `channel_id` | `str \| None` | Preenchido após conclusão |
| `result` | `dict \| None` | JSON estruturado com a análise completa |
| `report_markdown` | `str \| None` | Relatório em Markdown |
| `error` | `str \| None` | Mensagem de erro se `status=failed` |
| `created_at` | `datetime` | |
| `started_at` | `datetime \| None` | |
| `completed_at` | `datetime \| None` | |

#### `JobListResponse`
Retornado por `GET /api/jobs`.

| Campo | Tipo |
|---|---|
| `total` | `int` |
| `jobs` | `list[JobResponse]` |

#### `ChannelSummary`
Item de `ChannelListResponse`. Retornado por `GET /api/channels`.

| Campo | Tipo |
|---|---|
| `job_id` | `str` |
| `channel_url` | `str` |
| `channel_id` | `str \| None` |
| `completed_at` | `datetime \| None` |
| `channel_info` | `dict \| None` |

#### `ChannelListResponse`
Retornado por `GET /api/channels`.

| Campo | Tipo |
|---|---|
| `total` | `int` |
| `channels` | `list[ChannelSummary]` |

---

## Dependências entre arquivos da `api/`

```
app.py   ──→  api/jobs.py          (job_store, COLLECTION)
         ──→  api/models.py        (AnalyzeRequest, JobCreatedResponse, etc.)
         ──→  services/mongo.py    (connect_db, disconnect_db, get_db)
         ──→  tools/youtube_tools.py (get_channel_info)
         ──→  graph/workflow.py    (build_graph)  ← importado lazy dentro de _get_graph()

jobs.py  ──→  api/models.py        (JobResponse, JobStatus)
         ──→  services/mongo.py    (get_db)
```
