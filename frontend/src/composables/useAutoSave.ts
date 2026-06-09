import { ref, watch, onBeforeUnmount } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { onBeforeRouteLeave } from 'vue-router'
import api from '@/api/client'

/**
 * 自动保存 composable
 * 负责：脏检测、自动保存（30s debounce）、手动保存、离开提醒
 */
export function useAutoSave(
  projectId: string,
  chapterId: string,
  isCreateMode: ReturnType<typeof import('vue').Ref<boolean>>,
  chapter: ReturnType<typeof import('vue').Ref<any>>,
  onSaved?: () => void,
) {
  const saving = ref(false)
  const saveStatus = ref<'saved' | 'saving' | 'unsaved' | 'idle'>('idle')
  let lastSavedContent = ''
  let autoSaveTimer: ReturnType<typeof setTimeout> | null = null
  let isDirty = false

  // 手动保存
  const handleSave = async () => {
    if (!chapter.value?.title?.trim()) {
      ElMessage.warning('请输入章节标题')
      return
    }
    saving.value = true
    try {
      if (isCreateMode.value) {
        const result = await api.post(`/projects/${projectId}/chapters`, {
          chapter_number: chapter.value.chapter_number,
          volume_number: chapter.value.volume_number,
          title: chapter.value.title,
          content: chapter.value.content || '',
          blueprint: chapter.value.blueprint || '',
        })
        ElMessage.success('章节创建成功')
        onSaved?.()
        return result.id
      } else {
        await api.put(`/chapters/${chapterId}`, {
          title: chapter.value.title,
          content: chapter.value.content,
          notes: chapter.value.notes || '',
          blueprint: chapter.value.blueprint || '',
        })
        lastSavedContent = chapter.value.content || ''
        isDirty = false
        saveStatus.value = 'saved'
        ElMessage.success('保存成功')
      }
    } catch (error: any) {
      ElMessage.error(error?.message || '保存失败')
    } finally {
      saving.value = false
    }
  }

  // 新建模式自动保存
  const autoSaveIfCreate = async (): Promise<number | null> => {
    if (!isCreateMode.value) return parseInt(chapterId as string)
    if (!chapter.value?.title?.trim()) {
      ElMessage.warning('请先输入章节标题')
      return null
    }
    try {
      const result = await api.post(`/projects/${projectId}/chapters`, {
        chapter_number: chapter.value.chapter_number,
        volume_number: chapter.value.volume_number,
        title: chapter.value.title,
        content: chapter.value.content || '',
      })
      return result.id
    } catch (error: any) {
      ElMessage.error('自动保存失败，请先手动保存')
      return null
    }
  }

  // 静默保存（自动触发）
  const silentSave = async () => {
    if (!isDirty || isCreateMode.value || saving.value) return
    if (!chapter.value?.title?.trim()) return
    saving.value = true
    saveStatus.value = 'saving'
    try {
      await api.put(`/chapters/${chapterId}`, {
        title: chapter.value.title,
        content: chapter.value.content,
        notes: chapter.value.notes || '',
        blueprint: chapter.value.blueprint || '',
      })
      lastSavedContent = chapter.value.content || ''
      isDirty = false
      saveStatus.value = 'saved'
    } catch {
      saveStatus.value = 'unsaved'
    } finally {
      saving.value = false
    }
  }

  const scheduleAutoSave = () => {
    if (autoSaveTimer) clearTimeout(autoSaveTimer)
    if (isCreateMode.value) return
    autoSaveTimer = setTimeout(silentSave, 30000)
  }

  // 监听内容变化
  watch(
    () => chapter.value?.content,
    (newContent) => {
      if (!newContent && newContent !== '') return
      if (newContent === lastSavedContent) return
      isDirty = true
      saveStatus.value = 'unsaved'
      scheduleAutoSave()
    },
  )

  watch(
    () => chapter.value?.title,
    () => {
      if (!chapter.value) return
      isDirty = true
      saveStatus.value = 'unsaved'
      scheduleAutoSave()
    },
  )

  // 离开页面提醒
  onBeforeRouteLeave((to, from, next) => {
    if (!isDirty) return next()
    ElMessageBox.confirm('当前章节有未保存的修改，确定离开吗？', '未保存的修改', {
      confirmButtonText: '离开（不保存）',
      cancelButtonText: '留下',
      type: 'warning',
    })
      .then(() => next())
      .catch(() => next(false))
  })

  // 浏览器关闭提醒
  const handleBeforeUnload = (e: BeforeUnloadEvent) => {
    if (isDirty) {
      e.preventDefault()
      e.returnValue = ''
    }
  }
  window.addEventListener('beforeunload', handleBeforeUnload)

  onBeforeUnmount(() => {
    window.removeEventListener('beforeunload', handleBeforeUnload)
    if (autoSaveTimer) clearTimeout(autoSaveTimer)
  })

  return {
    saving,
    saveStatus,
    handleSave,
    autoSaveIfCreate,
    silentSave,
  }
}
