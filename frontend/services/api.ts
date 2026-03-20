import axios from 'axios'
import { AnalysisRequest, AnalysisResponse, CompletedChannelsResponse } from '@/types/analysis'

export const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000',
  headers: { 'Content-Type': 'application/json' },
  timeout: 120_000,
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message = error.response?.data?.detail ?? error.message
    return Promise.reject(new Error(message))
  },
)

export async function startAnalysis(req: AnalysisRequest): Promise<AnalysisResponse> {
  const { data } = await api.post<AnalysisResponse>('/api/analyze', req)
  return data
}

export async function getAnalysisStatus(jobId: string): Promise<AnalysisResponse> {
  const { data } = await api.get<AnalysisResponse>(`/api/analyze/${jobId}`)
  return data
}

export async function getAnalyzedChannels(): Promise<CompletedChannelsResponse> {
  const { data } = await api.get<CompletedChannelsResponse>('/api/channels')
  return data
}
