import api from './client'

export interface WorldBuilding {
  id: number
  project_id: number
  category: string
  title: string
  content?: string
  is_core: boolean
  created_at?: string
  updated_at?: string
}

// 世界观API
export const worldApi = {
  // 获取世界观列表
  list: (projectId: number, category?: string) => {
    const params = category ? { category } : {}
    return api.get<any, WorldBuilding[]>(`/projects/${projectId}/worldbuilding`, { params })
  },
  
  // 获取世界观详情
  get: (worldId: number) => api.get<any, WorldBuilding>(`/worldbuilding/${worldId}`),
  
  // 创建世界观
  create: (projectId: number, data: Partial<WorldBuilding>) => 
    api.post<any, WorldBuilding>(`/projects/${projectId}/worldbuilding`, data),
  
  // 更新世界观
  update: (worldId: number, data: Partial<WorldBuilding>) => 
    api.put<any, WorldBuilding>(`/worldbuilding/${worldId}`, data),
  
  // 删除世界观
  delete: (worldId: number) => api.delete(`/worldbuilding/${worldId}`),
}
