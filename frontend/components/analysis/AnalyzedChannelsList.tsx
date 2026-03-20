'use client'

import { useEffect, useState } from 'react'
import { useAnalysis } from '@/hooks/useAnalysis'
import { ChannelCard } from '@/components/analysis/ChannelCard'
import { Spinner } from '@/components/ui/Spinner'

export function AnalyzedChannelsList() {
  const { analyzedChannels, fetchChannels } = useAnalysis()
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchChannels().finally(() => setLoading(false))
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  if (loading) {
    return (
      <section className="mt-10 flex justify-center">
        <Spinner />
      </section>
    )
  }

  if (analyzedChannels.length === 0) return null

  return (
    <section className="mt-10">
      <h2 className="mb-4 text-sm font-semibold uppercase tracking-widest text-zinc-400">
        Canais Analisados
      </h2>
      <div className="flex flex-col gap-3">
        {analyzedChannels.map((channel) => (
          <ChannelCard key={channel.id} channel={channel} />
        ))}
      </div>
    </section>
  )
}
