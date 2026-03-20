# 🛠️ Tools — `server/tools/`

Duas responsabilidades distintas neste diretório:
- **`youtube_tools.py`** — tools `@tool` LangChain que os agents chamam para coletar dados
- **`tool_executor.py`** — motor genérico do loop ReAct usado por todos os agents

---

## `youtube_tools.py`

Integra YouTube Data API v3, OpenAI Vision e `youtube-transcript-api`.

### Helpers internos (sem `@tool` — não expostos ao LLM)

#### `_get_youtube_client() -> Resource`
Constrói e retorna o cliente autenticado da YouTube Data API v3.
- Lê `YOUTUBE_API_KEY` do ambiente (`.env`)
- Lança `ValueError` se a chave não estiver configurada
- **Usado por:** `get_channel_info`, `get_channel_videos`, `get_video_stats`, `get_video_comments`

#### `_resolve_channel_id(channel_id_or_handle: str) -> str`
Normaliza qualquer formato de canal para um `channel_id` canônico (`UCxxxxxx`).
- Aceita: `UCxxxxxx`, `@handle`, `https://youtube.com/@handle`, `https://youtube.com/channel/UCxx`, URLs legadas `/c/` e `/user/`
- Faz chamada à API apenas quando necessário (handle ou username legado)
- **Usado por:** `get_channel_info`, `get_channel_videos`

#### `_best_thumbnail_url(thumbnails: dict) -> str`
Retorna a URL da thumbnail na melhor resolução disponível.
- Ordem de preferência: `maxres` → `high` → `medium` → `default`
- **Usado por:** `get_channel_info`, `get_channel_videos`

---

### Tools de canal (sem `@tool`)

#### `get_channel_info(channel_id: str) -> dict`
Retorna metadados completos de um canal do YouTube.

> ⚠️ Não tem `@tool` — é chamada diretamente pelo código, não pelo LLM.

- **Retorna:** `channel_id`, `title`, `description`, `custom_url`, `published_at`, `country`, `thumbnail_url`, `banner_url`, `subscriber_count`, `view_count`, `video_count`, `keywords`
- **Chamada por:** `api/app.py` em `_run_analysis_job` para enriquecer o job após análise

---

### Tools do `title_analyst` e `thumbnail_analyst`

#### `@tool get_channel_videos(channel_id: str, max_results: int = 4) -> list[dict]`
Lista os vídeos mais recentes de um canal com métricas básicas.

- Obtém o playlist de uploads do canal, depois busca estatísticas em lote
- **Retorna por vídeo:** `video_id`, `title`, `published_at`, `view_count`, `like_count`, `comment_count`, `thumbnail_url`
- **Usada por:** `title_analyst`, `thumbnail_analyst`, `comments_analyst`, `transcript_analyst` (todos os agents)

#### `@tool get_video_stats(video_ids: list[str]) -> list[dict]`
Estatísticas detalhadas para uma lista de IDs de vídeos.

- Faz requisições em lotes de 50 (limite da API)
- **Retorna por vídeo:** `video_id`, `title`, `view_count`, `like_count`, `comment_count`, `duration`, `tags`
- **Usada por:** `title_analyst`, `thumbnail_analyst`, `transcript_analyst`

---

### Tools do `thumbnail_analyst`

#### `@tool download_thumbnail(thumbnail_url: str) -> str`
Faz download de uma thumbnail e retorna como string base64 (data URI).

- Formato retornado: `data:image/jpeg;base64,...`
- **Usada por:** `thumbnail_analyst` (raramente — `analyze_thumbnail_visual` aceita URL diretamente)

#### `@tool analyze_thumbnail_visual(thumbnail_url: str) -> dict`
Analisa características visuais de uma thumbnail via OpenAI Vision (`gpt-4o-mini`).

- Lê `OPENAI_API_KEY` do ambiente
- Analisa: cores dominantes, presença de rosto/expressão, texto sobreposto, objetos, composição, brilho/contraste, tags de estilo
- **Retorna:** `{ "description": "<análise detalhada em PT>", "thumbnail_url": "..." }`
- **Usada por:** `thumbnail_analyst`

---

### Tools do `comments_analyst`

#### `@tool get_video_comments(video_id: str, max_results: int = 100) -> list[dict]`
Retorna os comentários mais relevantes de um vídeo.

- Usa `order="relevance"` na API
- Trata graciosamente vídeos com comentários desativados (retorna lista vazia)
- **Retorna por comentário:** `comment_id`, `text`, `author`, `like_count`, `published_at`, `reply_count`
- **Usada por:** `comments_analyst`

---

### Tools do `transcript_analyst`

#### `@tool get_video_transcript(video_id: str, language: str = "pt") -> str`
Extrai a transcrição completa de um vídeo como texto único.

- Usa `youtube-transcript-api`
- Fallback automático de idioma: `pt` → `en` → `es` → qualquer disponível
- Retorna mensagem de erro descritiva se transcrição não disponível (não lança exceção)
- **Usada por:** `transcript_analyst`

---

## `tool_executor.py`

Motor genérico do loop ReAct. Usado por todos os agents analistas para executar o ciclo LLM ↔ Tools.

### Funções

#### `build_tools_map(tools: list[BaseTool]) -> dict[str, BaseTool]`
Converte lista de tools em dicionário `{nome: tool}` para lookup rápido.

- **Usado por:** todos os agents analistas (chamado no início de cada `<nome>_node`)

#### `execute_tool_calls(response, tools_map: dict[str, BaseTool]) -> list[ToolMessage]`
Executa todas as `tool_calls` de uma `AIMessage` e retorna `ToolMessage`s.

- Itera sobre `response.tool_calls`
- Chama `tools_map[tool_name].invoke(tool_args)` para cada tool
- Serializa o resultado como JSON (com fallback `str` para tipos não-serializáveis)
- Erros de execução são capturados e retornados como string de erro (não propagam exceção)
- **Usado por:** `run_agent_loop`

#### `run_agent_loop(llm_with_tools, messages, tools_map, max_iterations=10) -> tuple[AIMessage, list]`
Executa o loop ReAct completo até o LLM parar de chamar tools.

- **Algoritmo:**
  1. Invoca o LLM com as mensagens atuais
  2. Se a resposta não tem `tool_calls` → retorna
  3. Executa as tool calls via `execute_tool_calls`
  4. Adiciona resultados ao histórico e repete
- `max_iterations=10` evita loops infinitos
- **Retorna:** `(final_response, all_new_messages)` — a resposta final e todas as mensagens geradas no loop
- **Usado por:** `title_analyst_node`, `thumbnail_analyst_node`, `comments_analyst_node`, `transcript_analyst_node`

---

## Mapa de uso das tools por agent

| Tool | title | thumbnail | comments | transcript |
|---|:---:|:---:|:---:|:---:|
| `get_channel_videos` | ✅ | ✅ | ✅ | ✅ |
| `get_video_stats` | ✅ | ✅ | — | ✅ |
| `analyze_thumbnail_visual` | — | ✅ | — | — |
| `download_thumbnail` | — | ✅ | — | — |
| `get_video_comments` | — | — | ✅ | — |
| `get_video_transcript` | — | — | — | ✅ |
