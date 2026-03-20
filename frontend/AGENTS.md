# AGENTS.md — Frontend (Next.js)

Este documento define as convenções, padrões e contratos que todo desenvolvedor (humano ou IA) deve seguir ao construir ou modificar o frontend desta aplicação.

---

## Visão Geral

Interface web para o sistema multi-agent de análise de canais do YouTube. O usuário fornece um `channel_id` ou `@handle`, acompanha o progresso da análise em tempo real e visualiza os insumos gerados para o próximo vídeo.

**Stack:**

| Camada              | Tecnologia              |
|---------------------|-------------------------|
| Framework           | Next.js 14 (App Router) |
| Estilização         | Tailwind CSS            |
| Controle de Estado  | Zustand                 |
| Requisições HTTP    | Axios                   |
| Linguagem           | TypeScript              |

---

## Estrutura de Diretórios

```
frontend/
├── app/                        # App Router do Next.js
│   ├── layout.tsx              # Layout raiz (fonte, metadata, providers)
│   ├── page.tsx                # Página inicial — formulário de análise
│   ├── analysis/
│   │   └── [channelId]/
│   │       └── page.tsx        # Página de resultado da análise
│   └── globals.css             # Import do Tailwind
├── components/
│   ├── ui/                     # Componentes genéricos reutilizáveis
│   │   ├── Button.tsx
│   │   ├── Input.tsx
│   │   ├── Card.tsx
│   │   ├── Badge.tsx
│   │   └── Spinner.tsx
│   ├── analysis/               # Componentes específicos da análise
│   │   ├── AnalysisForm.tsx    # Formulário de entrada do channel_id
│   │   ├── ProgressTracker.tsx # Exibe o progresso dos agents em tempo real
│   │   ├── InsightsPanel.tsx   # Exibe os final_insights do synthesizer
│   │   ├── TitleInsights.tsx   # Resultado do title_analyst
│   │   ├── ThumbnailInsights.tsx
│   │   ├── CommentsInsights.tsx
│   │   └── TranscriptInsights.tsx
│   └── layout/
│       ├── Header.tsx
│       └── Footer.tsx
├── store/                      # Stores Zustand (um arquivo por domínio)
│   └── analysisStore.ts        # Estado global da análise
├── services/                   # Camada de acesso à API (axios)
│   └── api.ts                  # Instância axios + funções de requisição
├── hooks/                      # Custom hooks
│   └── useAnalysis.ts          # Orquestra store + chamadas de serviço
├── types/                      # Tipos TypeScript compartilhados
│   └── analysis.ts             # Interfaces do domínio
├── lib/                        # Utilitários e helpers
│   └── utils.ts                # cn(), formatters, etc.
├── public/                     # Assets estáticos
├── tailwind.config.ts
├── next.config.ts
├── tsconfig.json
└── package.json
```

---

## Controle de Estado (Zustand)

Todo estado global da aplicação vive nas stores do Zustand em `store/`. Cada arquivo define **um domínio** de estado.

### `store/analysisStore.ts`

```ts
import { create } from 'zustand'
import { AnalysisState, AgentStatus, FinalInsights } from '@/types/analysis'

interface AnalysisStore {
  // Estado
  channelId: string
  status: 'idle' | 'running' | 'done' | 'error'
  agentStatuses: Record<string, AgentStatus>
  titleAnalysis: Record<string, unknown> | null
  thumbnailAnalysis: Record<string, unknown> | null
  commentsAnalysis: Record<string, unknown> | null
  transcriptAnalysis: Record<string, unknown> | null
  finalInsights: FinalInsights | null
  error: string | null

  // Actions
  setChannelId: (id: string) => void
  startAnalysis: () => void
  updateAgentStatus: (agent: string, status: AgentStatus) => void
  setAnalysisResult: (result: AnalysisState) => void
  reset: () => void
}

export const useAnalysisStore = create<AnalysisStore>((set) => ({
  channelId: '',
  status: 'idle',
  agentStatuses: {},
  titleAnalysis: null,
  thumbnailAnalysis: null,
  commentsAnalysis: null,
  transcriptAnalysis: null,
  finalInsights: null,
  error: null,

  setChannelId: (id) => set({ channelId: id }),
  startAnalysis: () => set({ status: 'running', error: null }),
  updateAgentStatus: (agent, status) =>
    set((state) => ({
      agentStatuses: { ...state.agentStatuses, [agent]: status },
    })),
  setAnalysisResult: (result) =>
    set({
      status: 'done',
      titleAnalysis: result.title_analysis,
      thumbnailAnalysis: result.thumbnail_analysis,
      commentsAnalysis: result.comments_analysis,
      transcriptAnalysis: result.transcript_analysis,
      finalInsights: result.final_insights,
    }),
  reset: () =>
    set({
      status: 'idle',
      agentStatuses: {},
      titleAnalysis: null,
      thumbnailAnalysis: null,
      commentsAnalysis: null,
      transcriptAnalysis: null,
      finalInsights: null,
      error: null,
    }),
}))
```

### Regras da Store

- **Um arquivo por domínio** — não misture estados não relacionados.
- **Actions são funções síncronas simples** — lógica assíncrona fica nos hooks, não nas actions.
- **Nunca acesse a store diretamente em `services/`** — apenas em hooks ou componentes.
- **Use seletores granulares** para evitar re-renders desnecessários:

```ts
// ✅ Correto — só re-renderiza quando finalInsights mudar
const finalInsights = useAnalysisStore((s) => s.finalInsights)

// ❌ Errado — re-renderiza em qualquer mudança da store
const store = useAnalysisStore()
```

---

## Integração com API (Axios)

Toda comunicação com o backend vive em `services/api.ts`.

### Instância Axios

