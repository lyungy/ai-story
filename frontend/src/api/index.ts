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
  delete: (progressId: number) => api.delete(`/plot-progress/${progressId}`),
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
  checkStream: (
    projectId: number,
    data: any,
    callbacks: { onProgress?: (msg: string) => void; onContent?: (text: string) => void; onThinking?: (text: string) => void; onError?: (msg: string) => void; onDone?: () => void }
  ): AbortController => {
    const controller = new AbortController()
    ;(async () => {
      try {
        const baseURL = api.defaults.baseURL || ''
        const resp = await fetch(`${baseURL}/projects/${projectId}/consistency-check`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(data),
          signal: controller.signal,
        })
        if (!resp.ok) {
          const text = await resp.text()
          callbacks.onError?.(`请求失败: ${resp.status} ${text}`)
          return
        }
        const reader = resp.body!.getReader()
        const decoder = new TextDecoder()
        let buffer = ''
        while (true) {
          const { done, value } = await reader.read()
          if (done) break
          buffer += decoder.decode(value, { stream: true })
          const lines = buffer.split('\n')
          buffer = lines.pop() || ''
          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const payload = JSON.parse(line.slice(6))
                if (payload.type === 'progress') callbacks.onProgress?.(payload.content)
                else if (payload.type === 'content') callbacks.onContent?.(payload.content)
                else if (payload.type === 'thinking') callbacks.onThinking?.(payload.content)
                else if (payload.type === 'error') callbacks.onError?.(payload.content)
                else if (payload.type === 'done') { callbacks.onDone?.(); return }
              } catch {}
            }
          }
        }
        callbacks.onDone?.()
      } catch (err: any) {
        if (err.name !== 'AbortError') callbacks.onError?.(err.message || '连接异常')
      }
    })()
    return controller
  },
}

// 上下文构建API
export const contextApi = {
  build: (projectId: number, data: any) => api.post(`/projects/${projectId}/build-context`, data),
}

// 导出API（blob响应，拦截器返回完整response含headers）
export const exportApi = {
  export: (projectId: number, data: any) => {
    return api.post(`/projects/${projectId}/export`, data, {
      responseType: 'blob'
    })
  },
}

// SSE 流式调用（不经过 axios 拦截器）
export interface StreamEvent {
  type: 'thinking' | 'content' | 'done' | 'error'
  content: string
  usage?: Record<string, number>
}

export interface StreamCallbacks {
  onThinking?: (text: string) => void
  onContent?: (text: string) => void
  onDone?: (usage?: Record<string, number>) => void
  onError?: (message: string) => void
}

/**
 * 建立 SSE 流式连接，返回 AbortController 用于停止
 */
export function aiStream(
  data: { provider?: string; model?: string; messages: Array<{ role: string; content: string }>; max_tokens?: number; temperature?: number },
  callbacks: StreamCallbacks
): AbortController {
  const controller = new AbortController()

  ;(async () => {
    try {
      const baseURL = api.defaults.baseURL || ''
      const resp = await fetch(`${baseURL}/ai/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
        signal: controller.signal,
      })

      if (!resp.ok) {
        const text = await resp.text()
        callbacks.onError?.(`请求失败: ${resp.status} ${text}`)
        return
      }

      const reader = resp.body!.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''

        let eventType = ''
        for (const line of lines) {
          if (line.startsWith('event: ')) {
            eventType = line.slice(7).trim()
          } else if (line.startsWith('data: ')) {
            try {
              const payload: StreamEvent = JSON.parse(line.slice(6))
              switch (eventType || payload.type) {
                case 'thinking':
                  callbacks.onThinking?.(payload.content)
                  break
                case 'content':
                  callbacks.onContent?.(payload.content)
                  break
                case 'done':
                  callbacks.onDone?.(payload.usage)
                  return
                case 'error':
                  callbacks.onError?.(payload.content)
                  return
              }
            } catch {}
            eventType = ''
          }
        }
      }
      // 流正常结束但没收到 done 事件
      callbacks.onDone?.()
    } catch (err: any) {
      if (err.name !== 'AbortError') {
        callbacks.onError?.(err.message || '流式连接异常')
      }
    }
  })()

  return controller
}

// AI API
export const aiApi = {
  getProviders: () => api.get('/ai/providers'),
  generate: (data: any) => api.post('/ai/generate', data),
  chat: (data: any) => api.post('/ai/chat', data),
  suggest: (data: { project_id: number; suggest_type: string; provider?: string; model?: string; hint?: string }) =>
    api.post('/ai/suggest', data),
  stopStream: (taskId: string) => api.post(`/ai/stop/${taskId}`),
}

/**
 * 项目创建向导 AI 建议（SSE 流式，无需 project_id）
 */
export function initSuggestStream(
  data: {
    suggest_type: 'worldbuilding' | 'character' | 'outline'
    project_name: string
    description?: string
    genre?: string
    hint?: string
    existing_world?: Array<{ category: string; title: string; content: string; is_core: boolean }>
    existing_characters?: Array<{ name: string; identity: string; profile: string }>
    role_type?: string
    target_word_count?: number
  },
  callbacks: StreamCallbacks
): AbortController {
  const controller = new AbortController()

  ;(async () => {
    try {
      const baseURL = api.defaults.baseURL || ''
      const resp = await fetch(`${baseURL}/ai/init-suggest`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
        signal: controller.signal,
      })

      if (!resp.ok) {
        const text = await resp.text()
        callbacks.onError?.(`请求失败: ${resp.status} ${text}`)
        return
      }

      const reader = resp.body!.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''

        let eventType = ''
        for (const line of lines) {
          if (line.startsWith('event: ')) {
            eventType = line.slice(7).trim()
          } else if (line.startsWith('data: ')) {
            try {
              const payload: StreamEvent = JSON.parse(line.slice(6))
              switch (eventType || payload.type) {
                case 'thinking':
                  callbacks.onThinking?.(payload.content)
                  break
                case 'content':
                  callbacks.onContent?.(payload.content)
                  break
                case 'done':
                  callbacks.onDone?.(payload.usage)
                  return
                case 'error':
                  callbacks.onError?.(payload.content)
                  return
              }
            } catch {}
            eventType = ''
          }
        }
      }
      callbacks.onDone?.()
    } catch (err: any) {
      if (err.name !== 'AbortError') {
        callbacks.onError?.(err.message || '流式连接异常')
      }
    }
  })()

  return controller
}
