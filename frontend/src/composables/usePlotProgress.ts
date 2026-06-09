import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api/client'
import { aiStream } from '@/api'

/**
 * 情节进展管理 composable
 * 负责：情节进展表单、AI 辅助生成、保存
 */
export function usePlotProgress(
  projectId: string,
  chapter: ReturnType<typeof import('vue').Ref<any>>,
  characters: ReturnType<typeof import('vue').Ref<any[]>>,
  foreshadowing: ReturnType<typeof import('vue').Ref<any[]>>,
  project: ReturnType<typeof import('vue').Ref<any>>,
  autoSaveIfCreate: () => Promise<number | null>,
  streamRef: ReturnType<typeof import('vue').Ref<any>>,
  showStreamOutput: ReturnType<typeof import('vue').Ref<boolean>>,
  setPendingStreamType: (type: string) => void,
) {
  const showProgressDialog = ref(false)
  const progressForm = ref({
    core_event: '',
    plot_status: '',
    character_changes: '',
    foreshadowing_ops: '',
    mood: '',
  })
  const progressAIHint = ref('')
  const progressAILoading = ref(false)

  let promptDataSystem = ''
  let promptDataUser = ''
  let streamController: AbortController | null = null

  const openProgressDialog = () => {
    progressForm.value = { core_event: '', plot_status: '', character_changes: '', foreshadowing_ops: '', mood: '' }
    progressAIHint.value = ''
    showProgressDialog.value = true
  }

  // AI 生成情节进展（流式）
  const handleProgressAIGenerate = async () => {
    const cid = await autoSaveIfCreate()
    if (!cid) return

    const hint = progressAIHint.value ? `\n用户要求：${progressAIHint.value}` : ''
    const chars = (characters.value as any[])
      .map((c: any) => `- ${c.name}（${c.role_type}，${c.identity || '未知'}）`)
      .join('\n') || '暂无'
    const fs = (foreshadowing.value as any[])
      .map((f: any) => `- ${f.code}: ${f.description}（${f.status}）`)
      .join('\n') || '暂无'

    promptDataSystem = '你是一位专业的小说编辑。请阅读章节内容，提取情节进展信息。严格按JSON格式返回。'
    promptDataUser = `小说：《${(project.value as any)?.name || ''}》 类型：${(project.value as any)?.genre || '未设置'}

章节：第${(chapter.value as any)?.chapter_number || '?'}章 ${(chapter.value as any)?.title || '未命名'}
字数：${(chapter.value as any)?.content?.length || 0}字

章节内容（前6000字）：
${((chapter.value as any)?.content || '').substring(0, 6000)}

已有角色：
${chars}

已有伏笔：
${fs}
${hint}

请提取情节进展，严格按以下JSON格式返回：
{"core_event":"核心事件(1-3句话)","plot_status":"情节线状态变化","character_changes":"角色变化","foreshadowing_ops":"伏笔操作","mood":"情绪基调"}`

    setPendingStreamType('plot_progress')
    showProgressDialog.value = false
    // 通知外部打开 PromptEditor
    return { system: promptDataSystem, user: promptDataUser }
  }

  // Prompt 确认后流式生成
  const handlePromptConfirmPlotProgress = (data: { system: string; user: string }) => {
    showStreamOutput.value = true
    setTimeout(() => {
      streamRef.value?.startStreaming()
      streamController = aiStream(
        {
          messages: [{ role: 'system', content: data.system }, { role: 'user', content: data.user }],
          temperature: 0.5,
          max_tokens: 1500,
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

  // 流式完成：填入表单
  const handleStreamCompletePlotProgress = (content: string) => {
    showStreamOutput.value = false
    try {
      let jsonStr = content
      const match = content.match(/```(?:json)?\s*\n?(\{[\s\S]*?\})\s*```/)
      if (match) jsonStr = match[1]
      else {
        const b = content.match(/\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}/)
        if (b) jsonStr = b[0]
      }
      const data = JSON.parse(jsonStr)
      progressForm.value.core_event = data.core_event || ''
      progressForm.value.plot_status = data.plot_status || ''
      progressForm.value.character_changes = data.character_changes || ''
      progressForm.value.foreshadowing_ops = data.foreshadowing_ops || ''
      progressForm.value.mood = data.mood || ''
      ElMessage.success('AI已生成情节进展，请审核后保存')
    } catch {
      progressForm.value.core_event = content
      ElMessage.warning('AI返回格式异常，已填入核心事件，请手动调整')
    }
    showProgressDialog.value = true
  }

  // 保存情节进展
  const handleSaveProgress = async () => {
    if (!progressForm.value.core_event?.trim()) {
      ElMessage.warning('请填写核心事件')
      return
    }
    try {
      const cid = await autoSaveIfCreate()
      if (!cid) return
      await api.post(`/projects/${projectId}/plot-progress`, {
        chapter_id: cid,
        ...progressForm.value,
      })
      ElMessage.success('情节进展已保存')
      showProgressDialog.value = false
    } catch (error: any) {
      ElMessage.error(error?.message || '保存失败')
    }
  }

  const handleRecordProgress = () => {
    progressForm.value = { core_event: '', plot_status: '', character_changes: '', foreshadowing_ops: '', mood: '' }
    openProgressDialog()
  }

  return {
    showProgressDialog,
    progressForm,
    progressAIHint,
    progressAILoading,
    openProgressDialog,
    handleProgressAIGenerate,
    handlePromptConfirmPlotProgress,
    handleStreamCompletePlotProgress,
    handleSaveProgress,
    handleRecordProgress,
  }
}
