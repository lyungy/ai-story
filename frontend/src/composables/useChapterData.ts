import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api/client'

/**
 * 章节数据加载 composable
 * 负责：项目/章节/角色/伏笔/世界观/情节进展/模板 的加载和缓存
 */
export function useChapterData(projectId: string, chapterId: string, isCreateMode: ReturnType<typeof computed<boolean>>) {
  const project = ref<any>(null)
  const chapter = ref<any>(null)
  const prevChapter = ref<any>(null)
  const characters = ref<any[]>([])
  const foreshadowing = ref<any[]>([])
  const worldbuilding = ref<any[]>([])
  const plotProgress = ref<any[]>([])
  const templates = ref<any[]>([])
  const loading = ref(true)

  const foreshadowFilter = ref<'relevant' | 'all'>('relevant')

  const filteredForeshadowing = computed(() => {
    if (foreshadowFilter.value === 'all') return foreshadowing.value
    const chNum = chapter.value?.chapter_number
    if (!chNum) return foreshadowing.value
    return (foreshadowing.value as any[]).filter((f: any) => {
      if (f.setup_chapter_id === chapter.value?.id) return true
      if (f.expected_recycle) {
        const rec = f.expected_recycle
        const nums = rec.match(/\d+/g)?.map(Number) || []
        if (nums.includes(chNum)) return true
        const rangeMatch = rec.match(/(\d+)\s*[-~]\s*(\d+)/)
        if (rangeMatch && chNum >= parseInt(rangeMatch[1]) && chNum <= parseInt(rangeMatch[2])) return true
      }
      return false
    })
  })

  const loadData = async () => {
    loading.value = true
    try {
      if (isCreateMode.value) {
        const [projectData, charactersData, foreshadowingData, ppData] = await Promise.all([
          api.get(`/projects/${projectId}`),
          api.get(`/projects/${projectId}/characters`),
          api.get(`/projects/${projectId}/foreshadowing`),
          api.get(`/projects/${projectId}/plot-progress`).catch(() => []),
        ])
        project.value = projectData
        characters.value = charactersData
        foreshadowing.value = foreshadowingData
        plotProgress.value = (ppData || []).slice(-5).reverse()
        templates.value = []
        const chapters = await api.get(`/projects/${projectId}/chapters`)
        const nextNum = chapters.length > 0 ? Math.max(...chapters.map((c: any) => c.chapter_number)) + 1 : 1
        chapter.value = {
          chapter_number: nextNum,
          volume_number: 1,
          title: '',
          content: '',
          status: 'draft',
        }
      } else {
        const [projectData, chapterData, charactersData, foreshadowingData, templatesData, ppData] = await Promise.all([
          api.get(`/projects/${projectId}`),
          api.get(`/chapters/${chapterId}`),
          api.get(`/projects/${projectId}/characters`),
          api.get(`/projects/${projectId}/foreshadowing`),
          api.get('/templates', { params: { category: 'prompt' } }),
          api.get(`/projects/${projectId}/plot-progress`).catch(() => []),
        ])
        project.value = projectData
        chapter.value = chapterData
        characters.value = charactersData
        foreshadowing.value = foreshadowingData
        plotProgress.value = (ppData || []).slice(-5).reverse()
        templates.value = templatesData

        if (chapterData.chapter_number > 1) {
          try {
            const allChapters = await api.get(`/projects/${projectId}/chapters`)
            const prev = allChapters.find((c: any) => c.chapter_number === chapterData.chapter_number - 1)
            if (prev) {
              const prevDetail = await api.get(`/chapters/${prev.id}`)
              prevChapter.value = {
                chapter_number: prevDetail.chapter_number,
                title: prevDetail.title,
                ending: (prevDetail.content || '').slice(-800),
              }
            }
          } catch { /* 非关键路径 */ }
        }
      }
    } catch (error: any) {
      ElMessage.error(error?.message || '加载数据失败')
      console.error(error)
    } finally {
      loading.value = false
    }
  }

  return {
    project,
    chapter,
    prevChapter,
    characters,
    foreshadowing,
    worldbuilding,
    plotProgress,
    templates,
    loading,
    foreshadowFilter,
    filteredForeshadowing,
    loadData,
  }
}
