import { AnalysisForm } from '@/components/analysis/AnalysisForm'
import { AnalyzedChannelsList } from '@/components/analysis/AnalyzedChannelsList'

export default function Home() {
  return (
    <div className="mx-auto max-w-2xl px-4 py-12">
      {/* Hero */}
      <div className="mb-10 text-center">
        <h1 className="text-3xl font-bold tracking-tight text-zinc-900 dark:text-zinc-100">
          Analise seu canal do{' '}
          <span className="text-red-600">YouTube</span>
        </h1>
        <p className="mt-3 text-zinc-500 dark:text-zinc-400">
          Nossos agentes de IA analisam títulos, thumbnails, comentários e transcrições
          para gerar insumos para o seu próximo vídeo.
        </p>
      </div>

      {/* Form */}
      <AnalysisForm />

      {/* Previously analyzed channels */}
      <AnalyzedChannelsList />
    </div>
  )
}
