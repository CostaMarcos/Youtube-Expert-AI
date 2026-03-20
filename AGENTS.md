# AGENTS.md — Guia de Desenvolvimento

Este documento define as convenções, padrões e contratos que todo desenvolvedor (humano ou IA) deve seguir ao adicionar ou modificar funcionalidades neste projeto.

---

## Visão Geral do Projeto

Sistema multi-agent baseado em **LangGraph** que analisa canais do YouTube e gera insumos para criação de novos vídeos (títulos, thumbnails, roteiros, etc.).

**Objetivo final:** dado um `channel_id`, produzir um pacote de recomendações acionáveis para o próximo vídeo do canal.

---

## Arquitetura do Grafo

```
START → supervisor → [title_analyst │ thumbnail_analyst │ comments_analyst │ transcript_analyst] → synthesizer → END
                              └──────────────── paralelo ────────────────┘
```

| Nó                   | Arquivo                          | Responsabilidade                                           |
|----------------------|----------------------------------|------------------------------------------------------------|
| `supervisor`         | `graph/workflow.py`              | Distribui trabalho via `Send` API (execução paralela)      |
| `title_analyst`      | `agents/title_analyst.py`        | Correlaciona títulos com visualizações                     |
| `thumbnail_analyst`  | `agents/thumbnail_analyst.py`    | Extrai padrões visuais de thumbnails de alto desempenho    |
| `comments_analyst`   | `agents/comments_analyst.py`     | Analisa sentimentos e demandas da audiência                |
| `transcript_analyst` | `agents/transcript_analyst.py`   | Analisa estrutura e conteúdo das transcrições              |
| `synthesizer`        | `agents/synthesizer.py`          | Consolida todas as análises em insumos para produção       |

---

## Estrutura de Diretórios

```
agents-Yt/
├── agents/               # Um arquivo por agent-nó do grafo
│   ├── title_analyst.py
│   ├── thumbnail_analyst.py
│   ├── comments_analyst.py
│   ├── transcript_analyst.py
│   └── synthesizer.py
├── tools/                # Tools LangChain usadas pelos agents
│   └── youtube_tools.py
├── graph/                # Definição e compilação do grafo
│   └── workflow.py
├── state/                # Estado compartilhado entre os nós
│   └── state.py
├── main.py               # Entry point CLI
├── requirements.txt
└── .env.example
```

---

## Estado Compartilhado (`ChannelAnalysisState`)

Definido em `state/state.py`. **Todo nó lê e escreve neste dict.**

| Campo                | Tipo                     | Quem escreve          | Quem lê                   |
|---------------------|--------------------------|-----------------------|---------------------------|
| `channel_id`        | `str`                    | `main.py` (input)     | todos os agents           |
| `videos_data`       | `list[dict]`             | tools / agents        | agents analistas          |
| `title_analysis`    | `dict`                   | `title_analyst`       | `synthesizer`             |
| `thumbnail_analysis`| `dict`                   | `thumbnail_analyst`   | `synthesizer`             |
| `comments_analysis` | `dict`                   | `comments_analyst`    | `synthesizer`             |
| `transcript_analysis`| `dict`                  | `transcript_analyst`  | `synthesizer`             |
| `final_insights`    | `dict`                   | `synthesizer`         | `main.py` (output)        |
| `messages`          | `list[BaseMessage]`      | todos os agents       | todos os agents           |
| `error`             | `str \| None`            | qualquer nó           | `main.py`                 |

### Regra de ouro do estado

> Cada nó retorna **somente os campos que ele mesmo alterou**. Nunca retorne campos que não foram modificados — o LangGraph faz merge automático.

```python
# ✅ Correto — retorna apenas o que o nó produziu
return {
    "title_analysis": title_analysis,
    "messages": [response],
}

# ❌ Errado — não retorne campos intocados
return {**state, "title_analysis": title_analysis}
```

---

## Como Criar um Novo Agent

Siga este checklist ao adicionar um novo agent analista:

### 1. Crie o arquivo em `agents/nome_do_agent.py`

