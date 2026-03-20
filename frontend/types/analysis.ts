export interface AnalysisRequest {
  channel_url: string
}

export type AgentStatus = 'pending' | 'running' | 'done' | 'error'

export interface ChannelInfo {
  id: string
  title: string
  handle: string
  thumbnailUrl: string
  subscriberCount: string
  videoCount: string
  viewCount: string
  description: string
  analyzedAt: string
}

export interface FinalInsights {
  recommended_titles: string[]
  thumbnail_guidelines: string[]
  content_suggestions: string[]
  audience_demands: string[]
  raw_synthesis: string
}

export interface AnalysisState {
  channel_id: string
  title_analysis: Record<string, unknown>
  thumbnail_analysis: Record<string, unknown>
  comments_analysis: Record<string, unknown>
  transcript_analysis: Record<string, unknown>
  final_insights: FinalInsights
  error?: string
}

export interface AnalysisResponse extends AnalysisState {
  job_id?: string
  status: 'running' | 'done' | 'error'
}

export interface CompletedChannel {
  job_id: string
  channel_url: string
  channel_id: string | null
  completed_at: string | null
  channel_info: {
    title: string
    description: string
    custom_url: string
    thumbnail_url: string
    subscriber_count: number
    view_count: number
    video_count: number
  } | null
}

export interface CompletedChannelsResponse {
  total: number
  channels: CompletedChannel[]
}
