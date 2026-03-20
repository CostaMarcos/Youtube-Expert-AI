# 🖥️ Frontend — `frontend/`

Interface Next.js (App Router) para disparar análises de canais do YouTube e visualizar resultados.

**Stack:** Next.js 14+, React, TypeScript, Tailwind CSS, Zustand, Axios.

---

## Estrutura de Diretórios

```
frontend/
├── app/                        ← Páginas (Next.js App Router)
│   ├── layout.tsx              ← Layout raiz (Header + Footer)
│   ├── page.tsx                ← Página inicial (formulário + lista de canais)
│   └── analysis/[channelId]/
│       └── page.tsx            ← Página de resultado de análise
├── components/
│   ├── ui/                     ← Componentes atômicos reutilizáveis
│   │   ├── Button.tsx
│   │   ├── Card.tsx
│   │   ├── Input.tsx
│   │   ├── Badge.tsx
│   │   └── Spinner.tsx
│   ├── layout/                 ← Componentes estruturais
│   │   ├── Header.tsx
│   │   └── Footer.tsx
│   └── analysis/               ← Componentes de domínio
│       ├── AnalysisForm.tsx    ← Formulário para inserir URL do canal
│       ├── AnalyzedChannelsList.tsx ← Lista de canais já analisados
│       └── ChannelCard.tsx     ← Card de um canal na listagem
├── hooks/
│   └── useAnalysis.ts          ← Hook que orquestra polling e estado da análise
├── services/
│   └── api.ts                  ← Funções de chamada à API REST
├── store/
│   └── analysisStore.ts        ← Estado global Zustand
├── types/
│   └── analysis.ts             ← Interfaces TypeScript para toda a camada de dados
└── lib/
    └── utils.ts                ← Utilitários gerais (ex: cn para classnames)
```

---

## `types/analysis.ts`

Fonte da verdade de todos os tipos TypeScript do projeto frontend.

| Interface/Type | Descrição | Usado em |
|---|---|---|
| `AnalysisRequest` | `{ channel_url: string }` — payload do POST `/api/analyze` | `services/api.ts`, `hooks/useAnalysis.ts` |
| `AgentStatus` | `'pending' \| 'running' \| 'done' \| 'error'` | `store/analysisStore.ts` |
| `ChannelInfo` | Metadados de um canal (title, handle, subscriberCount, etc.) | `store/analysisStore.ts`, `components/analysis/ChannelCard.tsx` |
| `FinalInsights` | Resultado estruturado: `recommended_titles`, `thumbnail_guidelines`, `content_suggestions`, etc. | `store/analysisStore.ts` |
| `AnalysisState` | Estado completo de uma análise (todas as análises + final_insights) | `store/analysisStore.ts`, `hooks/useAnalysis.ts` |
| `AnalysisResponse` | Extends `AnalysisState` + `job_id` e `status` | `services/api.ts`, `hooks/useAnalysis.ts` |
| `CompletedChannel` | Item de canal concluído para listagem | `services/api.ts` |
| `CompletedChannelsResponse` | `{ total, channels[] }` | `services/api.ts` |

---

## `services/api.ts`

Camada de acesso à API REST. Usa Axios com `baseURL` configurável via `NEXT_PUBLIC_API_URL`.

### Instância Axios

```ts
export const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000',
  timeout: 120_000,
})
```

Interceptor de erro transforma `response.data.detail` em `Error` para facilitar tratamento.

### Funções

#### `startAnalysis(req: AnalysisRequest) -> Promise<AnalysisResponse>`
`POST /api/analyze` — dispara análise e retorna job com `job_id`.
- **Chamada por:** `hooks/useAnalysis.ts`

#### `getAnalysisStatus(jobId: string) -> Promise<AnalysisResponse>`
`GET /api/analyze/{jobId}` — consulta status e resultado de um job.
- **Chamada por:** `hooks/useAnalysis.ts` durante polling

#### `getAnalyzedChannels() -> Promise<CompletedChannelsResponse>`
`GET /api/channels` — lista canais com análise concluída.
- **Chamada por:** `hooks/useAnalysis.ts` e `app/page.tsx`

---

## `store/analysisStore.ts`

