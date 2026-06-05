import api from './client'

export interface PlotProgress {
  id: number
  chapter_id: number
  project_id: number
  core_event?: string
  plot_status?: string
  character_changes?: string
  foreshadowing_ops?: string
  mood?: string
  created_at?: string
}

export interface Foreshadowing {
  id: number
  project_id: number
  code: string
  description?: string
  foreshadowing_type?: string
  plot_line?: string
  setup_chapter_id?: number
  expected_recycle?: string
  actual_recycle_chapter_id?: number
  status: string
  related_characters?: string
  notes?: string
  created_at?: string
  updated_at?: string
}

export interface VolumeSummary {
  id: number
  project_id: number
  volume_number: number
  title?: string
  chapter_range?: string
  total_word_count: number
  summary?: string
  created_at?: string
  updated_at?: string
}

// 情节进展API
export const plotProgressApi = {
  list: (projectId: number) => 
    api.get<any, PlotProgress[]>(`/projects/${projectId}/plot-progress`),
  
  create: (projectId: number, data: Partial<PlotProgress>) => 
    api.post<any, PlotProgress>(`/projects/${projectId}/plot-progress`, data),
  
  update: (progressId: number, data: Partial<PlotProgress>) => 
    api.put<any, PlotProgress>(`/plot-progress/${progressId}`, data),
}

// 伏笔API
export const foreshadowingApi = {
  list: (projectId: number, params?: { status?: string; plot_line?: string }) => 
    api.get<any, Foreshadowing[]>(`/projects/${projectId}/foreshadowing`, { params }),
  
  create: (projectId: number, data: Partial<Foreshadowing>) => 
    api.post<any, Foreshadowing>(`/projects/${projectId}/foreshadowing`, data),
  
  update: (foreshadowingId: number, data: Partial<Foreshadowing>) => 
    api.put<any, Foreshadowing>(`/foreshadowing/${foreshadowingId}`, data),
  
  delete: (foreshadowingId: number) => 
    api.delete(`/foreshadowing/${foreshadowingId}`),
}

// 卷级摘要API
export const volumeSummaryApi = {
  list: (projectId: number) => 
    api.get<any, VolumeSummary[]>(`/projects/${projectId}/volume-summaries`),
  
  create: (projectId: number, data: Partial<VolumeSummary>) => 
    api.post<any, VolumeSummary>(`/projects/${projectId}/volume-summaries`, data),
  
  update: (summaryId: number, data: Partial<VolumeSummary>) => 
    api.put<any, VolumeSummary>(`/volume-summaries/${summaryId}`, data),
  
  delete: (summaryId: number) => 
    api.delete(`/volume-summaries/${summaryId}`),
}
