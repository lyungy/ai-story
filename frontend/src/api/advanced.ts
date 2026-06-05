import api from './client'

// 一致性检查请求
export interface ConsistencyCheckRequest {
  provider: string
  model: string
  check_types?: string[]
}

// 一致性检查响应
export interface ConsistencyCheckResponse {
  success: boolean
  report: string
  issues: any[]
}

// 上下文构建请求
export interface ContextBuildRequest {
  provider: string
  model: string
  chapter_id?: number
  context_types?: string[]
}

// 上下文构建响应
export interface ContextBuildResponse {
  success: boolean
  context: string
  token_estimate: number
}

// 导出请求
export interface ExportRequest {
  format: 'markdown' | 'json' | 'txt'
  include_chapters?: boolean
  include_characters?: boolean
  include_worldbuilding?: boolean
  include_foreshadowing?: boolean
  chapter_ids?: number[]
}

// 一致性检查API
export const consistencyApi = {
  check: (projectId: number, data: ConsistencyCheckRequest) =>
    api.post<any, ConsistencyCheckResponse>(`/projects/${projectId}/consistency-check`, data),
}

// 上下文构建API
export const contextApi = {
  build: (projectId: number, data: ContextBuildRequest) =>
    api.post<any, ContextBuildResponse>(`/projects/${projectId}/build-context`, data),
}

// 导出API
export const exportApi = {
  export: (projectId: number, data: ExportRequest) => {
    return api.post(`/projects/${projectId}/export`, data, {
      responseType: 'blob'
    })
  },
}
