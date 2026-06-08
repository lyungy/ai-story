<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, computed, watch } from 'vue'
import { useRoute, useRouter, onBeforeRouteLeave } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { marked } from 'marked'
import api from '@/api/client'
import { aiStream } from '@/api'
import PromptEditor from '@/components/ai/PromptEditor.vue'
import StreamOutput from '@/components/ai/StreamOutput.vue'
import type { StreamCallbacks } from '@/api'

const route = useRoute()
const router = useRouter()
const projectId = route.params.projectId
const chapterId = route.params.chapterId
const isCreateMode = computed(() => !chapterId || chapterId === 'new')

const project = ref(null)
const chapter = ref(null)
const prevChapter = ref<any>(null)  // 上一章（用于参考）
const showRefPanel = ref(true)  // 参考面板折叠状态
const characters = ref([])
const foreshadowing = ref([])
const foreshadowFilter = ref<'relevant' | 'all'>('relevant')

// 过滤伏笔：本章相关 vs 全部
const filteredForeshadowing = computed(() => {
  if (foreshadowFilter.value === 'all') return foreshadowing.value
  const chNum = chapter.value?.chapter_number
  if (!chNum) return foreshadowing.value
  return (foreshadowing.value as any[]).filter(f => {
    // 埋设章节 = 当前章
    if (f.setup_chapter_id === chapter.value?.id) return true
    // 预计回收范围包含当前章号
    if (f.expected_recycle) {
      const rec = f.expected_recycle
      // 提取所有数字，精确匹配章号
      const nums = rec.match(/\d+/g)?.map(Number) || []
      if (nums.includes(chNum)) return true
      // 范围匹配：5-8、5~8
      const rangeMatch = rec.match(/(\d+)\s*[-~]\s*(\d+)/)
      if (rangeMatch && chNum >= parseInt(rangeMatch[1]) && chNum <= parseInt(rangeMatch[2])) return true
    }
    return false
  })
})
const worldbuilding = ref<any[]>([])
const plotProgress = ref<any[]>([])  // 最近的情节进展

// 角色详情抽屉
const showCharDrawer = ref(false)
const selectedChar = ref<any>(null)
const openCharDrawer = (char: any) => {
  selectedChar.value = char
  showCharDrawer.value = true
}
const expandedCharId = ref<number | null>(null)  // 展开的角色 ID
const templates = ref([])
const loading = ref(true)
const generating = ref(false)
const showPreview = ref(false)
const showPromptEditor = ref(false)
const showStreamOutput = ref(false)
const promptData = ref({ system: '', user: '' })
const streamRef = ref<InstanceType<typeof StreamOutput> | null>(null)
let streamController: AbortController | null = null
let pendingStreamType = ''
// 情节进展
const showProgressDialog = ref(false)
const progressForm = ref({
  core_event: '',
  plot_status: '',
  character_changes: '',
  foreshadowing_ops: '',
  mood: ''
})
const progressAIHint = ref('')
const progressAILoading = ref(false)
const showContextPanel = ref(false)
const showPromptPreview = ref(false)
const promptPreviewData = ref(null)
const isFullscreen = ref(false)
const saving = ref(false)
const saveStatus = ref<'saved' | 'saving' | 'unsaved' | 'idle'>('idle')
let lastSavedContent = ''
let autoSaveTimer: ReturnType<typeof setTimeout> | null = null
let isDirty = false

// 加载数据
const loadData = async () => {
  loading.value = true
  try {
    if (isCreateMode.value) {
      // 新建模式：只加载项目信息，初始化空章节
      const [projectData, charactersData, foreshadowingData, ppData] = await Promise.all([
        api.get(`/projects/${projectId}`),
        api.get(`/projects/${projectId}/characters`),
        api.get(`/projects/${projectId}/foreshadowing`),
        api.get(`/projects/${projectId}/plot-progress`).catch(() => []),
      ])
      project.value = projectData
      characters.value = charactersData
      foreshadowing.value = foreshadowingData
      plotProgress.value = (ppData || []).slice(-5).reverse()  // 最近5条
      templates.value = []
      // 获取已有章节数，自动计算下一章号
      const chapters = await api.get(`/projects/${projectId}/chapters`)
      const nextNum = chapters.length > 0 ? Math.max(...chapters.map(c => c.chapter_number)) + 1 : 1
      chapter.value = {
        chapter_number: nextNum,
        volume_number: 1,
        title: '',
        content: '',
        status: 'draft'
      }
    } else {
      // 编辑模式：加载全部数据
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
      plotProgress.value = (ppData || []).slice(-5).reverse()  // 最近5条
      templates.value = templatesData

      // 加载上一章结尾（参考用）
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
        } catch { /* 非关键路径，静默失败 */ }
      }
    }
  } catch (error) {
    ElMessage.error(error?.message || '加载数据失败')
    console.error(error)
  } finally {
    loading.value = false
  }
}

// 保存章节
const handleSave = async () => {
  if (!chapter.value.title?.trim()) {
    ElMessage.warning('请输入章节标题')
    return
  }
  saving.value = true
  try {
    if (isCreateMode.value) {
      // 新建模式：创建后跳转到编辑页
      const result = await api.post(`/projects/${projectId}/chapters`, {
        chapter_number: chapter.value.chapter_number,
        volume_number: chapter.value.volume_number,
        title: chapter.value.title,
        content: chapter.value.content || '',
        blueprint: chapter.value.blueprint || ''
      })
      ElMessage.success('章节创建成功')
      router.replace(`/projects/${projectId}/chapters/${result.id}`)
    } else {
      // 编辑模式：更新
      await api.put(`/chapters/${chapterId}`, {
        title: chapter.value.title,
        content: chapter.value.content,
        notes: chapter.value.notes || '',
        blueprint: chapter.value.blueprint || ''
      })
      lastSavedContent = chapter.value.content || ''
      isDirty = false
      saveStatus.value = 'saved'
      ElMessage.success('保存成功')
    }
  } catch (error) {
    ElMessage.error(error?.message || '保存失败')
  } finally {
    saving.value = false
  }
}

// 新建模式下自动保存，返回 chapter_id
// 不调 router.replace()，避免组件重建丢失 AI 生成结果
const autoSaveIfCreate = async (): Promise<number | null> => {
  if (!isCreateMode.value) return parseInt(chapterId as string)
  if (!chapter.value.title?.trim()) {
    ElMessage.warning('请先输入章节标题')
    return null
  }
  try {
    const result = await api.post(`/projects/${projectId}/chapters`, {
      chapter_number: chapter.value.chapter_number,
      volume_number: chapter.value.volume_number,
      title: chapter.value.title,
      content: chapter.value.content || ''
    })
    return result.id
  } catch (error) {
    ElMessage.error('自动保存失败，请先手动保存')
    return null
  }
}

