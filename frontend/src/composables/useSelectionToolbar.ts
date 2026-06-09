import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { aiStream } from '@/api'

/**
 * 选中文本 AI 操作 composable
 * 负责：选中文本检测、AI 改写/扩写/缩写/对话化、预览确认替换
 */
export function useSelectionToolbar(
  chapter: ReturnType<typeof import('vue').Ref<any>>,
  textareaRef: ReturnType<typeof import('vue').Ref<HTMLTextAreaElement | null>>,
  streamRef: ReturnType<typeof import('vue').Ref<any>>,
  showStreamOutput: ReturnType<typeof import('vue').Ref<boolean>>,
  setPendingStreamType: (type: string) => void,
) {
  const selectionToolbar = ref({
    show: false,
    style: {} as any,
    loading: false,
    start: 0,
    end: 0,
    text: '',
  })

  // 改写预览弹窗
  const showRewritePreview = ref(false)
  const rewritePreviewData = ref({ original: '', result: '', type: '' })
  const rewritePreviewEditable = ref('')

  let lastMouseY = 0
  let pendingRewriteRange = { start: 0, end: 0, type: '' }
  let streamController: AbortController | null = null

  const rewriteTypeLabel: Record<string, string> = {
    rewrite: '✏️ 改写',
    expand: '📝 扩写',
    shrink: '📎 缩写',
    dialogue: '💬 对话化',
  }

  const onMouseUp = (e: MouseEvent) => {
    lastMouseY = e.clientY
    setTimeout(checkSelection, 10)
  }

  const checkSelection = () => {
    const el = textareaRef.value
    if (!el) return
    const start = el.selectionStart
    const end = el.selectionEnd
    if (start === end || start === undefined) {
      selectionToolbar.value.show = false
      return
    }
    const selectedText = el.value.substring(start, end).trim()
    if (!selectedText || selectedText.length < 5) {
      selectionToolbar.value.show = false
      return
    }
    const rect = el.getBoundingClientRect()
    const relativeY = lastMouseY - rect.top + 20
    const top = Math.min(Math.max(relativeY, 10), rect.height - 60)
    selectionToolbar.value = {
      show: true,
      style: { position: 'absolute', top: top + 'px', left: '50%', transform: 'translateX(-50%)', zIndex: 9999 },
      loading: false,
      start,
      end,
      text: selectedText,
    }
  }

  const aiRewrite = (type: string) => {
    const { text, start, end } = selectionToolbar.value
    selectionToolbar.value.show = false

    const prompts: Record<string, string> = {
      rewrite: `请改写以下内容，保持原意但用不同的表达方式，保持相同的风格和长度。只输出改写后的内容，不要加任何解释：\n\n${text}`,
      expand: `请将以下内容扩写，增加更多细节和描写，使其更丰富生动。只输出扩写后的内容，不要加任何解释：\n\n${text}`,
      shrink: `请将以下内容精简，去除冗余，保留核心信息，缩短为原文的 50-70%。只输出精简后的内容，不要加任何解释：\n\n${text}`,
      dialogue: `请将以下叙述改写为对话形式，加入角色的台词和动作描写。只输出对话内容，不要加任何解释：\n\n${text}`,
    }

    pendingRewriteRange = { start, end, type }
    setPendingStreamType('rewrite')
    showStreamOutput.value = true

    setTimeout(() => {
      streamRef.value?.startStreaming()
      streamController = aiStream(
        {
          messages: [{ role: 'user', content: prompts[type] || prompts.rewrite }],
          temperature: 0.7,
          max_tokens: 4000,
        },
        {
          onThinking: (text) => streamRef.value?.appendThinking(text),
          onContent: (text) => streamRef.value?.appendContent(text),
          onDone: () => streamRef.value?.setDone(),
          onError: (msg) => streamRef.value?.setError(msg),
        },
      )
    }, 100)
  }

  const handleRewriteComplete = (content: string) => {
    showStreamOutput.value = false
    rewritePreviewData.value = {
      original: selectionToolbar.value.text || '',
      result: content,
      type: pendingRewriteRange.type,
    }
    rewritePreviewEditable.value = content
    showRewritePreview.value = true
  }

  const confirmRewrite = () => {
    const { start, end } = pendingRewriteRange
    const content = chapter.value.content || ''
    chapter.value.content = content.substring(0, start) + rewritePreviewEditable.value + content.substring(end)
    showRewritePreview.value = false
    ElMessage.success('已替换')
  }

  const cancelRewrite = () => {
    showRewritePreview.value = false
    ElMessage.info('已取消')
  }

  return {
    selectionToolbar,
    showRewritePreview,
    rewritePreviewData,
    rewritePreviewEditable,
    rewriteTypeLabel,
    onMouseUp,
    checkSelection,
    aiRewrite,
    handleRewriteComplete,
    confirmRewrite,
    cancelRewrite,
  }
}
