'use client'

import { useAnalysisStore } from '@/store/analysisStore'
import { startAnalysis, getAnalyzedChannels } from '@/services/api'
import { ChannelInfo, CompletedChannel } from '@/types/analysis'

function toChannelInfo(ch: CompletedChannel): ChannelInfo {
  const info = ch.channel_info
  return {
    id: ch.channel_id ?? ch.job_id,
    title: info?.title ?? ch.channel_url,
    handle: info?.custom_url ?? ch.channel_url,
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
    status,
    finalInsights,
    error,
    analyzedChannels,
    startAnalysis: setRunning,
    setAnalysisResult,
    addAnalyzedChannel,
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

  async function runAnalysis() {
    setRunning()
    try {
      const result = await startAnalysis({ channel_url: channelId })
      setAnalysisResult(result)
    } catch (err) {
      useAnalysisStore.setState({ status: 'error', error: (err as Error).message })
    }
  }

  return { channelId, status, finalInsights, error, analyzedChannels, setChannelId, runAnalysis, fetchChannels }
}
