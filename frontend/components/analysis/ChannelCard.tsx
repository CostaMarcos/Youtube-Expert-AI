'use client'

import { useState } from 'react'
import Image from 'next/image'
import { useRouter } from 'next/navigation'
import { Card } from '@/components/ui/Card'
import { ChannelInfo } from '@/types/analysis'
import { formatDate, formatNumber } from '@/lib/utils'
import { deleteJob } from '@/services/api'

interface ChannelCardProps {
  channel: ChannelInfo
  onDelete: (id: string) => void
}

export function ChannelCard({ channel, onDelete }: ChannelCardProps) {
  const router = useRouter()
  const [deleting, setDeleting] = useState(false)

  function handleClick() {
    router.push(`/analysis/${encodeURIComponent(channel.id)}`)
  }

  async function handleDelete(e: React.MouseEvent) {
    e.stopPropagation()
    setDeleting(true)
    try {
      await deleteJob(channel.id)
      onDelete(channel.id)
    } catch {
      setDeleting(false)
    }
  }

  return (
    <Card hover onClick={handleClick} className="flex items-center gap-4">
      <div className="relative h-14 w-14 shrink-0 overflow-hidden rounded-full ring-2 ring-zinc-100 dark:ring-zinc-800">
        {channel.thumbnailUrl ? (
          <Image
            src={channel.thumbnailUrl}
            alt={channel.title}
            fill
            className="object-cover"
            unoptimized
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center bg-zinc-200 text-lg font-bold text-zinc-500 dark:bg-zinc-700 dark:text-zinc-300">
            {channel.title.charAt(0).toUpperCase()}
          </div>
        )}
      </div>
      <div className="min-w-0 flex-1">
        <p className="truncate font-semibold text-zinc-900 dark:text-zinc-100">{channel.title}</p>
        <p className="text-xs text-zinc-400">{channel.handle}</p>
        <p className="mt-0.5 text-xs text-zinc-400">
          {formatNumber(channel.subscriberCount)} inscritos · analisado em {formatDate(channel.analyzedAt)}
        </p>
      </div>
      <button
        onClick={handleDelete}
        disabled={deleting}
        aria-label="Remover análise"
        className="shrink-0 rounded-full p-1.5 text-zinc-300 hover:bg-red-50 hover:text-red-500 dark:text-zinc-600 dark:hover:bg-red-900/20 dark:hover:text-red-400 transition-colors disabled:opacity-40"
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
      </button>
    </Card>
  )
}
