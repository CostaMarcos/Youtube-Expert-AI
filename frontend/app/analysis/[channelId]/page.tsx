import Link from 'next/link'
import Image from 'next/image'
import { Badge } from '@/components/ui/Badge'
import { Card } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { formatNumber } from '@/lib/utils'

// ─── Mock data ────────────────────────────────────────────────────────────────
const MOCK_CHANNEL = {
  id: 'UCVhQ2NnY5Rskt6UjCUkJ_DA',
  title: 'Tech Burner',
  handle: '@TechBurner',
  thumbnailUrl:
    'https://yt3.googleusercontent.com/ytc/APkrFKb--NH6RwAGHYsD3KfxX-SZ9DNBmHkjq7a0pw=s800-c-k-c0x00ffffff-no-rj',
  subscriberCount: '8200000',
  videoCount: '1200',
  viewCount: '1500000000',
  description:
    'Tech reviews, unboxings and comparisons. Everything tech — phones, laptops, gadgets and more.',
}

const MOCK_INSIGHTS = {
  recommended_titles: [
    'O celular que NINGUÉM esperava em 2024 — testei por 30 dias',
    'Samsung vs iPhone: qual vale mais o dinheiro HOJE?',
    'Top 5 gadgets que vão mudar sua rotina (testados de verdade)',
  ],
  thumbnail_guidelines: [
    'Usar fundo escuro com contraste alto no produto',
    'Rosto expressivo de surpresa/choque no canto esquerdo',
    'Texto grande e legível mesmo em miniaturas pequenas',
    'Paleta vermelha/amarela para CTR mais alto',
  ],
  content_suggestions: [
    'Comparativos com preço atualizado têm 2× mais views',
    'Vídeos de "vale a pena" têm alta retenção nos primeiros 90s',
    'Incluir capítulos no vídeo aumenta o watch time médio',
  ],
  audience_demands: [
    'Pedidos de review de fones de ouvido TWS baratos',
    'Dúvidas sobre duração de bateria em uso real',
    'Comparações regionais (preço BR vs importado)',
  ],
}

const MOCK_AGENTS = [
  { name: 'Títulos', key: 'title_analyst', status: 'done' as const },
  { name: 'Thumbnails', key: 'thumbnail_analyst', status: 'done' as const },
  { name: 'Comentários', key: 'comments_analyst', status: 'done' as const },
  { name: 'Transcrições', key: 'transcript_analyst', status: 'done' as const },
]

// ─────────────────────────────────────────────────────────────────────────────

interface Props {
  params: { channelId: string }
}

export default function ChannelAnalysisPage({ params }: Props) {
  const channelId = decodeURIComponent(params.channelId)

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
          <Image
            src={MOCK_CHANNEL.thumbnailUrl}
            alt={MOCK_CHANNEL.title}
            fill
            className="object-cover"
            unoptimized
          />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-zinc-900 dark:text-zinc-100">{MOCK_CHANNEL.title}</h1>
          <p className="text-sm text-zinc-400">{MOCK_CHANNEL.handle}</p>
          <div className="mt-2 flex flex-wrap gap-2">
            <Badge label={`${formatNumber(MOCK_CHANNEL.subscriberCount)} inscritos`} variant="info" />
            <Badge label={`${formatNumber(MOCK_CHANNEL.videoCount)} vídeos`} />
            <Badge label={`${formatNumber(MOCK_CHANNEL.viewCount)} views`} />
          </div>
        </div>
      </div>

      <p className="mb-8 text-sm text-zinc-500 dark:text-zinc-400 leading-relaxed">
        {MOCK_CHANNEL.description}
      </p>

      {/* Agent status */}
      <section className="mb-8">
        <h2 className="mb-3 text-xs font-semibold uppercase tracking-widest text-zinc-400">
          Agentes
        </h2>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {MOCK_AGENTS.map((agent) => (
            <Card key={agent.key} className="flex flex-col items-center gap-2 py-4 text-center">
              <span className="flex h-8 w-8 items-center justify-center rounded-full bg-green-100 dark:bg-green-900/30">
                <svg className="h-4 w-4 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                </svg>
              </span>
              <span className="text-xs font-medium text-zinc-700 dark:text-zinc-300">{agent.name}</span>
              <Badge label="concluído" variant="success" />
            </Card>
          ))}
        </div>
      </section>

      {/* Recommended titles */}
      <section className="mb-6">
        <h2 className="mb-3 text-xs font-semibold uppercase tracking-widest text-zinc-400">
          Títulos Recomendados
        </h2>
        <Card className="divide-y divide-zinc-100 dark:divide-zinc-800 p-0 overflow-hidden">
          {MOCK_INSIGHTS.recommended_titles.map((title, i) => (
            <div key={i} className="flex items-center gap-3 px-4 py-3">
              <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-red-50 dark:bg-red-900/20 text-xs font-bold text-red-600">
                {i + 1}
              </span>
              <p className="text-sm text-zinc-800 dark:text-zinc-200">{title}</p>
            </div>
          ))}
        </Card>
      </section>

      {/* Two-column insights */}
      <div className="mb-6 grid gap-6 sm:grid-cols-2">
        {/* Thumbnail guidelines */}
        <section>
          <h2 className="mb-3 text-xs font-semibold uppercase tracking-widest text-zinc-400">
            Diretrizes de Thumbnail
          </h2>
          <Card>
            <ul className="space-y-2">
              {MOCK_INSIGHTS.thumbnail_guidelines.map((g, i) => (
                <li key={i} className="flex items-start gap-2 text-sm text-zinc-700 dark:text-zinc-300">
                  <span className="mt-0.5 h-4 w-4 shrink-0 text-yellow-500">▸</span>
                  {g}
                </li>
              ))}
            </ul>
          </Card>
        </section>

        {/* Audience demands */}
        <section>
          <h2 className="mb-3 text-xs font-semibold uppercase tracking-widest text-zinc-400">
            Demandas da Audiência
          </h2>
          <Card>
            <ul className="space-y-2">
              {MOCK_INSIGHTS.audience_demands.map((d, i) => (
                <li key={i} className="flex items-start gap-2 text-sm text-zinc-700 dark:text-zinc-300">
                  <span className="mt-0.5 h-4 w-4 shrink-0 text-blue-500">▸</span>
                  {d}
                </li>
              ))}
            </ul>
          </Card>
        </section>
      </div>

      {/* Content suggestions */}
      <section className="mb-10">
        <h2 className="mb-3 text-xs font-semibold uppercase tracking-widest text-zinc-400">
          Sugestões de Conteúdo
        </h2>
        <Card>
          <ul className="space-y-2">
            {MOCK_INSIGHTS.content_suggestions.map((s, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-zinc-700 dark:text-zinc-300">
                <span className="mt-0.5 h-4 w-4 shrink-0 text-green-500">▸</span>
                {s}
              </li>
            ))}
          </ul>
        </Card>
      </section>

      {/* Re-analyze CTA */}
      <div className="flex justify-center">
        <Button variant="secondary">
          🔄 Reanalisar Canal
        </Button>
      </div>
    </div>
  )
}
