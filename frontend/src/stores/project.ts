import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/api/client'
import { characterApi, worldApi, foreshadowingApi } from '@/api'

export const useProjectStore = defineStore('project', () => {
  // ==================== 基础信息 ====================
  const projectName = ref('')
  const projectId = ref<number | null>(null)

  // ==================== 项目级缓存数据 ====================
  const characters = ref<any[]>([])
  const worldbuilding = ref<any[]>([])
  const foreshadowing = ref<any[]>([])

  const _charactersLoaded = ref(false)
  const _worldbuildingLoaded = ref(false)
  const _foreshadowingLoaded = ref(false)

  // ==================== 基础方法 ====================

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
    characters.value = []
    worldbuilding.value = []
    foreshadowing.value = []
    _charactersLoaded.value = false
    _worldbuildingLoaded.value = false
    _foreshadowingLoaded.value = false
  }

  // ==================== 带缓存的数据加载 ====================

  async function loadCharacters(id: number, force = false) {
    if (!force && _charactersLoaded.value && projectId.value === id) {
      return characters.value
    }
    try {
      characters.value = await characterApi.list(id)
      _charactersLoaded.value = true
    } catch (e) {
      console.error('加载角色失败:', e)
      characters.value = []
    }
    return characters.value
  }

  async function loadWorldbuilding(id: number, force = false) {
    if (!force && _worldbuildingLoaded.value && projectId.value === id) {
      return worldbuilding.value
    }
    try {
      worldbuilding.value = await worldApi.list(id)
      _worldbuildingLoaded.value = true
    } catch (e) {
      console.error('加载世界观失败:', e)
      worldbuilding.value = []
    }
    return worldbuilding.value
  }

  async function loadForeshadowing(id: number, force = false) {
    if (!force && _foreshadowingLoaded.value && projectId.value === id) {
      return foreshadowing.value
    }
    try {
      foreshadowing.value = await foreshadowingApi.list(id)
      _foreshadowingLoaded.value = true
    } catch (e) {
      console.error('加载伏笔失败:', e)
      foreshadowing.value = []
    }
    return foreshadowing.value
  }

  /** 并行加载角色+世界观+伏笔（ChapterEditor 等重型页面用） */
  async function loadProjectData(id: number, force = false) {
    await ensureProject(id)
    await Promise.all([
      loadCharacters(id, force),
      loadWorldbuilding(id, force),
      loadForeshadowing(id, force),
    ])
  }

  // ==================== 便捷计算属性 ====================

  const mainCharacters = computed(() =>
    characters.value.filter((c: any) => c.role_type === 'main')
  )

  const coreWorldItems = computed(() =>
    worldbuilding.value.filter((w: any) => w.is_core)
  )

  const activeForeshadowing = computed(() =>
    foreshadowing.value.filter((f: any) => f.status === 'active' || f.status === 'planted')
  )

  return {
    // 基础
    projectName,
    projectId,
    // 缓存数据
    characters,
    worldbuilding,
    foreshadowing,
    // 计算属性
    mainCharacters,
    coreWorldItems,
    activeForeshadowing,
    // 方法
    ensureProject,
    clear,
    loadCharacters,
    loadWorldbuilding,
    loadForeshadowing,
    loadProjectData,
  }
})
