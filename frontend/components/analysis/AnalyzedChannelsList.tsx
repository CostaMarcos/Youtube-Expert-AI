'use client'

import { useEffect, useState } from 'react'
import { useAnalysis } from '@/hooks/useAnalysis'
import { ChannelCard } from '@/components/analysis/ChannelCard'
import { Spinner } from '@/components/ui/Spinner'
import { ChannelInfo } from '@/types/analysis'

export function AnalyzedChannelsList() {
  const { analyzedChannels, fetchChannels } = useAnalysis()
  const [loading, setLoading] = useState(true)
  const [channels, setChannels] = useState<ChannelInfo[]>([])

  useEffect(() => {
    fetchChannels().finally(() => setLoading(false))
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    setChannels(analyzedChannels)
  }, [analyzedChannels])

  function handleDelete(id: string) {
    setChannels((prev) => prev.filter((c) => c.id !== id))
  }

  if (loading) {
    return (
      <section className="mt-10 flex justify-center">
        <Spinner />
      </section>
    )
  }

  if (channels.length === 0) return null

  return (
    <section className="mt-10">
      <h2 className="mb-4 text-sm font-semibold uppercase tracking-widest text-zinc-400">
        Canais Analisados
      </h2>
      <div className="flex flex-col gap-3">
        {channels.map((channel) => (
          <ChannelCard key={channel.id} channel={channel} onDelete={handleDelete} />
        ))}
      </div>
    </section>
  )
}
