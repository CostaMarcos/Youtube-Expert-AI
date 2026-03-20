'use client'

import Image from 'next/image'
import { useRouter } from 'next/navigation'
import { Card } from '@/components/ui/Card'
import { ChannelInfo } from '@/types/analysis'
import { formatDate, formatNumber } from '@/lib/utils'

interface ChannelCardProps {
  channel: ChannelInfo
}

export function ChannelCard({ channel }: ChannelCardProps) {
  const router = useRouter()

  function handleClick() {
    router.push(`/analysis/${encodeURIComponent(channel.id)}`)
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
      <svg
        className="h-5 w-5 shrink-0 text-zinc-300 dark:text-zinc-700"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
        strokeWidth={2}
      >
        <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
      </svg>
    </Card>
  )
}