// 使用完整Prompt组装的AI生成（流式）
const handleAIGenerate = async (type = 'generate') => {
  const prompts = {
    generate: '请生成本章的完整内容',
    continue: '请从当前位置继续写下去',
    rewrite: '请重写选中的段落，使其更加生动',
    dialogue: '请为以下场景生成对话'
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
        inputValue: type === 'continue' ? '从上一章结尾自然衔接，继续写下去' : ''
      }
    )

    if (userInput === undefined) return

    // 新建模式下自动保存
    const cid = await autoSaveIfCreate()
    if (!cid) return

    generating.value = true
    // 调用 preview-prompt 获取组装好的 prompt
    const preview = await api.post('/ai/preview-prompt', {
      project_id: parseInt(projectId),
      chapter_id: cid,
      provider: 'MiMo',
      model: 'mimo-v2.5-pro',
      user_input: userInput,
      preview_only: true
    })

    if (!preview.success) {
      ElMessage.error('获取Prompt失败')
      return
    }

    // 保存生成类型，用于完成后插入方式
    pendingStreamType = type
    promptData.value = {
      system: preview.data.system,
      user: preview.data.user,
    }
    showPromptEditor.value = true
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error(error?.message || '生成失败')
    }
  } finally {
    generating.value = false
  }
}

// Prompt 确认后开始流式生成（根据 pendingStreamType 分发）
const handlePromptConfirm = (data: { system: string; user: string }) => {
  if (pendingStreamType === 'plot_progress') {
    handlePromptConfirmPlotProgress(data)
    return
  }

  showPromptEditor.value = false
  showStreamOutput.value = true

  setTimeout(() => {
    streamRef.value?.startStreaming()

    streamController = aiStream({
      messages: [
        { role: 'system', content: data.system },
        { role: 'user', content: data.user },
      ],
      temperature: 0.7,
      max_tokens: 64000,
    }, {
      onThinking: (text) => streamRef.value?.appendThinking(text),
      onContent: (text) => streamRef.value?.appendContent(text),
      onDone: () => streamRef.value?.setDone(),
      onError: (msg) => streamRef.value?.setError(msg),
    })
  }, 100)
}