```ts
// services/api.ts
import axios from 'axios'

export const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000',
  headers: { 'Content-Type': 'application/json' },
  timeout: 120_000, // análise pode demorar — timeout generoso
})

// Interceptor de erros global
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message = error.response?.data?.detail ?? error.message
    return Promise.reject(new Error(message))
  },
)
```

### Funções de Requisição

Cada endpoint da API tem uma função dedicada e tipada:

```ts
// services/api.ts (continuação)
import { AnalysisRequest, AnalysisResponse } from '@/types/analysis'

export async function startAnalysis(req: AnalysisRequest): Promise<AnalysisResponse> {
  const { data } = await api.post<AnalysisResponse>('/analyze', req)
  return data
}

export async function getAnalysisStatus(jobId: string): Promise<AnalysisResponse> {
  const { data } = await api.get<AnalysisResponse>(`/analyze/${jobId}`)
  return data
}
```

### Regras de API

- **Nunca use `fetch` diretamente** — use sempre as funções de `services/api.ts`.
- **Erros são relançados como `Error`** pelo interceptor — trate-os no hook com `try/catch`.
- **Variáveis de ambiente com prefixo `NEXT_PUBLIC_`** para valores expostos ao browser.

---

## Custom Hooks

A orquestração de estado + chamadas de serviço acontece nos hooks de `hooks/`.

### `hooks/useAnalysis.ts`

```ts
import { useAnalysisStore } from '@/store/analysisStore'
import { startAnalysis } from '@/services/api'

export function useAnalysis() {
  const { channelId, status, finalInsights, error, startAnalysis: setRunning, setAnalysisResult } =
    useAnalysisStore()

  async function runAnalysis() {
    setRunning()
    try {
      const result = await startAnalysis({ channel_id: channelId })
      setAnalysisResult(result)
    } catch (err) {
      useAnalysisStore.setState({ status: 'error', error: (err as Error).message })
    }
  }

  return { channelId, status, finalInsights, error, runAnalysis }
}
```

### Regras de Hooks

- **Um hook por caso de uso** — não crie hooks genéricos demais.
- **Lógica assíncrona fica no hook**, não no componente nem na store.
- **Expo nha apenas o que o componente precisa** — não retorne a store inteira.

---

## Tipos (`types/analysis.ts`)

```ts
export interface AnalysisRequest {
  channel_id: string
}

export type AgentStatus = 'pending' | 'running' | 'done' | 'error'

export interface AnalysisState {
  channel_id: string
  title_analysis: Record<string, unknown>
  thumbnail_analysis: Record<string, unknown>
  comments_analysis: Record<string, unknown>
  transcript_analysis: Record<string, unknown>
  final_insights: FinalInsights
  error?: string
}

export interface FinalInsights {
  recommended_titles: string[]
  thumbnail_guidelines: string[]
  content_suggestions: string[]
  audience_demands: string[]
  raw_synthesis: string
}

export interface AnalysisResponse extends AnalysisState {
  job_id?: string
  status: 'running' | 'done' | 'error'
}
```

---

## Componentes

### Regras Gerais

- **Componentes `ui/`** — sem lógica de negócio, sem acesso à store. Recebem tudo via props.
- **Componentes `analysis/`** — podem usar hooks e acessar a store diretamente.
- **Server Components por padrão** — use `'use client'` apenas quando necessário (interatividade, hooks, store).
- **Props tipadas explicitamente** — nunca use `any`.

```ts
// ✅ Correto
interface ButtonProps {
  label: string
  onClick: () => void
  disabled?: boolean
  variant?: 'primary' | 'secondary'
}

export function Button({ label, onClick, disabled, variant = 'primary' }: ButtonProps) { ... }
```

### Quando usar `'use client'`

| Situação                          | Diretiva necessária |
|-----------------------------------|---------------------|
| Usa `useState`, `useEffect`       | `'use client'`      |
| Acessa store Zustand              | `'use client'`      |
| Usa handlers de evento (onClick)  | `'use client'`      |
| Apenas renderiza dados estáticos  | Não precisa         |
| Faz fetch no servidor (async)     | Não precisa         |

---

## Variáveis de Ambiente

Crie `.env.local` na raiz de `frontend/`:

| Variável                  | Obrigatória | Descrição                          |
|---------------------------|-------------|------------------------------------|
| `NEXT_PUBLIC_API_URL`     | ✅ Sim       | URL base da API do backend         |

---

## Convenções de Código

### Nomenclatura

| Elemento             | Convenção           | Exemplo                    |
|----------------------|---------------------|----------------------------|
| Componente           | `PascalCase`        | `InsightsPanel.tsx`        |
| Hook                 | `camelCase` + `use` | `useAnalysis.ts`           |
| Store                | `camelCase` + `Store` | `analysisStore.ts`       |
| Função de serviço    | `camelCase`         | `startAnalysis`            |
| Tipo/Interface       | `PascalCase`        | `FinalInsights`            |
| Arquivo de tipo      | `camelCase`         | `analysis.ts`              |
| Variável de ambiente | `SCREAMING_SNAKE`   | `NEXT_PUBLIC_API_URL`      |

### Imports

Ordem obrigatória:
1. React / Next.js
2. Bibliotecas externas (`axios`, `zustand`)
3. `@/store/...`
4. `@/services/...`
5. `@/hooks/...`
6. `@/components/...`
7. `@/types/...`
8. `@/lib/...`

Use o alias `@/` para todos os imports internos (configurado em `tsconfig.json`).

---

## Executando o Frontend

```bash
cd frontend

# Instalar dependências
npm install

# Configurar variáveis
cp .env.example .env.local
# editar .env.local

# Desenvolvimento
npm run dev

# Build de produção
npm run build && npm start
```
