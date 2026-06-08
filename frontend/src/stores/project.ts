import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '@/api/client'

export const useProjectStore = defineStore('project', () => {
  const projectName = ref('')
  const projectId = ref<number | null>(null)

  async function ensureProject(id: number) {
    if (projectId.value === id && projectName.value) return
    projectId.value = id
    try {
      const project = await api.get(`/projects/${id}`)
      projectName.value = project.name
    } catch {
      projectName.value = `项目#${id}`
    }
  }

  function clear() {
    projectName.value = ''
    projectId.value = null
  }

  return { projectName, projectId, ensureProject, clear }
})
