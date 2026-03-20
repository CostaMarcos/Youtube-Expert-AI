export interface AnalysisRequest {
  channel_url: string
}

export type AgentStatus = 'pending' | 'running' | 'done' | 'error'

export type JobStatus = 'queued' | 'running' | 'completed' | 'failed'

export interface ChannelInfo {
  id: string        // job_id — used as route param
  title: string
  handle: string
  thumbnailUrl: string
  subscriberCount: string
  videoCount: string
  viewCount: string
  description: string
  analyzedAt: string
}

// Shape of job.result (built by analysis_service.build_json_output)
export interface JobResult {
  channel_id: string
  analyzed_at: string
  schema_version: string
  title_patterns: {
    best_hooks?: string[]
    optimal_length?: { min: number; max: number }
    use_numbers?: boolean
    use_emojis?: boolean
    top_performers?: string[]
    avoid?: string[]
    insights?: string[]
  }
  thumbnail_patterns: {
    color_palette?: string[]
    key_elements?: string[]
    composition_style?: string
    text_style?: string
    insights?: string[]
  }
  audience_analysis: {
    main_demands?: string[]
    sentiment?: string
    content_gaps?: string[]
    audience_profile?: string
  }
  content_structure: {
    avg_duration?: string
    hook_style?: string
    narrative_structure?: string[]
    tone?: string
  }
  next_video_recommendations: {
    title_suggestions?: string[]
    thumbnail_briefing?: Record<string, unknown>
    script_outline?: Record<string, unknown>
    keywords_and_tags?: string[]
    niche_opportunities?: string[]
  }
}

export interface ChannelInfoPayload {
  channel_id: string
  title: string
  description: string
  custom_url: string
  published_at?: string
  country?: string
  thumbnail_url: string
  banner_url?: string
  subscriber_count: number
  view_count: number
  video_count: number
  keywords?: string
}

// Full job response from GET /api/analyze/{job_id}
export interface JobResponse {
  job_id: string
  status: JobStatus
  channel_url: string
  channel_id: string | null
  result: JobResult | null
  report_markdown: string | null
  error: string | null
  channel_info: ChannelInfoPayload | null
  created_at: string
  started_at: string | null
  completed_at: string | null
}

// Kept for backward-compat with analysisStore (simplified view)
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

export interface CompletedChannel {
  job_id: string
  channel_url: string
  channel_id: string | null
  completed_at: string | null
  channel_info: ChannelInfoPayload | null
}

export interface CompletedChannelsResponse {
  total: number
  channels: CompletedChannel[]
}
