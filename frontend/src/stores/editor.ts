import { defineStore } from 'pinia'
import { ref, watch } from 'vue'

/**
 * 编辑器全局状态 Store
 * - AI Provider/Model 选择记忆（localStorage）
 * - 编辑器 UI 偏好
 */
export const useEditorStore = defineStore('editor', () => {
  // ==================== AI Provider/Model 选择 ====================
  const selectedProvider = ref(localStorage.getItem('ai_provider') || '')
  const selectedModel = ref(localStorage.getItem('ai_model') || '')

  function setProvider(p: string) {
    selectedProvider.value = p
    localStorage.setItem('ai_provider', p)
  }

  function setModel(m: string) {
    selectedModel.value = m
    localStorage.setItem('ai_model', m)
  }

  function setProviderModel(provider: string, model: string) {
    setProvider(provider)
    setModel(model)
  }

  // ==================== 编辑器偏好 ====================
  const autoSaveEnabled = ref(localStorage.getItem('auto_save') !== 'false')
  const autoSaveInterval = ref(Number(localStorage.getItem('auto_save_interval')) || 30)
  const showSidebarDefault = ref(localStorage.getItem('show_sidebar') === 'true')
  const editorFontSize = ref(Number(localStorage.getItem('editor_font_size')) || 16)

  watch(autoSaveEnabled, (v) => localStorage.setItem('auto_save', String(v)))
  watch(autoSaveInterval, (v) => localStorage.setItem('auto_save_interval', String(v)))
  watch(showSidebarDefault, (v) => localStorage.setItem('show_sidebar', String(v)))
  watch(editorFontSize, (v) => localStorage.setItem('editor_font_size', String(v)))

  // ==================== 全局加载状态 ====================
  const globalLoading = ref(false)
  const loadingText = ref('')

  function showLoading(text = '加载中...') {
    globalLoading.value = true
    loadingText.value = text
  }

  function hideLoading() {
    globalLoading.value = false
    loadingText.value = ''
  }

  return {
    // AI 选择
    selectedProvider,
    selectedModel,
    setProvider,
    setModel,
    setProviderModel,
    // 编辑器偏好
    autoSaveEnabled,
    autoSaveInterval,
    showSidebarDefault,
    editorFontSize,
    // 全局加载
    globalLoading,
    loadingText,
    showLoading,
    hideLoading,
  }
})
