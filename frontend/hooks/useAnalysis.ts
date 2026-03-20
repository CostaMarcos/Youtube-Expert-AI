'use client'

import { useAnalysisStore } from '@/store/analysisStore'
import { getAnalyzedChannels } from '@/services/api'
import { ChannelInfo, CompletedChannel } from '@/types/analysis'

function toChannelInfo(ch: CompletedChannel): ChannelInfo {
  const info = ch.channel_info
  return {
    id: ch.job_id,   // always use job_id as route param — reliable for fetching details
    title: info?.title ?? ch.channel_url,
    handle: info?.custom_url ? `@${info.custom_url.replace(/^@/, '')}` : ch.channel_url,
    thumbnailUrl: info?.thumbnail_url ?? '',
    subscriberCount: String(info?.subscriber_count ?? 0),
    videoCount: String(info?.video_count ?? 0),
    viewCount: String(info?.view_count ?? 0),
    description: info?.description ?? '',
    analyzedAt: ch.completed_at ?? new Date().toISOString(),
  }
}

export function useAnalysis() {
  const {
    channelId,
    analyzedChannels,
    setAnalyzedChannels,
    setChannelId,
  } = useAnalysisStore()

  async function fetchChannels() {
    try {
      const { channels } = await getAnalyzedChannels()
      setAnalyzedChannels(channels.map(toChannelInfo))
    } catch {
      // silently ignore — the list simply stays empty
    }
  }

  return { channelId, analyzedChannels, setChannelId, fetchChannels }
}
