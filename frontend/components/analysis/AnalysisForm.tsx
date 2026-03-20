'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { Input } from '@/components/ui/Input'
import { Button } from '@/components/ui/Button'
import { Spinner } from '@/components/ui/Spinner'
import { useAnalysis } from '@/hooks/useAnalysis'
import { startAnalysis } from '@/services/api'

export function AnalysisForm() {
  const router = useRouter()
  const { channelId, setChannelId } = useAnalysis()
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    const value = channelId.trim()
    if (!value) {
      setError('Informe o link ou @handle do canal')
      return
    }
    setError('')
    setLoading(true)
    try {
      const job = await startAnalysis({ channel_url: value })
      router.push(`/analysis/${encodeURIComponent(job.job_id)}`)
    } catch (err) {
      setError((err as Error).message)
      setLoading(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-3 sm:flex-row sm:items-start">
      <div className="flex-1">
        <Input
          id="channel-input"
          value={channelId}
          onChange={(e) => {
            setChannelId(e.target.value)
            setError('')
          }}
          placeholder="youtube.com/@canal ou UCxxxxxxxxx"
          error={error}
          autoComplete="off"
          disabled={loading}
        />
      </div>
      <Button type="submit" size="lg" className="shrink-0 sm:mt-0" disabled={loading}>
        {loading ? <Spinner /> : 'Analisar'}
      </Button>
    </form>
  )
}
