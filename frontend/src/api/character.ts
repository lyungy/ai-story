import api from './client'

export interface Character {
  id: number
  project_id: number
  name: string
  role_type: string
  age?: string
  identity?: string
  profile?: string
  current_status?: string
  created_at?: string
  updated_at?: string
}

// 角色API
export const characterApi = {
  // 获取角色列表
  list: (projectId: number, roleType?: string) => {
    const params = roleType ? { role_type: roleType } : {}
    return api.get<any, Character[]>(`/projects/${projectId}/characters`, { params })
  },
  
  // 获取角色详情
  get: (characterId: number) => api.get<any, Character>(`/characters/${characterId}`),
  
  // 创建角色
  create: (projectId: number, data: Partial<Character>) => 
    api.post<any, Character>(`/projects/${projectId}/characters`, data),
  
  // 更新角色
  update: (characterId: number, data: Partial<Character>) => 
    api.put<any, Character>(`/characters/${characterId}`, data),
  
  // 删除角色
  delete: (characterId: number) => api.delete(`/characters/${characterId}`),
}
