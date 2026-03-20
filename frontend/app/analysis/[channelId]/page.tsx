'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import Image from 'next/image'
import { Badge } from '@/components/ui/Badge'
import { Card } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Spinner } from '@/components/ui/Spinner'
import { formatNumber, formatDate } from '@/lib/utils'
import { useRouter } from 'next/navigation'
import { getJob, deleteJob } from '@/services/api'
import { JobResponse } from '@/types/analysis'

const AGENTS = [
  { name: 'Títulos',      key: 'title' },
  { name: 'Thumbnails',   key: 'thumbnail' },
  { name: 'Comentários',  key: 'comments' },
  { name: 'Transcrições', key: 'transcript' },
]

/** Normaliza itens de array que podem ser string ou objeto {title, rationale, ...} */
function toStr(item: unknown): string {
  if (typeof item === 'string') return item
  if (item && typeof item === 'object') {
    const obj = item as Record<string, unknown>
    if (typeof obj.title === 'string') return obj.rationale ? `${obj.title} — ${obj.rationale}` : obj.title
    return JSON.stringify(obj)
  }
  return String(item)
}

interface Props {
  params: { channelId: string }
}

export default function ChannelAnalysisPage({ params }: Props) {
  const jobId = decodeURIComponent(params.channelId)

  const [job, setJob] = useState<JobResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [deleting, setDeleting] = useState(false)
  const router = useRouter()

  useEffect(() => {
    getJob(jobId)
      .then(setJob)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [jobId])

  if (loading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <Spinner />
      </div>
    )
  }

  if (error || !job) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-10 text-center">
        <p className="text-zinc-500">Análise não encontrada.</p>
        <Link href="/" className="mt-4 inline-block text-sm text-red-600 hover:underline">
          ← Voltar
        </Link>
      </div>
    )
  }

  const info = job.channel_info
  const result = job.result
  const rec = result?.next_video_recommendations
  const titles = rec?.title_suggestions ?? []
  const thumbnailInsights = result?.thumbnail_patterns?.insights ?? []
  const demands = result?.audience_analysis?.main_demands ?? []
  const contentSuggestions = result?.content_structure?.narrative_structure ?? []
  const isCompleted = job.status === 'completed'

  return (
    <div className="mx-auto max-w-3xl px-4 py-10">
      {/* Back */}
      <Link
        href="/"
        className="inline-flex items-center gap-1.5 text-sm text-zinc-400 hover:text-zinc-700 dark:hover:text-zinc-200 transition-colors mb-8"
      >
        <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M15 19l-7-7 7-7" />
        </svg>
        Voltar
      </Link>

      {/* Channel header */}
      <div className="flex items-center gap-5 mb-8">
        <div className="relative h-20 w-20 shrink-0 overflow-hidden rounded-full ring-4 ring-white dark:ring-zinc-900 shadow-md">
          {info?.thumbnail_url ? (
            <Image
              src={info.thumbnail_url}
              alt={info.title}
              fill
              className="object-cover"
              unoptimized
            />
          ) : (
            <div className="flex h-full w-full items-center justify-center bg-zinc-200 text-2xl font-bold text-zinc-500 dark:bg-zinc-700 dark:text-zinc-300">
              {(info?.title ?? job.channel_url).charAt(0).toUpperCase()}
            </div>
          )}
        </div>
        <div>
          <h1 className="text-2xl font-bold text-zinc-900 dark:text-zinc-100">
            {info?.title ?? job.channel_url}
          </h1>
          {info?.custom_url && (
            <p className="text-sm text-zinc-400">@{info.custom_url.replace(/^@/, '')}</p>
          )}
          {info && (
            <div className="mt-2 flex flex-wrap gap-2">
              <Badge label={`${formatNumber(info.subscriber_count)} inscritos`} variant="info" />
              <Badge label={`${formatNumber(info.video_count)} vídeos`} />
              <Badge label={`${formatNumber(info.view_count)} views`} />
            </div>
          )}
          {job.completed_at && (
            <p className="mt-1 text-xs text-zinc-400">
              Analisado em {formatDate(job.completed_at)}
            </p>
          )}
        </div>
      </div>

      {info?.description && (
        <p className="mb-8 text-sm text-zinc-500 dark:text-zinc-400 leading-relaxed line-clamp-3">
          {info.description}
        </p>
      )}

      {/* Agent status */}
      <section className="mb-8">
        <h2 className="mb-3 text-xs font-semibold uppercase tracking-widest text-zinc-400">
          Agentes
        </h2>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {AGENTS.map((agent) => (
            <Card key={agent.key} className="flex flex-col items-center gap-2 py-4 text-center">
              <span className={`flex h-8 w-8 items-center justify-center rounded-full ${isCompleted ? 'bg-green-100 dark:bg-green-900/30' : 'bg-zinc-100 dark:bg-zinc-800'}`}>
                {isCompleted ? (
                  <svg className="h-4 w-4 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                  </svg>
                ) : (
                  <svg className="h-4 w-4 text-zinc-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                )}
              </span>
              <span className="text-xs font-medium text-zinc-700 dark:text-zinc-300">{agent.name}</span>
              <Badge label={isCompleted ? 'concluído' : job.status} variant={isCompleted ? 'success' : 'default'} />
            </Card>
          ))}
        </div>
      </section>

      {/* No results yet */}
      {!isCompleted && (
        <Card className="py-10 text-center text-sm text-zinc-500">
          {job.status === 'failed'
            ? `Análise falhou: ${job.error ?? 'erro desconhecido'}`
            : 'A análise está em andamento. Volte em instantes.'}
        </Card>
      )}

      {/* Results */}
      {isCompleted && result && (
        <>
          {/* Recommended titles */}
          {titles.length > 0 && (
            <section className="mb-6">
              <h2 className="mb-3 text-xs font-semibold uppercase tracking-widest text-zinc-400">
                Títulos Recomendados
              </h2>
              <Card className="divide-y divide-zinc-100 dark:divide-zinc-800 p-0 overflow-hidden">
                {titles.map((title, i) => (
                  <div key={i} className="flex items-center gap-3 px-4 py-3">
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-red-50 dark:bg-red-900/20 text-xs font-bold text-red-600">
                      {i + 1}
                    </span>
                    <p className="text-sm text-zinc-800 dark:text-zinc-200">{toStr(title)}</p>
                  </div>
                ))}
              </Card>
            </section>
          )}

          {/* Two-column insights */}
          <div className="mb-6 grid gap-6 sm:grid-cols-2">
            {thumbnailInsights.length > 0 && (
              <section>
                <h2 className="mb-3 text-xs font-semibold uppercase tracking-widest text-zinc-400">
                  Diretrizes de Thumbnail
                </h2>
                <Card>
                  <ul className="space-y-2">
                    {thumbnailInsights.map((g, i) => (
                      <li key={i} className="flex items-start gap-2 text-sm text-zinc-700 dark:text-zinc-300">
                        <span className="mt-0.5 h-4 w-4 shrink-0 text-yellow-500">▸</span>
                        {toStr(g)}
                      </li>
                    ))}
                  </ul>
                </Card>
              </section>
            )}

            {demands.length > 0 && (
              <section>
                <h2 className="mb-3 text-xs font-semibold uppercase tracking-widest text-zinc-400">
                  Demandas da Audiência
                </h2>
                <Card>
                  <ul className="space-y-2">
                    {demands.map((d, i) => (
                      <li key={i} className="flex items-start gap-2 text-sm text-zinc-700 dark:text-zinc-300">
                        <span className="mt-0.5 h-4 w-4 shrink-0 text-blue-500">▸</span>
                        {toStr(d)}
                      </li>
                    ))}
                  </ul>
                </Card>
              </section>
            )}
          </div>

          {/* Content suggestions */}
          {contentSuggestions.length > 0 && (
            <section className="mb-10">
              <h2 className="mb-3 text-xs font-semibold uppercase tracking-widest text-zinc-400">
                Estrutura de Conteúdo
              </h2>
              <Card>
                <ul className="space-y-2">
                  {contentSuggestions.map((s, i) => (
                    <li key={i} className="flex items-start gap-2 text-sm text-zinc-700 dark:text-zinc-300">
                      <span className="mt-0.5 h-4 w-4 shrink-0 text-green-500">▸</span>
                      {toStr(s)}
                    </li>
                  ))}
                </ul>
              </Card>
            </section>
          )}
        </>
      )}

      {/* Actions */}
      <div className="flex items-center justify-between gap-3">
        <Button variant="secondary" onClick={() => router.push('/')}>
          🔄 Analisar outro canal
        </Button>
        <Button
          variant="secondary"
          disabled={deleting}
          onClick={async () => {
            if (!confirm('Remover esta análise permanentemente?')) return
            setDeleting(true)
            try {
              await deleteJob(jobId)
              router.push('/')
            } catch {
              setDeleting(false)
            }
          }}
          className="flex items-center gap-2 text-red-500 hover:text-red-600 border-red-200 hover:border-red-300 hover:bg-red-50 dark:border-red-900 dark:hover:bg-red-900/20"
        >
          {deleting ? (
            <svg className="h-4 w-4 animate-spin" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
            </svg>
          ) : (
            <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6M9 7h6m-7 0a1 1 0 011-1h4a1 1 0 011 1m-7 0h8" />
            </svg>
          )}
          Excluir análise
        </Button>
      </div>
    </div>
  )
}