```python
from langchain_core.messages import SystemMessage
from langchain_core.language_models import BaseChatModel
from state.state import ChannelAnalysisState
from tools.youtube_tools import <tools_necessárias>

SYSTEM_PROMPT = """<papel e instruções do agent>"""

TOOLS = [<lista de tools>]


def nome_do_agent_node(state: ChannelAnalysisState, llm: BaseChatModel) -> dict:
    """Docstring explicando o que este nó faz."""
    llm_with_tools = llm.bind_tools(TOOLS)
    messages = [SystemMessage(content=SYSTEM_PROMPT), *state.get("messages", [])]
    response = llm_with_tools.invoke(messages)

    analysis_result = {
        "agent": "nome_do_agent",
        "status": "completed",
        "raw_response": response.content,
        # campos adicionais depois que as tools forem implementadas
    }

    return {
        "nome_do_campo_no_estado": analysis_result,
        "messages": [response],
    }
```

### 2. Adicione o campo correspondente ao estado (`state/state.py`)

```python
class ChannelAnalysisState(TypedDict):
    # ...campos existentes...
    nome_do_agent_analysis: dict[str, Any]   # Descrição do que contém
```

### 3. Registre o nó no grafo (`graph/workflow.py`)

```python
# Import
from agents.nome_do_agent import nome_do_agent_node

# Adicionar nó
builder.add_node(
    "nome_do_agent",
    functools.partial(nome_do_agent_node, llm=llm),
)

# Adicionar arestas
builder.add_edge("supervisor", "nome_do_agent")   # se rodar em paralelo
builder.add_edge("nome_do_agent", "synthesizer")
```

### 4. Atualize o `supervisor_node` para incluir o novo Send

```python
return [
    # ...sends existentes...
    Send("nome_do_agent", {"channel_id": channel_id, "messages": state.get("messages", [])}),
]
```

### 5. Atualize o `synthesizer` para consumir a nova análise

Em `agents/synthesizer.py`, adicione o novo campo ao `synthesis_context`.

---

## Como Criar uma Nova Tool

Todas as tools ficam em `tools/youtube_tools.py` (ou em arquivos separados por domínio se crescer muito).

### Estrutura obrigatória

```python
from langchain_core.tools import tool

@tool
def nome_da_tool(param: str) -> dict:
    """
    Descrição clara do que a tool faz — o LLM usa este texto para decidir quando chamá-la.

    Args:
        param: Descrição do parâmetro.

    Returns:
        Descrição do retorno com os campos esperados.
    """
    # TODO: implementar
    raise NotImplementedError("Implemente <descrição>")
```

### Regras para tools

- **Sempre use `@tool`** — obrigatório para o `bind_tools` funcionar.
- **Docstring detalhada** — o LLM usa a docstring para entender quando e como chamar a tool.
- **Retorno tipado** — defina claramente os campos do dict retornado.
- **Declare no `TOOLS` do agent** que vai utilizá-la.
- **Não coloque lógica de análise** dentro da tool — ela só coleta/transforma dados. A análise fica no LLM.

---

## Convenções de Código

### Nomenclatura

| Elemento         | Convenção              | Exemplo                        |
|------------------|------------------------|--------------------------------|
| Arquivo de agent | `snake_case_analyst.py`| `title_analyst.py`             |
| Função de nó     | `<nome>_node`          | `title_analyst_node`           |
| Constante prompt | `SYSTEM_PROMPT`        | `SYSTEM_PROMPT = """..."""`    |
| Lista de tools   | `TOOLS`                | `TOOLS = [get_channel_videos]` |
| Campo no estado  | `<nome>_analysis`      | `title_analysis`               |

### Imports

Ordem obrigatória nos arquivos de agent:
1. Stdlib
2. `langchain_core` / `langgraph`
3. `state.state`
4. `tools.<módulo>`

### Tipo de retorno dos nós

Todo nó deve retornar `dict` — nunca retorne o estado inteiro, apenas os campos modificados.

---

## Injeção de LLM

O LLM **nunca é instanciado dentro dos agents**. Ele é criado em `main.py` e injetado via `functools.partial` no `build_graph`:

```python
# graph/workflow.py
builder.add_node(
    "meu_agent",
    functools.partial(meu_agent_node, llm=llm),
)
```

Isso permite trocar o modelo (ex: GPT-4o → Claude) sem tocar nos agents.

---

