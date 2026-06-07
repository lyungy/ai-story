import api from './client'

// 类型定义
export * from './types'

// 项目API
export const projectApi = {
  list: () => api.get('/projects'),
  get: (id: number) => api.get(`/projects/${id}`),
  create: (data: any) => api.post('/projects', data),
  update: (id: number, data: any) => api.put(`/projects/${id}`, data),
  delete: (id: number) => api.delete(`/projects/${id}`),
}

// 章节API
export const chapterApi = {
  list: (projectId: number, volume?: number) => {
    const params = volume ? { volume } : {}
    return api.get(`/projects/${projectId}/chapters`, { params })
  },
  get: (chapterId: number) => api.get(`/chapters/${chapterId}`),
  create: (projectId: number, data: any) => api.post(`/projects/${projectId}/chapters`, data),
  update: (chapterId: number, data: any) => api.put(`/chapters/${chapterId}`, data),
  delete: (chapterId: number) => api.delete(`/chapters/${chapterId}`),
  batchDelete: (ids: number[]) => api.post('/chapters/batch-delete', { ids }),
}

// 角色API
export const characterApi = {
  list: (projectId: number, roleType?: string) => {
    const params = roleType ? { role_type: roleType } : {}
    return api.get(`/projects/${projectId}/characters`, { params })
  },
  get: (characterId: number) => api.get(`/characters/${characterId}`),
  create: (projectId: number, data: any) => api.post(`/projects/${projectId}/characters`, data),
  update: (characterId: number, data: any) => api.put(`/characters/${characterId}`, data),
  delete: (characterId: number) => api.delete(`/characters/${characterId}`),
}

// 世界观API
export const worldApi = {
  list: (projectId: number, category?: string) => {
    const params = category ? { category } : {}
    return api.get(`/projects/${projectId}/worldbuilding`, { params })
  },
  get: (worldId: number) => api.get(`/worldbuilding/${worldId}`),
  create: (projectId: number, data: any) => api.post(`/projects/${projectId}/worldbuilding`, data),
  update: (worldId: number, data: any) => api.put(`/worldbuilding/${worldId}`, data),
  delete: (worldId: number) => api.delete(`/worldbuilding/${worldId}`),
}

// 情节进展API
export const plotProgressApi = {
  list: (projectId: number) => api.get(`/projects/${projectId}/plot-progress`),
  create: (projectId: number, data: any) => api.post(`/projects/${projectId}/plot-progress`, data),
  update: (progressId: number, data: any) => api.put(`/plot-progress/${progressId}`, data),
}

// 伏笔API
export const foreshadowingApi = {
  list: (projectId: number, params?: any) => api.get(`/projects/${projectId}/foreshadowing`, { params }),
  create: (projectId: number, data: any) => api.post(`/projects/${projectId}/foreshadowing`, data),
  update: (foreshadowingId: number, data: any) => api.put(`/foreshadowing/${foreshadowingId}`, data),
  delete: (foreshadowingId: number) => api.delete(`/foreshadowing/${foreshadowingId}`),
}

// 卷级摘要API
export const volumeSummaryApi = {
  list: (projectId: number) => api.get(`/projects/${projectId}/volume-summaries`),
  create: (projectId: number, data: any) => api.post(`/projects/${projectId}/volume-summaries`, data),
  update: (summaryId: number, data: any) => api.put(`/volume-summaries/${summaryId}`, data),
  delete: (summaryId: number) => api.delete(`/volume-summaries/${summaryId}`),
}

// 一致性检查API
export const consistencyApi = {
  check: (projectId: number, data: any) => api.post(`/projects/${projectId}/consistency-check`, data),
}

// 上下文构建API
export const contextApi = {
  build: (projectId: number, data: any) => api.post(`/projects/${projectId}/build-context`, data),
}

// 导出API
export const exportApi = {
  export: (projectId: number, data: any) => {
    return api.post(`/projects/${projectId}/export`, data, {
      responseType: 'blob'
    })
  },
}

// AI API
export const aiApi = {
  getProviders: () => api.get('/ai/providers'),
  generate: (data: any) => api.post('/ai/generate', data),
  chat: (data: any) => api.post('/ai/chat', data),
}
