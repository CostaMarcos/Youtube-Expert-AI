'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { Input } from '@/components/ui/Input'
import { Button } from '@/components/ui/Button'
import { useAnalysis } from '@/hooks/useAnalysis'

export function AnalysisForm() {
  const router = useRouter()
  const { channelId, setChannelId } = useAnalysis()
  const [error, setError] = useState('')

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    const value = channelId.trim()
    if (!value) {
      setError('Informe o link ou @handle do canal')
      return
    }
    setError('')
    // Extract channel id from URL or use handle as-is
    const encoded = encodeURIComponent(value)
    router.push(`/analysis/${encoded}`)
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
        />
      </div>
      <Button type="submit" size="lg" className="shrink-0 sm:mt-0">
        Analisar
      </Button>
    </form>
  )
}