## Variáveis de Ambiente

Copie `.env.example` para `.env` e preencha:

| Variável            | Obrigatória | Descrição                              |
|---------------------|-------------|----------------------------------------|
| `OPENAI_API_KEY`    | ✅ Sim       | Chave da OpenAI para o LLM             |
| `YOUTUBE_API_KEY`   | ✅ Sim       | Chave da YouTube Data API v3           |

---

## Executando o Projeto

```bash
# Instalar dependências
pip install -r requirements.txt

# Configurar variáveis
cp .env.example .env
# editar .env com suas chaves

# Executar análise
python main.py --channel UCxxxxxxxxxxxxxxxxxxxxxx
python main.py --channel @nomedocanal --verbose
python main.py --channel UCxxxxxx --output resultado.json
```

---

## Manutenção da Documentação

Este projeto possui um sistema de documentação vivo. **Toda alteração no código deve ser refletida nos arquivos markdown correspondentes.**

### Arquivos de documentação e o que cobrem

| Arquivo | Atualizar quando... |
|---|---|
| [`MAP.md`](MAP.md) | Criar/deletar arquivos, mover diretórios, adicionar variáveis de ambiente, mudar o fluxo geral |
| [`server/agents/README.md`](server/agents/README.md) | Criar/editar/deletar qualquer agent em `server/agents/` |
| [`server/tools/README.md`](server/tools/README.md) | Criar/editar/deletar tools em `server/tools/youtube_tools.py` ou `server/tools/tool_executor.py` |
| [`server/graph/README.md`](server/graph/README.md) | Editar `server/graph/workflow.py` (nós, arestas, roteamento) |
| [`server/state/README.md`](server/state/README.md) | Adicionar/remover/renomear campos em `server/state/state.py` |
| [`server/api/README.md`](server/api/README.md) | Criar/editar endpoints em `server/api/app.py`, alterar `JobStore` em `jobs.py`, alterar modelos em `models.py` |
| [`server/services/README.md`](server/services/README.md) | Editar `server/services/mongo.py` ou adicionar novos serviços em `server/services/` |
| [`frontend/MAP.md`](frontend/MAP.md) | Criar/editar/deletar qualquer arquivo em `frontend/` |

### Regra obrigatória

> **Nunca finalize uma tarefa que modifique código sem antes atualizar o(s) markdown(s) correspondente(s).**

A ordem correta é sempre:
1. Fazer a alteração no código
2. Atualizar o markdown do diretório afetado (`README.md` ou `MAP.md`)
3. Se a mudança impactar a visão geral (novo arquivo, novo endpoint, novo agent), atualizar também o `MAP.md` raiz

### O que atualizar em cada tipo de operação

**Criar um arquivo novo:**
- Adicionar entrada na tabela do `README.md` do diretório
- Documentar todas as funções/classes exportadas (assinatura, o que faz, quem usa)
- Adicionar ao `MAP.md` raiz se for um componente relevante da arquitetura

**Editar um arquivo existente:**
- Atualizar a descrição da função/classe alterada no `README.md` correspondente
- Se a assinatura de uma função mudou, atualizar todas as seções que a referenciam (inclusive "Usado por" / "Chamado por")
- Se campos do estado foram alterados, atualizar `server/state/README.md` e a tabela em `MAP.md`

**Deletar um arquivo:**
- Remover a entrada do `README.md` do diretório
- Remover referências em outros `README.md` que listavam esse arquivo como dependência
- Remover do `MAP.md` raiz

---

## Roadmap de Implementação

As seguintes tools estão definidas como stub e aguardam implementação:

| Tool                      | Agent que usa           | Implementação sugerida            |
|---------------------------|-------------------------|-----------------------------------|
| `get_channel_videos`      | title, thumbnail        | YouTube Data API v3               |
| `get_video_stats`         | title, thumbnail, transcript | YouTube Data API v3          |
| `download_thumbnail`      | thumbnail               | `requests` + salvar em `/tmp`     |
| `analyze_thumbnail_visual`| thumbnail               | OpenAI Vision API ou Google Vision|
| `get_video_comments`      | comments                | YouTube Data API v3               |
| `get_video_transcript`    | transcript              | `youtube-transcript-api`          |
