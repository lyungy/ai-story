import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/client'
import { aiStream } from '@/api'
import type StreamOutput from '@/components/ai/StreamOutput.vue'

/**
 * AI 流式生成 composable
 * 负责：AI 生成（完整/续写/简单模式）、Prompt 预览、流式输出控制
 */
export function useAIStream(
  projectId: string,
  chapter: ReturnType<typeof import('vue').Ref<any>>,
  isCreateMode: ReturnType<typeof import('vue').Ref<boolean>>,
  autoSaveIfCreate: () => Promise<number | null>,
) {
  const router = useRouter()
  const generating = ref(false)
  const showPromptEditor = ref(false)
  const showStreamOutput = ref(false)
  const showPromptPreview = ref(false)
  const promptPreviewData = ref<any>(null)
  const promptData = ref({ system: '', user: '' })
  const streamRef = ref<InstanceType<typeof StreamOutput> | null>(null)
  let streamController: AbortController | null = null
  let pendingStreamType = ''

  const setPendingStreamType = (type: string) => { pendingStreamType = type }
  const getPendingStreamType = () => pendingStreamType

  // 使用完整 Prompt 组装的 AI 生成（流式）
  const handleAIGenerate = async (type = 'generate') => {
    const prompts: Record<string, string> = {
      generate: '请生成本章的完整内容',
      continue: '请从当前位置继续写下去',
      rewrite: '请重写选中的段落，使其更加生动',
      dialogue: '请为以下场景生成对话',
    }

    try {
      const { value: userInput } = await ElMessageBox.prompt(
        prompts[type] + '\n\n可以添加额外的要求或提示：',
        'AI生成（完整上下文）',
        {
          confirmButtonText: '下一步：预览Prompt',
          cancelButtonText: '取消',
          inputType: 'textarea',
          inputPlaceholder: '可选：添加特殊要求...',
          inputValue: type === 'continue' ? '从上一章结尾自然衔接，继续写下去' : '',
        },
      )

      if (userInput === undefined) return

      const cid = await autoSaveIfCreate()
      if (!cid) return

      generating.value = true
      const preview = await api.post('/ai/preview-prompt', {
        project_id: parseInt(projectId),
        chapter_id: cid,
        provider: 'MiMo',
        model: 'mimo-v2.5-pro',
        user_input: userInput,
        preview_only: true,
      })

      if (!preview.success) {
        ElMessage.error('获取Prompt失败')
        return
      }

      pendingStreamType = type
      promptData.value = { system: preview.data.system, user: preview.data.user }
      showPromptEditor.value = true
    } catch (error: any) {
      if (error !== 'cancel') ElMessage.error(error?.message || '生成失败')
    } finally {
      generating.value = false
    }
  }

  // Prompt 确认后开始流式生成
  const handlePromptConfirm = (data: { system: string; user: string }) => {
    showPromptEditor.value = false
    showStreamOutput.value = true

    setTimeout(() => {
      streamRef.value?.startStreaming()
      streamController = aiStream(
        {
          messages: [
            { role: 'system', content: data.system },
            { role: 'user', content: data.user },
          ],
          temperature: 0.7,
          max_tokens: 64000,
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

  // 流式完成
  const handleStreamComplete = (content: string) => {
    showStreamOutput.value = false
    onStreamDone?.(content, pendingStreamType)
  }

  const handleStreamStop = () => streamController?.abort()

  // 预览 Prompt
  const handlePreviewPrompt = async () => {
    try {
      const cid = await autoSaveIfCreate()
      if (!cid) return
      generating.value = true
      const result = await api.post('/ai/preview-prompt', {
        project_id: parseInt(projectId),
        chapter_id: cid,
        provider: 'MiMo',
        model: 'mimo-v2.5-pro',
        preview_only: true,
      })
      if (result.success) {
        promptPreviewData.value = result.data
        showPromptPreview.value = true
        if (isCreateMode.value && cid) {
          router.replace(`/projects/${projectId}/chapters/${cid}`)
        }
      }
    } catch (error: any) {
      ElMessage.error(error?.message || '预览失败')
    } finally {
      generating.value = false
    }
  }

  // 简单模式 AI 生成
  const handleSimpleGenerate = async () => {
    try {
      const { value: input } = await ElMessageBox.prompt('请输入提示词：', 'AI生成（简单模式）', {
        confirmButtonText: '下一步：预览Prompt',
        cancelButtonText: '取消',
        inputType: 'textarea',
      })
      if (input === undefined) return
      pendingStreamType = 'generate'
      promptData.value = {
        system: '你是一位专业的小说写作助手。请根据用户的要求生成高质量的小说内容。使用Markdown格式输出。',
        user: input,
      }
      showPromptEditor.value = true
    } catch (error: any) {
      if (error !== 'cancel') ElMessage.error(error?.message || '生成失败')
    }
  }

  return {
    generating,
    showPromptEditor,
    showStreamOutput,
    showPromptPreview,
    promptPreviewData,
    promptData,
    streamRef,
    setPendingStreamType,
    getPendingStreamType,
    handleAIGenerate,
    handlePromptConfirm,
    handleStreamComplete,
    handleStreamStop,
    handlePreviewPrompt,
    handleSimpleGenerate,
  }
}