// 流式完成：根据类型分发
const handleStreamComplete = (content: string) => {
  if (pendingStreamType === 'plot_progress') {
    handleStreamCompletePlotProgress(content)
    return
  }
  if (pendingStreamType === 'rewrite') {
    handleRewriteComplete(content)
    return
  }

  showStreamOutput.value = false

  // 分离正文和创作笔记（以 --- + ## 创作笔记 为分隔）
  let mainContent = content
  let notes = ''
  const noteMatch = content.match(/\n\n---\s*\n+##\s*创作笔记[\s\S]*$/)
  if (noteMatch) {
    mainContent = content.substring(0, noteMatch.index).trim()
    notes = noteMatch[0].replace(/^\n*---\s*\n+##\s*创作笔记\s*\n*/, '').trim()
  }

  if (pendingStreamType === 'continue') {
    chapter.value.content = (chapter.value.content || '') + '\n\n' + mainContent
  } else {
    chapter.value.content = mainContent
  }
  if (notes) {
    chapter.value.notes = (chapter.value.notes || '') + '\n\n' + notes
    ElMessage.success(`生成完成，正文 ${mainContent.length} 字，已自动提取创作笔记`)
  } else {
    ElMessage.success(`生成完成，共 ${mainContent.length} 字`)
  }
  // 新建模式：跳转到编辑模式
  if (isCreateMode.value) {
    const cid = autoSaveIfCreate()
    if (cid && typeof cid === 'object' && cid.then) {
      cid.then(id => { if (id) router.replace(`/projects/${projectId}/chapters/${id}`) })
    }
  }
}

const handleStreamStop = () => streamController?.abort()

// 预览Prompt
const handlePreviewPrompt = async () => {
  try {
    // 新建模式下自动保存
    const cid = await autoSaveIfCreate()
    if (!cid) return

    generating.value = true
    
    const result = await api.post('/ai/preview-prompt', {
      project_id: parseInt(projectId),
      chapter_id: cid,
      provider: 'MiMo',
      model: 'mimo-v2.5-pro',
      preview_only: true
    })
    
    if (result.success) {
      promptPreviewData.value = result.data
      showPromptPreview.value = true
      // 新建模式：预览成功后跳转到编辑模式
      if (isCreateMode.value && cid) {
        router.replace(`/projects/${projectId}/chapters/${cid}`)
      }
    }
  } catch (error) {
    ElMessage.error(error?.message || '预览失败')
  } finally {
    generating.value = false
  }
}

// 简单模式AI生成（流式）
const handleSimpleGenerate = async () => {
  try {
    const { value: input } = await ElMessageBox.prompt(
      '请输入提示词：',
      'AI生成（简单模式）',
      {
        confirmButtonText: '下一步：预览Prompt',
        cancelButtonText: '取消',
        inputType: 'textarea',
      }
    )

    if (input === undefined) return

    pendingStreamType = 'generate'
    promptData.value = {
      system: '你是一位专业的小说写作助手。请根据用户的要求生成高质量的小说内容。使用Markdown格式输出。',
      user: input,
    }
    showPromptEditor.value = true
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error(error?.message || '生成失败')
    }
  }
}

// 标记完成
const handleMarkComplete = async () => {
  try {
    await api.put(`/chapters/${chapterId}`, {
      status: 'completed'
    })
    chapter.value.status = 'completed'
    ElMessage.success('已标记为完成')

    // 提醒记录情节进展
    try {
      await ElMessageBox.confirm(
        '章节已完成！是否现在记录情节进展？\n\n情节进展会作为后续章节生成的上下文，帮助 AI 保持故事连贯性。',
        '📝 记录情节进展',
        {
          confirmButtonText: '记录情节进展',
          cancelButtonText: '稍后再说',
          type: 'info',
        }
      )
      openProgressDialog()
    } catch {
      // 用户点了「稍后再说」，不做任何事
    }
  } catch (error) {
    ElMessage.error(error?.message || '操作失败')
  }
}

// 打开情节进展对话框
const openProgressDialog = () => {
  progressForm.value = {
    core_event: '',
    plot_status: '',
    character_changes: '',
    foreshadowing_ops: '',
    mood: ''
  }
  progressAIHint.value = ''
  showProgressDialog.value = true
}

// AI 生成情节进展（流式）
const handleProgressAIGenerate = async () => {
  const cid = await autoSaveIfCreate()
  if (!cid) return

  const hint = progressAIHint.value ? `\n用户要求：${progressAIHint.value}` : ''
  const chars = (characters.value as any[]).map(c => `- ${c.name}（${c.role_type}，${c.identity || '未知'}）`).join('\n') || '暂无'
  const fs = (foreshadowing.value as any[]).map(f => `- ${f.code}: ${f.description}（${f.status}）`).join('\n') || '暂无'

  promptData.value = {
    system: '你是一位专业的小说编辑。请阅读章节内容，提取情节进展信息。严格按JSON格式返回。',
    user: `小说：《${(project.value as any)?.name || ''}》 类型：${(project.value as any)?.genre || '未设置'}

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
{"core_event":"核心事件(1-3句话)","plot_status":"情节线状态变化","character_changes":"角色变化","foreshadowing_ops":"伏笔操作","mood":"情绪基调"}`,
  }
  pendingStreamType = 'plot_progress'
  showProgressDialog.value = false
  showPromptEditor.value = true
}

// Prompt 确认后流式生成情节进展
const handlePromptConfirmPlotProgress = (data: { system: string; user: string }) => {
  showPromptEditor.value = false
  showStreamOutput.value = true
  setTimeout(() => {
    streamRef.value?.startStreaming()
    streamController = aiStream({
      messages: [{ role: 'system', content: data.system }, { role: 'user', content: data.user }],
      temperature: 0.5,
      max_tokens: 1500,
    }, {
      onThinking: (text) => streamRef.value?.appendThinking(text),
      onContent: (text) => streamRef.value?.appendContent(text),
      onDone: () => streamRef.value?.setDone(),
      onError: (msg) => streamRef.value?.setError(msg),
    })
  }, 100)
}

// 流式完成：填入情节进展表单
const handleStreamCompletePlotProgress = (content: string) => {
  showStreamOutput.value = false
  try {
    let jsonStr = content
    const match = content.match(/```(?:json)?\s*\n?(\{[\s\S]*?\})\s*```/)
    if (match) jsonStr = match[1]
    else { const b = content.match(/\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}/); if (b) jsonStr = b[0] }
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

// 记录情节进展（旧入口，保留兼容）
const handleRecordProgress = () => {
  progressForm.value = { core_event: '', plot_status: '', character_changes: '', foreshadowing_ops: '', mood: '' }
  openProgressDialog()
}

// 计算字数
const wordCount = computed(() => {
  return chapter.value?.content?.length || 0
})

// 预计阅读时间
const readTime = computed(() => {
  const minutes = Math.ceil(wordCount.value / 500)
  return minutes < 1 ? '< 1' : minutes
})

// Markdown 渲染
const renderedContent = computed(() => {
  const md = chapter.value?.content || ''
  if (!md) return ''
  try {
    return marked.parse(md, { breaks: true })
  } catch {
    return md.replace(/\n/g, '<br>')
  }
})

// 获取角色颜色
const getRoleColor = (type) => {
  const colors = { main: '#6366f1', supporting: '#8b5cf6', minor: '#a78bfa' }
  return colors[type] || '#a78bfa'
}

// 获取伏笔状态
const getFSStatus = (status) => {
  const map = { active: '待回收', resolved: '已回收', abandoned: '已放弃' }
  return map[status] || status
}

// 切换全屏
const toggleFullscreen = () => {
  isFullscreen.value = !isFullscreen.value
}

// ==================== 自动保存 + 离开提醒 ====================

// 内容变化监听，触发自动保存
watch(
  () => chapter.value?.content,
  (newContent) => {
    if (!newContent && newContent !== '') return
    if (newContent === lastSavedContent) return
    isDirty = true
    saveStatus.value = 'unsaved'
    scheduleAutoSave()
  }
)

watch(
  () => chapter.value?.title,
  () => {
    if (!chapter.value) return
    isDirty = true
    saveStatus.value = 'unsaved'
    scheduleAutoSave()
  }
)

const scheduleAutoSave = () => {
  if (autoSaveTimer) clearTimeout(autoSaveTimer)
  if (isCreateMode.value) return  // 新建模式不自动保存（首次由 autoSaveIfCreate 处理）
  autoSaveTimer = setTimeout(() => {
    silentSave()
  }, 30000)
}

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
      blueprint: chapter.value.blueprint || ''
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

// ==================== 选中文本 AI 操作 ====================
const textareaRef = ref<HTMLTextAreaElement | null>(null)
const selectionToolbar = ref({
  show: false,
  style: {} as any,
  loading: false,
  start: 0,
  end: 0,
  text: '',
})

// 记录鼠标位置用于定位浮层
let lastMouseY = 0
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
  // 使用鼠标 Y 坐标定位，相对于 textarea 容器
  const rect = el.getBoundingClientRect()
  const relativeY = lastMouseY - rect.top + 20
  const top = Math.min(Math.max(relativeY, 10), rect.height - 60)
  selectionToolbar.value = {
    show: true,
    style: { position: 'absolute', top: top + 'px', left: '50%', transform: 'translateX(-50%)', zIndex: 9999 },
    loading: false,
    start, end, text: selectedText,
  }
}

// 渲染角色档案 Markdown
const renderProfile = (profile: string) => {
  if (!profile) return ''
  try {
    return marked.parse(profile, { breaks: true })
  } catch {
    return profile.replace(/\n/g, '<br>')
  }
}

// 改写类型标签
const rewriteTypeLabel: Record<string, string> = {
  rewrite: '✏️ 改写',
  expand: '📝 扩写',
  shrink: '📎 缩写',
  dialogue: '💬 对话化',
}

// 改写预览弹窗
const showRewritePreview = ref(false)
const rewritePreviewData = ref({ original: '', result: '', type: '' })
const rewritePreviewEditable = ref('')

const aiRewrite = (type: string) => {
  const { text, start, end } = selectionToolbar.value
  selectionToolbar.value.show = false

  const prompts: Record<string, string> = {
    rewrite: `请改写以下内容，保持原意但用不同的表达方式，保持相同的风格和长度。只输出改写后的内容，不要加任何解释：\n\n${text}`,
    expand: `请将以下内容扩写，增加更多细节和描写，使其更丰富生动。只输出扩写后的内容，不要加任何解释：\n\n${text}`,
    shrink: `请将以下内容精简，去除冗余，保留核心信息，缩短为原文的 50-70%。只输出精简后的内容，不要加任何解释：\n\n${text}`,
    dialogue: `请将以下叙述改写为对话形式，加入角色的台词和动作描写。只输出对话内容，不要加任何解释：\n\n${text}`,
  }

  pendingStreamType = 'rewrite'
  pendingRewriteRange = { start, end, type }
  showStreamOutput.value = true

  setTimeout(() => {
    streamRef.value?.startStreaming()
    streamController = aiStream({
      messages: [
        { role: 'user', content: prompts[type] || prompts.rewrite },
      ],
      temperature: 0.7,
      max_tokens: 4000,
    }, {
      onThinking: (text) => streamRef.value?.appendThinking(text),
      onContent: (text) => streamRef.value?.appendContent(text),
      onDone: () => streamRef.value?.setDone(),
      onError: (msg) => streamRef.value?.setError(msg),
    })
  }, 100)
}

// 改写流式完成 → 弹出预览确认
let pendingRewriteRange = { start: 0, end: 0, type: '' }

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

// 确认替换
const confirmRewrite = () => {
  const { start, end } = pendingRewriteRange
  const content = chapter.value.content || ''
  chapter.value.content = content.substring(0, start) + rewritePreviewEditable.value + content.substring(end)
  showRewritePreview.value = false
  ElMessage.success('已替换')
}

// 取消改写
const cancelRewrite = () => {
  showRewritePreview.value = false
  ElMessage.info('已取消')
}

// Ctrl+S / Cmd+S 快捷键
const handleKeydown = (e: KeyboardEvent) => {
  if ((e.metaKey || e.ctrlKey) && e.key === 's') {
    e.preventDefault()
    handleSave()
  }
}

onMounted(() => {
  loadData()
  window.addEventListener('keydown', handleKeydown)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', handleKeydown)
  if (autoSaveTimer) clearTimeout(autoSaveTimer)
})

// 离开页面提醒
onBeforeRouteLeave((to, from, next) => {
  if (!isDirty) return next()
  ElMessageBox.confirm(
    '当前章节有未保存的修改，确定离开吗？',
    '未保存的修改',
    {
      confirmButtonText: '离开（不保存）',
      cancelButtonText: '留下',
      type: 'warning',
    }
  ).then(() => next()).catch(() => next(false))
})

// 浏览器关闭/刷新提醒
const handleBeforeUnload = (e: BeforeUnloadEvent) => {
  if (isDirty) {
    e.preventDefault()
    e.returnValue = ''
  }
}
window.addEventListener('beforeunload', handleBeforeUnload)
onBeforeUnmount(() => window.removeEventListener('beforeunload', handleBeforeUnload))

</script>

<template>
  <div class="editor-page" :class="{ 'is-fullscreen': isFullscreen }" v-loading="loading">
    <!-- 顶部导航栏 -->
    <header class="editor-header">
      <div class="header-left">
        <button class="btn-back" @click="router.push(`/projects/${projectId}/chapters`)">
          <el-icon><ArrowLeft /></el-icon>
          <span>返回</span>
        </button>
        
        <div class="breadcrumb">
          <span class="project-name">{{ project?.name }}</span>
          <span class="separator">/</span>
          <span class="chapter-name" v-if="chapter">
            {{ isCreateMode ? '新建章节' : `第${chapter.chapter_number}章` }}
          </span>
        </div>
      </div>
      
      <div class="header-center" v-if="chapter">
        <input 
          v-model="chapter.title" 
          class="title-input"
          :placeholder="isCreateMode ? '输入章节标题（必填）...' : '输入章节标题...'"
        />
        <span v-if="!isCreateMode" class="status-badge" :class="chapter.status">
          {{ chapter.status === 'completed' ? '已完成' : '草稿' }}
        </span>
        <span v-else class="status-badge draft">新建</span>
      </div>
      
      <div class="header-right">
        <div class="stats">
          <span class="stat-item">
            <span class="stat-value">{{ wordCount.toLocaleString() }}</span>
            <span class="stat-label">字</span>
          </span>
          <span class="stat-divider">·</span>
          <span class="stat-item">
            <span class="stat-value">{{ readTime }}</span>
            <span class="stat-label">分钟</span>
          </span>
        </div>
        
        <span class="save-status" :class="saveStatus">
          <span v-if="saveStatus === 'saved'">✅ 已保存</span>
          <span v-else-if="saveStatus === 'saving'">⏳ 保存中...</span>
          <span v-else-if="saveStatus === 'unsaved'">⚠️ 未保存</span>
        </span>
        <button class="btn-icon" @click="handleSave" :disabled="saving" title="保存 (Ctrl+S)">
          <el-icon><Check /></el-icon>
        </button>
      </div>
    </header>
    
    <!-- 工具栏 -->
    <div class="toolbar">
      <div class="toolbar-left">
        <template v-if="!isCreateMode">
          <div class="tool-group">
            <button class="tool-btn primary" @click="handleAIGenerate('generate')" :disabled="generating">
              <el-icon><MagicStick /></el-icon>
              <span>AI 生成</span>
            </button>
            <button class="tool-btn" @click="handleAIGenerate('continue')" :disabled="generating">
              <el-icon><Right /></el-icon>
              <span>续写</span>
            </button>
          </div>
          
          <div class="tool-divider"></div>
          
          <div class="tool-group">
            <el-dropdown trigger="click">
              <button class="tool-btn">
                <span>更多</span>
                <el-icon class="arrow"><ArrowDown /></el-icon>
              </button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item @click="handlePreviewPrompt">
                    <span class="dropdown-icon">🔍</span> 预览Prompt上下文
                  </el-dropdown-item>
                  <el-dropdown-item @click="handleSimpleGenerate">
                    <span class="dropdown-icon">⚡</span> 简单模式生成
                  </el-dropdown-item>
                  <el-dropdown-item divided @click="handleAIGenerate('rewrite')">
                    <span class="dropdown-icon">✏️</span> 重写段落
                  </el-dropdown-item>
                  <el-dropdown-item @click="handleAIGenerate('dialogue')">
                    <span class="dropdown-icon">💬</span> 生成对话
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </template>
        <div v-else class="create-hint">
          <el-icon><InfoFilled /></el-icon>
          <span>输入标题和内容后，点击右上角保存按钮创建章节</span>
        </div>
      </div>
      
      <div class="toolbar-right">
        <button 
          class="tool-btn toggle" 
          :class="{ active: showContextPanel }"
          @click="showContextPanel = !showContextPanel"
        >
          <el-icon><Notebook /></el-icon>
          <span>素材</span>
        </button>
        <button 
          class="tool-btn toggle" 
          :class="{ active: showPreview }"
          @click="showPreview = !showPreview"
        >
          <el-icon><View /></el-icon>
          <span>预览</span>
        </button>
        
        <div class="tool-divider"></div>
        
        <el-dropdown trigger="click">
          <button class="tool-btn">
            <el-icon><MoreFilled /></el-icon>
          </button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item @click="handleRecordProgress">
                📝 记录情节进展
              </el-dropdown-item>
              <el-dropdown-item @click="handleMarkComplete">
                ✅ 标记完成
              </el-dropdown-item>
              <el-dropdown-item @click="router.push(`/projects/${projectId}/consistency`)">
                🔍 一致性检查
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>
    
    <!-- 主内容区 -->
    <div class="editor-body">
      <!-- 左侧素材面板 -->
      <aside class="sidebar" :class="{ open: showContextPanel }">
        <div class="sidebar-header">
          <h3>写作素材</h3>
          <button class="btn-close" @click="showContextPanel = false">
            <el-icon><Close /></el-icon>
          </button>
        </div>
        
        <div class="sidebar-content">
          <!-- 本章大纲 -->
          <div class="section">
            <div class="section-title">
              <span class="icon">📋</span>
              <span>本章大纲</span>
              <button v-if="chapter?.blueprint" class="btn-clear-note" @click="chapter.blueprint = ''" title="清空">清空</button>
            </div>
            <textarea
              v-if="chapter"
              v-model="chapter.blueprint"
              class="notes-textarea blueprint-textarea"
              placeholder="本章大纲/要点/规划...（AI 生成章节时会作为参考）"
              rows="5"
            ></textarea>
          </div>

          <!-- 角色卡片 -->
          <div class="素材-section">
            <div class="section-title">
              <span class="icon">👥</span>
              <span>角色参考</span>
            </div>
            <div class="character-cards">
              <div v-for="char in characters" :key="char.id" class="character-card" @click="openCharDrawer(char)">
                <div class="char-avatar" :style="{ background: `linear-gradient(135deg, ${getRoleColor(char.role_type)}, ${getRoleColor(char.role_type)}88)` }">
                  {{ char.name[0] }}
                </div>
                <div class="char-info">
                  <div class="char-name">{{ char.name }}</div>
                  <div class="char-role">{{ char.identity || '未设置身份' }}</div>
                </div>
              </div>
            </div>
          </div>
          
          <!-- 情节进展 -->
          <div class="section" v-if="plotProgress.length > 0">
            <div class="section-title">
              <span class="icon">📊</span>
              <span>最近情节进展</span>
            </div>
            <div class="plot-progress-cards">
              <div v-for="pp in plotProgress" :key="pp.id" class="pp-card">
                <div class="pp-chapter">第{{ pp.chapter_number || '?' }}章</div>
                <div class="pp-event" v-if="pp.core_event">{{ pp.core_event }}</div>
                <div class="pp-mood" v-if="pp.mood">{{ pp.mood }}</div>
              </div>
            </div>
          </div>

          <!-- 伏笔卡片 -->
          <div class="section">
            <div class="section-title">
              <span class="icon">🔮</span>
              <span>伏笔提醒</span>
              <el-radio-group v-model="foreshadowFilter" size="small" style="margin-left:auto">
                <el-radio-button value="relevant">本章相关</el-radio-button>
                <el-radio-button value="all">全部</el-radio-button>
              </el-radio-group>
            </div>
            <div v-if="filteredForeshadowing.length === 0" class="empty-hint-sm">暂无相关伏笔</div>
            <div class="foreshadowing-cards">
              <div v-for="f in filteredForeshadowing" :key="f.id" class="foreshadowing-card" :class="f.status">
                <div class="fs-header">
                  <span class="fs-code">{{ f.code }}</span>
                  <span class="fs-status">{{ getFSStatus(f.status) }}</span>
                </div>
                <div class="fs-desc">{{ f.description }}</div>
              </div>
            </div>
          </div>

          <!-- 创作笔记 -->
          <div class="section" v-if="chapter?.notes">
            <div class="section-title">
              <span class="icon">📋</span>
              <span>创作笔记</span>
              <button class="btn-clear-note" @click="chapter.notes = ''" title="清空笔记">清空</button>
            </div>
            <div class="notes-content">
              <textarea v-model="chapter.notes" class="notes-textarea" placeholder="创作笔记..." rows="6"></textarea>
            </div>
          </div>
        </div>
      </aside>
      
      <!-- 编辑器主区域 -->
      <main class="editor-main" v-if="chapter">
        <!-- 参考面板：上一章结尾 + 当前章 blueprint -->
        <div class="ref-panel" v-if="(prevChapter || chapter.blueprint) && showRefPanel">
          <div class="ref-panel-header">
            <span>📝 写作参考</span>
            <button class="btn-close-sm" @click="showRefPanel = false"><el-icon><Close /></el-icon></button>
          </div>
          <div class="ref-panel-body">
            <div class="ref-section" v-if="chapter.blueprint">
              <div class="ref-label">📋 本章规划</div>
              <div class="ref-text">{{ chapter.blueprint }}</div>
            </div>
            <div class="ref-section" v-if="prevChapter">
              <div class="ref-label">📖 上一章结尾（第{{ prevChapter.chapter_number }}章 {{ prevChapter.title }}）</div>
              <div class="ref-text">...{{ prevChapter.ending }}</div>
            </div>
          </div>
        </div>
        <!-- 编辑模式 -->
        <div v-if="!showPreview" class="editor-wrapper">
          <div class="editor-inner">
            <textarea
              ref="textareaRef"
              v-model="chapter.content"
              class="editor-textarea"
              placeholder="开始写作...&#10;&#10;提示：选中文本可使用 AI 局部操作"
              spellcheck="false"
              @mouseup="onMouseUp($event)"
              @keyup="checkSelection"
            ></textarea>
            <!-- 选中文本 AI 工具栏 -->
            <transition name="fade">
              <div v-if="selectionToolbar.show" class="selection-toolbar" :style="selectionToolbar.style">
                <button @click="aiRewrite('rewrite')" :disabled="selectionToolbar.loading">✏️ 改写</button>
                <button @click="aiRewrite('expand')" :disabled="selectionToolbar.loading">📝 扩写</button>
                <button @click="aiRewrite('shrink')" :disabled="selectionToolbar.loading">📎 缩写</button>
                <button @click="aiRewrite('dialogue')" :disabled="selectionToolbar.loading">💬 对话化</button>
              </div>
            </transition>
          </div>
        </div>
        
        <!-- 预览模式 -->
        <div v-else class="preview-wrapper">
          <article class="preview-content">
            <h1 class="preview-title">第{{ chapter.chapter_number }}章 {{ chapter.title }}</h1>
            <div class="preview-text markdown-body" v-html="renderedContent"></div>
          </article>
        </div>
      </main>
    </div>
    
    <!-- 生成状态提示 -->
    <div class="generating-overlay" v-if="generating">
      <div class="generating-card">
        <div class="loading-spinner"></div>
        <div class="generating-text">AI 正在创作中...</div>
        <div class="generating-hint">正在组装上下文并生成内容</div>
      </div>
    </div>
    
    <!-- Prompt预览对话框 -->
    <el-dialog
      v-model="showPromptPreview"
      title="Prompt 上下文预览"
      width="85%"
      top="3vh"
      class="prompt-dialog"
    >
      <div v-if="promptPreviewData" class="prompt-preview">
        <div class="prompt-stats">
          <div class="stat">
            <span class="stat-num">{{ promptPreviewData.metadata?.char_count?.toLocaleString() }}</span>
            <span class="stat-text">字符</span>
          </div>
          <div class="stat">
            <span class="stat-num">~{{ promptPreviewData.metadata?.token_estimate?.toLocaleString() }}</span>
            <span class="stat-text">Tokens</span>
          </div>
          <div class="stat">
            <span class="stat-num">{{ promptPreviewData.metadata?.included_sections?.length || 0 }}</span>
            <span class="stat-text">模块</span>
          </div>
        </div>
        
        <el-tabs class="prompt-tabs">
          <el-tab-pane label="System Prompt">
            <pre class="prompt-content">{{ promptPreviewData.system }}</pre>
          </el-tab-pane>
          <el-tab-pane label="User Prompt">
            <pre class="prompt-content">{{ promptPreviewData.user }}</pre>
          </el-tab-pane>
        </el-tabs>
      </div>
    </el-dialog>

    <!-- 情节进展对话框 -->
    <el-dialog
      v-model="showProgressDialog"
      title="📝 记录情节进展"
      width="65%"
      top="5vh"
    >
      <!-- AI 辅助区域 -->
      <div class="ai-assist">
        <el-input
          v-model="progressAIHint"
          placeholder="给AI一点提示，如：重点关注角色关系变化"
          clearable
          :disabled="progressAILoading"
        >
          <template #prepend><el-icon><MagicStick /></el-icon></template>
          <template #append>
            <el-button type="primary" :loading="progressAILoading" @click="handleProgressAIGenerate">
              🤖 AI生成
            </el-button>
          </template>
        </el-input>
      </div>

      <el-form :model="progressForm" label-width="100px">
        <el-form-item label="核心事件">
          <el-input v-model="progressForm.core_event" type="textarea" :rows="3" placeholder="本章核心发生了什么（必填）" />
        </el-form-item>
        <el-form-item label="情节线状态">
          <el-input v-model="progressForm.plot_status" type="textarea" :rows="2" placeholder="主线/支线推进情况" />
        </el-form-item>
        <el-form-item label="角色变化">
          <el-input v-model="progressForm.character_changes" type="textarea" :rows="2" placeholder="哪些角色发生了变化" />
        </el-form-item>
        <el-form-item label="伏笔操作">
          <el-input v-model="progressForm.foreshadowing_ops" type="textarea" :rows="2" placeholder="伏笔埋设/推进/回收" />
        </el-form-item>
        <el-form-item label="情绪基调">
          <el-input v-model="progressForm.mood" placeholder="如：紧张压抑/温暖治愈/热血激昂" />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showProgressDialog = false">取消</el-button>
        <el-button type="primary" @click="handleSaveProgress">💾 保存</el-button>
      </template>
    </el-dialog>

    <!-- Prompt 编辑面板 -->
    <PromptEditor
      v-model:visible="showPromptEditor"
      :system-prompt="promptData.system"
      :user-prompt="promptData.user"
      title="📝 章节生成 Prompt"
      @confirm="handlePromptConfirm"
    />

    <!-- 流式输出面板 -->
    <StreamOutput
      ref="streamRef"
      v-model:visible="showStreamOutput"
      :title="pendingStreamType === 'rewrite' ? (rewriteTypeLabel[pendingRewriteRange.type] || 'AI 改写') + ' - 预览中' : '🤖 AI 生成章节'"
      @complete="handleStreamComplete"
      @stop="handleStreamStop"
    />

    <!-- 改写预览确认弹窗 -->
    <el-dialog
      v-model="showRewritePreview"
      :title="(rewriteTypeLabel[rewritePreviewData.type] || 'AI 改写') + ' - 确认替换'"
      width="60%"
      top="8vh"
      :close-on-click-modal="false"
    >
      <div class="rewrite-preview">
        <div class="rewrite-compare">
          <div class="rewrite-original">
            <div class="rewrite-label">📝 原文</div>
            <div class="rewrite-text">{{ rewritePreviewData.original }}</div>
          </div>
        </div>
        <div class="rewrite-edit">
          <div class="rewrite-label">🤖 AI 改写结果（可编辑）</div>
          <el-input
            v-model="rewritePreviewEditable"
            type="textarea"
            :rows="8"
            placeholder="AI 改写结果..."
          />
        </div>
      </div>
      <template #footer>
        <el-button @click="cancelRewrite">❌ 取消</el-button>
        <el-button type="primary" @click="confirmRewrite">✅ 确认替换</el-button>
      </template>
    </el-dialog>

    <!-- 角色详情抽屉 -->
    <el-drawer
      v-model="showCharDrawer"
      :title="selectedChar?.name"
      direction="ltr"
      size="400px"
    >
      <div v-if="selectedChar" class="char-drawer">
        <div class="char-drawer-header">
          <div class="char-drawer-avatar" :style="{ background: `linear-gradient(135deg, ${getRoleColor(selectedChar.role_type)}, ${getRoleColor(selectedChar.role_type)}88)` }">
            {{ selectedChar.name[0] }}
          </div>
          <div class="char-drawer-meta">
            <div class="char-drawer-name">{{ selectedChar.name }}</div>
            <el-tag size="small">{{ selectedChar.role_type === 'main' ? '主角' : selectedChar.role_type === 'supporting' ? '配角' : '次要' }}</el-tag>
          </div>
        </div>
        <div class="char-drawer-field" v-if="selectedChar.age">
          <div class="field-label">年龄</div>
          <div class="field-value">{{ selectedChar.age }}</div>
        </div>
        <div class="char-drawer-field" v-if="selectedChar.identity">
          <div class="field-label">身份</div>
          <div class="field-value">{{ selectedChar.identity }}</div>
        </div>
        <div class="char-drawer-field" v-if="selectedChar.profile">
          <div class="field-label">完整档案</div>
          <div class="field-value profile-content" v-html="renderProfile(selectedChar.profile)"></div>
        </div>
        <el-empty v-if="!selectedChar.age && !selectedChar.identity && !selectedChar.profile" description="暂无详细信息" />
      </div>
    </el-drawer>
  </div>
</template>

<style scoped lang="scss">
// 变量
$primary: #6366f1;
$primary-light: #818cf8;
$bg: #f8fafc;
$surface: #ffffff;
$border: #e2e8f0;
$text: #1e293b;
$text-secondary: #64748b;
$text-muted: #94a3b8;
$shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
$shadow-lg: 0 10px 25px rgba(0, 0, 0, 0.1);
$radius: 8px;
$radius-lg: 12px;

.editor-page {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: $bg;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  
  &.is-fullscreen {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 9999;
    
    .editor-header,
    .toolbar {
      display: none;
    }
    
    .editor-body {
      height: 100vh;
    }
  }
}

// 顶部导航栏
.editor-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  height: 56px;
  background: $surface;
  border-bottom: 1px solid $border;
  
  .header-left {
    display: flex;
    align-items: center;
    gap: 16px;
  }
  
  .header-center {
    display: flex;
    align-items: center;
    gap: 12px;
    flex: 1;
    justify-content: center;
  }
  
  .header-right {
    display: flex;
    align-items: center;
    gap: 16px;
  }
}

