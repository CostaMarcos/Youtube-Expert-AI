import { create } from 'zustand'
import { AgentStatus, AnalysisState, ChannelInfo, FinalInsights } from '@/types/analysis'

interface AnalysisStore {
  channelId: string
  status: 'idle' | 'running' | 'done' | 'error'
  agentStatuses: Record<string, AgentStatus>
  titleAnalysis: Record<string, unknown> | null
  thumbnailAnalysis: Record<string, unknown> | null
  commentsAnalysis: Record<string, unknown> | null
  transcriptAnalysis: Record<string, unknown> | null
  finalInsights: FinalInsights | null
  analyzedChannels: ChannelInfo[]
  error: string | null

  setChannelId: (id: string) => void
  startAnalysis: () => void
  updateAgentStatus: (agent: string, status: AgentStatus) => void
  setAnalysisResult: (result: AnalysisState) => void
  addAnalyzedChannel: (channel: ChannelInfo) => void
  setAnalyzedChannels: (channels: ChannelInfo[]) => void
  reset: () => void
}

export const useAnalysisStore = create<AnalysisStore>((set) => ({
  channelId: '',
  status: 'idle',
  agentStatuses: {},
  titleAnalysis: null,
  thumbnailAnalysis: null,
  commentsAnalysis: null,
  transcriptAnalysis: null,
  finalInsights: null,
  analyzedChannels: [],
  error: null,

  setChannelId: (id) => set({ channelId: id }),
  startAnalysis: () => set({ status: 'running', error: null }),
  updateAgentStatus: (agent, status) =>
    set((state) => ({
      agentStatuses: { ...state.agentStatuses, [agent]: status },
    })),
  setAnalysisResult: (result) =>
    set({
      status: 'done',
      titleAnalysis: result.title_analysis,
      thumbnailAnalysis: result.thumbnail_analysis,
      commentsAnalysis: result.comments_analysis,
      transcriptAnalysis: result.transcript_analysis,
      finalInsights: result.final_insights,
    }),
  addAnalyzedChannel: (channel) =>
    set((state) => ({
      analyzedChannels: state.analyzedChannels.some((c) => c.id === channel.id)
        ? state.analyzedChannels
        : [channel, ...state.analyzedChannels],
    })),
  setAnalyzedChannels: (channels) => set({ analyzedChannels: channels }),
  reset: () =>
    set({
      status: 'idle',
      agentStatuses: {},
      titleAnalysis: null,
      thumbnailAnalysis: null,
      commentsAnalysis: null,
      transcriptAnalysis: null,
      finalInsights: null,
      error: null,
    }),
}))
