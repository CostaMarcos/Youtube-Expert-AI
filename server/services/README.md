# 🗄️ Services — `server/services/`

Serviços de infraestrutura desacoplados da lógica de negócio. Atualmente contém apenas a camada de conexão com o MongoDB.

---

## `mongo.py`

Gerencia a conexão com o MongoDB usando **Motor** (driver assíncrono para Python).

### Globals

| Variável | Tipo | Descrição |
|---|---|---|
| `_client` | `AsyncIOMotorClient \| None` | Instância singleton do cliente Motor |
| `DB_NAME` | `str` | `"youtube_analyzer"` — nome fixo do banco de dados |

### Funções

#### `connect_db(uri: str) -> None` *(async)*
Inicializa o cliente Motor e verifica a conexão com um `ping`.

- Armazena o cliente em `_client` (global)
- Lança exceção se o MongoDB não estiver acessível
- **Chamada por:** `api/app.py` no `lifespan` (startup)

```python
await connect_db("mongodb://localhost:27017")
```

#### `disconnect_db() -> None` *(async)*
Fecha a conexão com o MongoDB e limpa o singleton.

- **Chamada por:** `api/app.py` no `lifespan` (shutdown)

#### `get_db() -> AsyncIOMotorDatabase`
Retorna a instância da database `youtube_analyzer`.

- Lança `RuntimeError` se chamada antes de `connect_db`
- **Chamada por:**
  - `api/jobs.py` — em todos os métodos do `JobStore` para acessar a coleção `analysis_jobs`
  - `api/app.py` — no endpoint `GET /api/channels` para query direta no MongoDB

---

### Coleções do banco `youtube_analyzer`

| Coleção | Arquivo que escreve | Arquivo que lê |
|---|---|---|
| `analysis_jobs` | `api/jobs.py` (`JobStore`) | `api/jobs.py`, `api/app.py` (endpoint `/api/channels`) |

---

### Dependências

```
mongo.py  ←  api/jobs.py    (get_db — acesso à coleção analysis_jobs)
          ←  api/app.py     (connect_db, disconnect_db — lifespan; get_db — endpoint /api/channels)
```