.btn-back {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 12px;
  background: transparent;
  border: 1px solid $border;
  border-radius: $radius;
  color: $text-secondary;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
  
  &:hover {
    background: $bg;
    color: $text;
    border-color: $text-muted;
  }
}

.breadcrumb {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  
  .project-name {
    color: $text-secondary;
  }
  
  .separator {
    color: $text-muted;
  }
  
  .chapter-name {
    color: $text;
    font-weight: 500;
  }
}

.title-input {
  width: 300px;
  padding: 8px 12px;
  font-size: 16px;
  font-weight: 500;
  color: $text;
  background: transparent;
  border: 1px solid transparent;
  border-radius: $radius;
  text-align: center;
  transition: all 0.2s;
  
  &:hover {
    background: $bg;
  }
  
  &:focus {
    outline: none;
    background: $surface;
    border-color: $primary;
    box-shadow: 0 0 0 3px rgba($primary, 0.1);
  }
  
  &::placeholder {
    color: $text-muted;
  }
}

.status-badge {
  padding: 4px 10px;
  font-size: 12px;
  font-weight: 500;
  border-radius: 20px;
  
  &.draft {
    background: #fef3c7;
    color: #92400e;
  }
  
  &.completed {
    background: #d1fae5;
    color: #065f46;
  }
}