Estado global usando **Zustand**. Hook exportado: `useAnalysisStore`.

### Estado

| Campo | Tipo | Descrição |
|---|---|---|
| `channelId` | `string` | ID/URL do canal sendo analisado |
| `status` | `'idle' \| 'running' \| 'done' \| 'error'` | Status geral da análise |
| `agentStatuses` | `Record<string, AgentStatus>` | Status individual de cada agent |
| `titleAnalysis` | `Record<string, unknown> \| null` | Resultado do agent de títulos |
| `thumbnailAnalysis` | `Record<string, unknown> \| null` | Resultado do agent de thumbnails |
| `commentsAnalysis` | `Record<string, unknown> \| null` | Resultado do agent de comentários |
| `transcriptAnalysis` | `Record<string, unknown> \| null` | Resultado do agent de transcrições |
| `finalInsights` | `FinalInsights \| null` | Insights finais consolidados |
| `analyzedChannels` | `ChannelInfo[]` | Lista de canais já analisados |
| `error` | `string \| null` | Mensagem de erro |

### Actions

| Action | Descrição | Chamada por |
|---|---|---|
| `setChannelId(id)` | Atualiza o canal alvo | `components/analysis/AnalysisForm.tsx` |
| `startAnalysis()` | Define status como `running` e limpa erros | `hooks/useAnalysis.ts` |
| `updateAgentStatus(agent, status)` | Atualiza status individual de um agent | `hooks/useAnalysis.ts` |
| `setAnalysisResult(result)` | Popula todas as análises e muda status para `done` | `hooks/useAnalysis.ts` |
| `addAnalyzedChannel(channel)` | Adiciona canal à lista (sem duplicatas) | `hooks/useAnalysis.ts` |
| `setAnalyzedChannels(channels)` | Substitui a lista inteira de canais | `hooks/useAnalysis.ts` |
| `reset()` | Limpa todo o estado de análise | `components/analysis/AnalysisForm.tsx` |

---

## `hooks/useAnalysis.ts`

Custom hook que orquestra o fluxo completo: disparar análise → polling até conclusão → atualizar store.

- Chama `startAnalysis` da API, depois faz polling em `getAnalysisStatus` com intervalo
- Atualiza `analysisStore` com progresso e resultado final
- **Usado por:** `app/page.tsx`, `app/analysis/[channelId]/page.tsx`

---

## `app/` — Páginas

### `layout.tsx`
Layout raiz com `Header` e `Footer`. Envolve todas as páginas.

### `page.tsx` (rota `/`)
Página inicial. Composta por:
- `AnalysisForm` — formulário para inserir URL do canal
- `AnalyzedChannelsList` — lista de canais já analisados (carregada do backend)

### `app/analysis/[channelId]/page.tsx` (rota `/analysis/:channelId`)
Página de resultado. Exibe os dados de `final_insights` de uma análise concluída.

---

## `components/`

### `ui/` — Componentes Atômicos

| Componente | Descrição |
|---|---|
| `Button.tsx` | Botão com variantes de estilo |
| `Card.tsx` | Container com borda e sombra |
| `Input.tsx` | Campo de texto controlado |
| `Badge.tsx` | Tag de status/label |
| `Spinner.tsx` | Indicador de carregamento |

### `layout/`

| Componente | Descrição |
|---|---|
| `Header.tsx` | Cabeçalho global com logo/navegação |
| `Footer.tsx` | Rodapé global |

### `analysis/` — Componentes de Domínio

| Componente | Descrição | Usa |
|---|---|---|
| `AnalysisForm.tsx` | Formulário com campo de URL e botão de análise | `useAnalysisStore`, `hooks/useAnalysis.ts` |
| `AnalyzedChannelsList.tsx` | Grid de canais analisados | `ChannelCard`, `useAnalysisStore` |
| `ChannelCard.tsx` | Card com thumbnail, nome, stats e link para resultado | `types/analysis.ts (ChannelInfo)` |

---

## `lib/utils.ts`

Utilitários genéricos. Geralmente exporta `cn(...)` para combinar classes Tailwind condicionalmente (baseado em `clsx` + `tailwind-merge`).