.stats {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  
  .stat-item {
    display: flex;
    align-items: baseline;
    gap: 4px;
  }
  
  .stat-value {
    font-weight: 600;
    color: $text;
  }
  
  .stat-label {
    color: $text-muted;
  }
  
  .stat-divider {
    color: $border;
  }
}

.save-status {
  font-size: 12px;
  padding: 4px 10px;
  border-radius: 12px;
  white-space: nowrap;

  &.saved { color: #52c41a; background: #f6ffed; }
  &.saving { color: #faad14; background: #fffbe6; }
  &.unsaved { color: #ff4d4f; background: #fff2f0; }
  &.idle { color: #bbb; }
}

.btn-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  background: $primary;
  color: white;
  border: none;
  border-radius: $radius;
  cursor: pointer;
  transition: all 0.2s;
  
  &:hover {
    background: $primary-light;
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba($primary, 0.4);
  }
}

// 工具栏
.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 20px;
  background: $surface;
  border-bottom: 1px solid $border;
  
  .toolbar-left,
  .toolbar-right {
    display: flex;
    align-items: center;
    gap: 8px;
  }
}

.tool-group {
  display: flex;
  align-items: center;
  gap: 4px;
}

.tool-divider {
  width: 1px;
  height: 24px;
  background: $border;
  margin: 0 8px;
}

.tool-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  background: transparent;
  border: 1px solid $border;
  border-radius: $radius;
  color: $text-secondary;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.2s;
  
  &:hover:not(:disabled) {
    background: $bg;
    color: $text;
    border-color: $text-muted;
  }
  
  &:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
  
  &.primary {
    background: $primary;
    color: white;
    border-color: $primary;
    
    &:hover:not(:disabled) {
      background: $primary-light;
      border-color: $primary-light;
      color: white;
    }
  }
  
  &.toggle {
    &.active {
      background: rgba($primary, 0.1);
      color: $primary;
      border-color: rgba($primary, 0.3);
    }
  }
  
  .arrow {
    font-size: 12px;
  }
}

.dropdown-icon {
  margin-right: 8px;
}

.create-hint {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  font-size: 13px;
  color: $text-muted;
  background: $bg;
  border-radius: $radius;
  border: 1px dashed $border;
}

// 主内容区
.editor-body {
  flex: 1;
  display: flex;
  overflow: hidden;
}

// 侧边栏
.sidebar {
  width: 0;
  background: $surface;
  border-right: 1px solid $border;
  overflow: hidden;
  transition: width 0.3s ease;
  
  &.open {
    width: 300px;
  }
  
  .sidebar-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 16px 20px;
    border-bottom: 1px solid $border;
    
    h3 {
      margin: 0;
      font-size: 15px;
      font-weight: 600;
      color: $text;
    }
    
    .btn-close {
      display: flex;
      align-items: center;
      justify-content: center;
      width: 28px;
      height: 28px;
      background: transparent;
      border: none;
      border-radius: $radius;
      color: $text-muted;
      cursor: pointer;
      
      &:hover {
        background: $bg;
        color: $text;
      }
    }
  }
  
  .sidebar-content {
    height: calc(100% - 57px);
    overflow-y: auto;
    padding: 16px;
  }
}

.section {
  margin-bottom: 24px;
  
  .section-title {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 12px;
    font-size: 13px;
    font-weight: 600;
    color: $text-secondary;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    
    .icon {
      font-size: 16px;
    }
  }
}

.character-cards {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.character-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  background: $bg;
  border-radius: $radius;
  transition: all 0.2s;
  
  &:hover {
    background: rgba($primary, 0.05);
    transform: translateX(4px);
  }
  
  .char-avatar {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    color: white;
    font-weight: 600;
    font-size: 14px;
  }
  
  .char-info {
    .char-name {
      font-size: 14px;
      font-weight: 500;
      color: $text;
    }
    
    .char-role {
      font-size: 12px;
      color: $text-muted;
      margin-top: 2px;
    }
  }
}

.foreshadowing-cards {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.plot-progress-cards {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.pp-card {
  padding: 10px 12px;
  background: #f0f5ff;
  border-radius: 8px;
  border-left: 3px solid #597ef7;

  .pp-chapter {
    font-size: 12px;
    font-weight: 600;
    color: #597ef7;
    margin-bottom: 4px;
  }
  .pp-event {
    font-size: 12px;
    color: #333;
    line-height: 1.5;
  }
  .pp-mood {
    font-size: 11px;
    color: #999;
    margin-top: 4px;
  }
}

.foreshadowing-card {
  padding: 12px;
  background: $bg;
  border-radius: $radius;
  border-left: 3px solid $primary;
  
  &.resolved {
    border-left-color: #10b981;
    opacity: 0.7;
  }
  
  &.abandoned {
    border-left-color: #ef4444;
    opacity: 0.5;
  }
  
  .fs-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 6px;
  }
  
  .fs-code {
    font-size: 12px;
    font-weight: 600;
    color: $primary;
  }
  
  .fs-status {
    font-size: 11px;
    color: $text-muted;
  }
  
  .fs-desc {
    font-size: 13px;
    color: $text-secondary;
    line-height: 1.5;
  }
}

.notes-content {
  margin-top: 8px;
}

.empty-hint-sm {
  text-align: center;
  color: #ccc;
  font-size: 13px;
  padding: 16px 0;
}

.blueprint-textarea {
  background: #f0f5ff !important;
  border-color: #d6e4ff !important;
}

.notes-textarea {
  width: 100%;
  border: 1px solid #e8e8e8;
  border-radius: 8px;
  padding: 10px 12px;
  font-size: 13px;
  line-height: 1.6;
  resize: vertical;
  font-family: inherit;
  color: #555;
  background: #fffbe6;
  transition: border-color 0.2s;

  &:focus {
    outline: none;
    border-color: #667eea;
    box-shadow: 0 0 0 2px rgba(102,126,234,0.1);
  }
}

.btn-clear-note {
  margin-left: auto;
  font-size: 11px;
  color: #999;
  background: none;
  border: none;
  cursor: pointer;
  padding: 2px 6px;
  border-radius: 4px;
  &:hover { background: #fff0f0; color: #ff4d4f; }
}

// 编辑器主区域
.editor-main {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  position: relative;
}

.selection-toolbar {
  display: flex;
  gap: 4px;
  background: #1a1a2e;
  border-radius: 8px;
  padding: 6px 10px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.3);

  button {
    background: none;
    border: none;
    color: #fff;
    font-size: 13px;
    padding: 6px 12px;
    border-radius: 6px;
    cursor: pointer;
    white-space: nowrap;
    transition: background 0.15s;

    &:hover { background: rgba(255,255,255,0.15); }
    &:disabled { opacity: 0.5; cursor: not-allowed; }
  }
}

.fade-enter-active, .fade-leave-active { transition: opacity 0.2s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

.ref-panel {
  border-bottom: 1px solid #e8e8e8;
  background: #fafbfc;
  flex-shrink: 0;

  .ref-panel-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 8px 16px;
    font-size: 13px;
    font-weight: 600;
    color: #666;
    border-bottom: 1px solid #f0f0f0;
    cursor: pointer;

    &:hover { background: #f0f2f5; }
  }

  .ref-panel-body {
    padding: 10px 16px;
    max-height: 200px;
    overflow-y: auto;
  }

  .ref-section {
    margin-bottom: 10px;
    &:last-child { margin-bottom: 0; }
  }

  .ref-label {
    font-size: 12px;
    font-weight: 600;
    color: #999;
    margin-bottom: 4px;
  }

  .ref-text {
    font-size: 13px;
    color: #555;
    line-height: 1.7;
    white-space: pre-wrap;
    background: #fff;
    padding: 8px 12px;
    border-radius: 6px;
    border: 1px solid #f0f0f0;
  }

  .btn-close-sm {
    background: none;
    border: none;
    cursor: pointer;
    color: #999;
    padding: 2px;
    &:hover { color: #333; }
  }
}

.editor-wrapper {
  height: 100%;
  overflow-y: auto;
  padding: 40px;
  background: $bg;
}

.editor-inner {
  position: relative;
  max-width: 800px;
  margin: 0 auto;
  background: $surface;
  border-radius: $radius-lg;
  box-shadow: $shadow;
  padding: 40px;
  min-height: calc(100vh - 200px);
}

.editor-textarea {
  width: 100%;
  min-height: 600px;
  padding: 0;
  font-size: 16px;
  line-height: 2;
  color: $text;
  background: transparent;
  border: none;
  resize: none;
  font-family: 'Noto Serif SC', 'Source Han Serif SC', 'Songti SC', Georgia, serif;
  
  &:focus {
    outline: none;
  }
  
  &::placeholder {
    color: $text-muted;
    font-style: italic;
  }
}

// 预览模式
.preview-wrapper {
  height: 100%;
  overflow-y: auto;
  padding: 40px;
  background: $bg;
}

.preview-content {
  max-width: 800px;
  margin: 0 auto;
  background: $surface;
  border-radius: $radius-lg;
  box-shadow: $shadow;
  padding: 60px;
  min-height: calc(100vh - 200px);
}

.preview-title {
  text-align: center;
  font-size: 28px;
  font-weight: 700;
  color: $text;
  margin-bottom: 40px;
  padding-bottom: 20px;
  border-bottom: 2px solid $border;
}

.preview-text {
  font-size: 17px;
  line-height: 2;
  color: $text;
  font-family: 'Noto Serif SC', 'Source Han Serif SC', 'Songti SC', Georgia, serif;

  // Markdown 渲染样式
  :deep(h1), :deep(h2), :deep(h3) {
    font-weight: 700;
    margin: 1.5em 0 0.5em;
    color: #1a1a2e;
  }
  :deep(h1) { font-size: 24px; border-bottom: 2px solid #eee; padding-bottom: 8px; }
  :deep(h2) { font-size: 20px; }
  :deep(h3) { font-size: 17px; }

  :deep(p) {
    margin: 0.8em 0;
    text-indent: 2em;
  }

  :deep(blockquote) {
    border-left: 4px solid #667eea;
    padding: 8px 16px;
    margin: 1em 0;
    background: #f8f9ff;
    color: #555;
    font-style: italic;
  }

  :deep(code) {
    background: #f5f5f5;
    padding: 2px 6px;
    border-radius: 4px;
    font-size: 14px;
    color: #e6a23c;
  }

  :deep(pre) {
    background: #1e1e2e;
    color: #cdd6f4;
    padding: 16px;
    border-radius: 8px;
    overflow-x: auto;
    margin: 1em 0;
    code { background: none; color: inherit; padding: 0; }
  }

  :deep(hr) {
    border: none;
    border-top: 1px solid #ddd;
    margin: 2em 0;
  }

  :deep(ul), :deep(ol) {
    padding-left: 2em;
    margin: 0.5em 0;
  }

  :deep(strong) { font-weight: 700; color: #1a1a2e; }
  :deep(em) { font-style: italic; }
}

// 生成状态提示
.generating-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  backdrop-filter: blur(4px);
}

.generating-card {
  background: $surface;
  border-radius: $radius-lg;
  padding: 40px 60px;
  text-align: center;
  box-shadow: $shadow-lg;
  
  .loading-spinner {
    width: 48px;
    height: 48px;
    border: 3px solid $border;
    border-top-color: $primary;
    border-radius: 50%;
    margin: 0 auto 20px;
    animation: spin 1s linear infinite;
  }
  
  .generating-text {
    font-size: 18px;
    font-weight: 600;
    color: $text;
    margin-bottom: 8px;
  }
  
  .generating-hint {
    font-size: 14px;
    color: $text-muted;
  }
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

// Prompt预览对话框
.prompt-dialog {
  .prompt-stats {
    display: flex;
    gap: 40px;
    padding: 20px 0;
    margin-bottom: 20px;
    border-bottom: 1px solid $border;
    
    .stat {
      display: flex;
      flex-direction: column;
      
      .stat-num {
        font-size: 24px;
        font-weight: 700;
        color: $primary;
      }
      
      .stat-text {
        font-size: 13px;
        color: $text-muted;
      }
    }
  }
  
  .prompt-tabs {
    :deep(.el-tabs__header) {
      margin-bottom: 16px;
    }
  }
  
  .prompt-content {
    background: #1e293b;
    color: #e2e8f0;
    padding: 20px;
    border-radius: $radius;
    font-family: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace;
    font-size: 13px;
    line-height: 1.6;
    white-space: pre-wrap;
    word-wrap: break-word;
    max-height: 500px;
    overflow-y: auto;
  }
}

// 下拉菜单样式优化
:deep(.el-dropdown-menu) {
  padding: 8px;
  border-radius: $radius;
  box-shadow: $shadow-lg;
  
  .el-dropdown-menu__item {
    padding: 10px 16px;
    border-radius: 6px;
    font-size: 14px;
    
    &:hover {
      background: rgba($primary, 0.1);
      color: $primary;
    }
  }
}

.ai-assist {
  margin-bottom: 20px;
  padding: 16px;
  background: linear-gradient(135deg, #f5f3ff 0%, #ede9fe 100%);
  border-radius: 8px;
  border: 1px solid #ddd6fe;
}

.rewrite-preview {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.rewrite-compare {
  background: #fff7f7;
  border: 1px solid #fee2e2;
  border-radius: 8px;
  padding: 16px;
}

.rewrite-original {
  .rewrite-text {
    font-size: 14px;
    line-height: 1.8;
    color: #666;
    max-height: 200px;
    overflow-y: auto;
    white-space: pre-wrap;
    word-break: break-word;
  }
}

.rewrite-edit {
  .el-textarea {
    font-size: 15px;
    line-height: 1.8;
  }
}

.rewrite-label {
  font-size: 13px;
  font-weight: 600;
  color: #6366f1;
  margin-bottom: 10px;
}

.char-drawer {
  padding: 0 4px;
}

.char-drawer-header {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 1px solid #f0f0f0;
}

.char-drawer-avatar {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  font-weight: 700;
  color: #fff;
}

.char-drawer-meta {
  .char-drawer-name {
    font-size: 20px;
    font-weight: 700;
    color: #1a1a2e;
    margin-bottom: 4px;
  }
}

.char-drawer-field {
  margin-bottom: 16px;

  .field-label {
    font-size: 12px;
    font-weight: 600;
    color: #999;
    margin-bottom: 6px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }

  .field-value {
    font-size: 14px;
    line-height: 1.8;
    color: #333;
  }

  .profile-content {
    :deep(p) { margin: 0.5em 0; }
    :deep(h1), :deep(h2), :deep(h3) { margin: 1em 0 0.3em; font-weight: 600; }
    :deep(ul), :deep(ol) { padding-left: 1.5em; }
    :deep(blockquote) {
      border-left: 3px solid #667eea;
      padding: 4px 12px;
      margin: 0.5em 0;
      background: #f8f9ff;
      color: #666;
    }
    :deep(code) {
      background: #f5f5f5;
      padding: 1px 4px;
      border-radius: 3px;
      font-size: 13px;
    }
  }
}
</style>
