<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/client'
import { plotProgressApi, foreshadowingApi, volumeSummaryApi, chapterApi, aiApi, aiStream } from '@/api'
import PromptEditor from '@/components/ai/PromptEditor.vue'
import StreamOutput from '@/components/ai/StreamOutput.vue'
import type { StreamCallbacks } from '@/api'
import type { PlotProgress, Foreshadowing, VolumeSummary, Chapter } from '@/api'

const route = useRoute()
const router = useRouter()
const projectId = Number(route.params.id)

const activeTab = ref('plot')
const project = ref<any>(null)
const chapters = ref<Chapter[]>([])
const characters = ref<any[]>([])

// 情节进展
const plotProgressList = ref<PlotProgress[]>([])
const showPlotDialog = ref(false)
const plotForm = ref<Partial<PlotProgress>>({})
const editingPlot = ref<PlotProgress | null>(null)
const plotAIHint = ref('')

// 伏笔
const foreshadowingList = ref<Foreshadowing[]>([])
const showForshadowDialog = ref(false)
const forshadowForm = ref<Partial<Foreshadowing>>({})
const forshadowFilter = ref({ status: '', plot_line: '' })
const aiLoading = ref(false)
const aiHint = ref('')
const showPromptEditor = ref(false)
const showStreamOutput = ref(false)
const promptData = ref({ system: '', user: '' })
const streamRef = ref<InstanceType<typeof StreamOutput> | null>(null)
let streamController: AbortController | null = null
let pendingStreamType = ''

// 卷级摘要
const volumeSummaryList = ref<VolumeSummary[]>([])
const showVolumeDialog = ref(false)
const volumeForm = ref<Partial<VolumeSummary>>({})
const volumeSelectedChapters = ref<number[]>([])
const volumeAIHint = ref('')

// 伏笔类型
const forshadowTypes = [
  { value: '线索', label: '线索' },
  { value: '暗示', label: '暗示' },
  { value: '铺垫', label: '铺垫' },
  { value: '悬念', label: '悬念' },
  { value: '氛围', label: '氛围' }
]

// 伏笔状态
const forshadowStatuses = [
  { value: 'planned', label: '计划中' },
  { value: 'setup', label: '已埋设' },
  { value: 'recycled', label: '已回收' },
  { value: 'abandoned', label: '已放弃' }
]

// 情节线
const plotLines = [
  { value: '主线', label: '主线' },
  { value: '支线A', label: '支线A' },
  { value: '支线B', label: '支线B' },
  { value: '支线C', label: '支线C' }
]

// 加载章节列表
const loadChapters = async () => {
  try {
    chapters.value = await chapterApi.list(projectId)
  } catch (error) {
    console.error('加载章节失败:', error)
  }
}

// ==================== 情节进展 ====================
const loadPlotProgress = async () => {
  try {
    plotProgressList.value = await plotProgressApi.list(projectId)
  } catch (error) {
    ElMessage.error(error?.message || '加载情节进展失败')
  }
}

const openPlotDialog = (item?: PlotProgress) => {
  if (item) {
    editingPlot.value = item
    plotForm.value = { ...item }
  } else {
    editingPlot.value = null
    plotForm.value = {
      chapter_id: undefined,
      core_event: '',
      plot_status: '',
      character_changes: '',
      foreshadowing_ops: '',
      mood: ''
    }
  }
  plotAIHint.value = ''
  showPlotDialog.value = true
}

const handleSavePlot = async () => {
  if (!plotForm.value.chapter_id) {
    ElMessage.warning('请选择章节')
    return
  }

  try {
    if (editingPlot.value) {
      await plotProgressApi.update(editingPlot.value.id, plotForm.value)
      ElMessage.success('更新成功')
    } else {
      await plotProgressApi.create(projectId, plotForm.value)
      ElMessage.success('创建成功')
    }
    showPlotDialog.value = false
    loadPlotProgress()
  } catch (error: any) {
    ElMessage.error(error?.message || '保存失败')
  }
}

const handleDeletePlot = async (item: PlotProgress) => {
  try {
    await ElMessageBox.confirm(`确定删除第${chapters.value.find((c: any) => c.id === item.chapter_id)?.chapter_number || '?'}章的情节进展？`, '确认删除', { type: 'warning' })
    await plotProgressApi.delete(item.id)
    ElMessage.success('已删除')
    loadPlotProgress()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error?.message || '删除失败')
  }
}

// AI 生成情节进展（流式）
const handlePlotAIGenerate = async () => {
  if (!plotForm.value.chapter_id) {
    ElMessage.warning('请先选择章节')
    return
  }

  try {
    ElMessage.info('正在组装上下文...')
    const res = await api.post('/ai/suggest', {
      project_id: projectId,
      suggest_type: 'plot_progress',
      chapter_id: plotForm.value.chapter_id,
      hint: plotAIHint.value || undefined,
      preview_only: true,
    })

    if (res.success && res.prompt) {
      promptData.value = { system: res.prompt.system, user: res.prompt.user }
      pendingStreamType = 'plot_progress'
      showPlotDialog.value = false
      showPromptEditor.value = true
    }
  } catch (error: any) {
    ElMessage.error(error?.message || '组装Prompt失败')
  }
}

// ==================== 伏笔 ====================
const loadForeshadowing = async () => {
  try {
    const params: any = {}
    if (forshadowFilter.value.status) params.status = forshadowFilter.value.status
    if (forshadowFilter.value.plot_line) params.plot_line = forshadowFilter.value.plot_line
    foreshadowingList.value = await foreshadowingApi.list(projectId, params)
  } catch (error) {
    ElMessage.error(error?.message || '加载伏笔失败')
  }
}

const openForshadowDialog = () => {
  forshadowForm.value = {
    code: `F${String(foreshadowingList.value.length + 1).padStart(2, '0')}`,
    description: '',
    foreshadowing_type: '线索',
    plot_line: '主线',
    expected_recycle: '',
    related_characters: '',
    notes: ''
  }
  showForshadowDialog.value = true
}

// AI 流式生成伏笔
const handleAISuggestForeshadowingStream = async () => {
  const hint = aiHint.value ? `\n用户要求：${aiHint.value}` : ''
  const chars = characters.value.map((c: any) => `- ${c.name}（${c.role_type}，${c.identity || '未知'}）`).join('\n') || '暂无'
  const existing = foreshadowingList.value.map((f: any) => `- ${f.code}: ${f.description}`).join('\n') || '暂无'

  promptData.value = {
    system: '你是一位专业的小说伏笔设计师。请根据小说信息设计伏笔。严格按JSON格式返回。',
    user: `小说：《${project.value?.name || ''}》 类型：${project.value?.genre || '未设置'}
简介：${project.value?.description || '暂无'}

已有角色：
${chars}

已有伏笔：
${existing}
${hint}

请设计一条新伏笔，严格按以下JSON格式返回：
{"code":"F04","description":"伏笔描述","foreshadowing_type":"悬念/暗示/铺垫/线索/氛围","plot_line":"主线/支线名","expected_recycle":"预计回收章节和方式","related_characters":"关联角色","notes":"写作注意事项"}

要求：编码不重复，与已有角色和世界观关联，回收方式具体。`,
  }
  showPromptEditor.value = true
}

const handlePromptConfirm = (data: { system: string; user: string }) => {
  showPromptEditor.value = false
  showStreamOutput.value = true
  setTimeout(() => {
    streamRef.value?.startStreaming()
    streamController = aiStream({
      messages: [{ role: 'system', content: data.system }, { role: 'user', content: data.user }],
      temperature: 0.6,
      max_tokens: 3000,
    }, {
      onThinking: (text) => streamRef.value?.appendThinking(text),
      onContent: (text) => streamRef.value?.appendContent(text),
      onDone: () => streamRef.value?.setDone(),
      onError: (msg) => streamRef.value?.setError(msg),
    })
  }, 100)
}

const handleStreamComplete = (content: string) => {
  showStreamOutput.value = false
  try {
    let jsonStr = content.trim()
    // 1. 尝试提取 ```json ... ``` 代码块（贪婪匹配）
    const codeBlockMatch = jsonStr.match(/```(?:json)?\s*([\s\S]*?)\s*```/)
    if (codeBlockMatch) jsonStr = codeBlockMatch[1].trim()
    // 2. 如果还不是合法 JSON，找第一个 { 到最后一个 }
    if (!jsonStr.startsWith('{')) {
      const firstBrace = jsonStr.indexOf('{')
      const lastBrace = jsonStr.lastIndexOf('}')
      if (firstBrace !== -1 && lastBrace > firstBrace) {
        jsonStr = jsonStr.substring(firstBrace, lastBrace + 1)
      }
    }
    const data = JSON.parse(jsonStr)

    if (pendingStreamType === 'volume_summary') {
      volumeForm.value.title = String(data.title || volumeForm.value.title)
      volumeForm.value.summary = typeof data.summary === 'object' ? JSON.stringify(data.summary) : String(data.summary || volumeForm.value.summary)
      ElMessage.success('AI已生成卷级摘要，请审核后保存')
      showVolumeDialog.value = true
    } else if (pendingStreamType === 'plot_progress') {
      plotForm.value.core_event = String(data.core_event || plotForm.value.core_event)
      plotForm.value.plot_status = typeof data.plot_status === 'object' ? JSON.stringify(data.plot_status) : String(data.plot_status || plotForm.value.plot_status)
      plotForm.value.character_changes = typeof data.character_changes === 'object' ? JSON.stringify(data.character_changes) : String(data.character_changes || plotForm.value.character_changes)
      plotForm.value.foreshadowing_ops = typeof data.foreshadowing_ops === 'object' ? JSON.stringify(data.foreshadowing_ops) : String(data.foreshadowing_ops || plotForm.value.foreshadowing_ops)
      plotForm.value.mood = String(data.mood || plotForm.value.mood)
      ElMessage.success('AI已生成情节进展，请审核后保存')
      showPlotDialog.value = true
    } else {
      forshadowForm.value.code = String(data.code || forshadowForm.value.code)
      forshadowForm.value.description = String(data.description || forshadowForm.value.description)
      forshadowForm.value.foreshadowing_type = String(data.foreshadowing_type || forshadowForm.value.foreshadowing_type)
      forshadowForm.value.plot_line = String(data.plot_line || forshadowForm.value.plot_line)
      forshadowForm.value.expected_recycle = String(data.expected_recycle || forshadowForm.value.expected_recycle)
      // related_characters 可能是数组，统一转字符串
      const rc = data.related_characters
      forshadowForm.value.related_characters = Array.isArray(rc) ? rc.join('、') : String(rc || forshadowForm.value.related_characters)
      forshadowForm.value.notes = String(data.notes || forshadowForm.value.notes)
      ElMessage.success('AI已生成伏笔，可手动调整后保存')
    }
  } catch {
    if (pendingStreamType === 'volume_summary') {
      volumeForm.value.summary = content
      showVolumeDialog.value = true
      ElMessage.warning('AI返回格式异常，已填入摘要，请手动调整')
    } else if (pendingStreamType === 'plot_progress') {
      plotForm.value.core_event = content
      showPlotDialog.value = true
      ElMessage.warning('AI返回格式异常，已填入核心事件，请手动调整')
    } else {
      forshadowForm.value.description = content
      ElMessage.warning('AI返回内容格式异常，已填入描述，请手动调整')
    }
  }
}

const handleStreamStop = () => streamController?.abort()

const handleSaveForshadow = async () => {
  if (!forshadowForm.value.code?.trim()) {
    ElMessage.warning('请输入伏笔编码')
    return
  }
  
  try {
    await foreshadowingApi.create(projectId, forshadowForm.value)
    ElMessage.success('创建成功')
    showForshadowDialog.value = false
    loadForeshadowing()
  } catch (error) {
    ElMessage.error(error?.message || '创建失败')
  }
}

const handleDeleteForshadow = async (item: Foreshadowing) => {
  try {
    await ElMessageBox.confirm(`确定删除伏笔 ${item.code}？`, '确认', { type: 'warning' })
    await foreshadowingApi.delete(item.id)
    ElMessage.success('已删除')
    loadForeshadowing()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error?.message || '删除失败')
  }
}

const getStatusLabel = (status: string) => {
  return forshadowStatuses.find(s => s.value === status)?.label || status
}

const getStatusType = (status: string) => {
  switch (status) {
    case 'planned': return 'info'
    case 'setup': return 'warning'
    case 'recycled': return 'success'
    case 'abandoned': return 'danger'
    default: return ''
  }
}

// ==================== 卷级摘要 ====================
const loadVolumeSummaries = async () => {
  try {
    volumeSummaryList.value = await volumeSummaryApi.list(projectId)
  } catch (error) {
    ElMessage.error(error?.message || '加载卷级摘要失败')
  }
}

const openVolumeDialog = () => {
  volumeForm.value = {
    volume_number: volumeSummaryList.value.length + 1,
    title: '',
    chapter_range: '',
    total_word_count: 0,
    summary: ''
  }
  volumeSelectedChapters.value = []
  volumeAIHint.value = ''
  showVolumeDialog.value = true
}

// 章节选择变化时自动计算范围和字数
const onVolumeChaptersChange = (ids: number[]) => {
  volumeSelectedChapters.value = ids
  const selected = chapters.value
    .filter((c: any) => ids.includes(c.id))
    .sort((a: any, b: any) => a.chapter_number - b.chapter_number)
  if (selected.length > 0) {
    const first = selected[0].chapter_number
    const last = selected[selected.length - 1].chapter_number
    volumeForm.value.chapter_range = `第${first}章-第${last}章`
    volumeForm.value.total_word_count = selected.reduce((sum: number, c: any) => sum + (c.word_count || 0), 0)
  } else {
    volumeForm.value.chapter_range = ''
    volumeForm.value.total_word_count = 0
  }
}

// AI 生成卷级摘要：先从后端获取完整 prompt（含章节内容+情节进展）
const handleVolumeAIGenerate = async () => {
  if (volumeSelectedChapters.value.length === 0) {
    ElMessage.warning('请先选择章节')
    return
  }

  try {
    ElMessage.info('正在组装上下文...')
    const res = await api.post('/ai/suggest', {
      project_id: projectId,
      suggest_type: 'volume_summary',
      chapter_ids: volumeSelectedChapters.value,
      volume_title: volumeForm.value.title || undefined,
      hint: volumeAIHint.value || String(volumeForm.value.volume_number || 1),
      preview_only: true,
    })

    if (res.success && res.prompt) {
      promptData.value = {
        system: res.prompt.system,
        user: res.prompt.user,
      }
      pendingStreamType = 'volume_summary'
      showVolumeDialog.value = false
      showPromptEditor.value = true
    } else {
      ElMessage.error('获取Prompt失败')
    }
  } catch (error: any) {
    ElMessage.error(error?.message || '组装Prompt失败')
  }
}

const handleSaveVolume = async () => {
  if (!volumeForm.value.title?.trim()) {
    ElMessage.warning('请输入卷标题')
    return
  }
  
  try {
    await volumeSummaryApi.create(projectId, volumeForm.value)
    ElMessage.success('创建成功')
    showVolumeDialog.value = false
    loadVolumeSummaries()
  } catch (error) {
    ElMessage.error(error?.message || '创建失败')
  }
}

const handleDeleteVolume = async (item: VolumeSummary) => {
  try {
    await ElMessageBox.confirm(`确定删除第${item.volume_number}卷？`, '确认', { type: 'warning' })
    await volumeSummaryApi.delete(item.id)
    ElMessage.success('已删除')
    loadVolumeSummaries()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error?.message || '删除失败')
  }
}

// 返回小说
const goBack = () => {
  router.push(`/projects/${projectId}`)
}

const loadProject = async () => {
  try {
    const [p, c] = await Promise.all([
      api.get(`/projects/${projectId}`),
      api.get(`/projects/${projectId}/characters`),
    ])
    project.value = p
    characters.value = c
  } catch (e) { console.error(e) }
}

onMounted(() => {
  loadProject()
  loadChapters()
  loadPlotProgress()
  loadForeshadowing()
  loadVolumeSummaries()
})
</script>

<template>
  <div class="indices-page">
    <div class="page-header">
      <div class="header-left">
        <el-button @click="goBack">
          <el-icon><ArrowLeft /></el-icon>
          返回小说
        </el-button>
        <h2>索引管理</h2>
      </div>
    </div>
    
    <el-tabs v-model="activeTab" class="indices-tabs">
      <!-- 情节进展 -->
      <el-tab-pane label="情节进展" name="plot">
        <div class="tab-header">
          <span>记录每章的核心事件和情节状态</span>
          <el-button type="primary" size="small" @click="openPlotDialog()">
            <el-icon><Plus /></el-icon>
            添加记录
          </el-button>
        </div>
        
        <el-table :data="plotProgressList" stripe>
          <el-table-column label="章节" width="100">
            <template #default="{ row }">
              {{ chapters.find(c => c.id === row.chapter_id)?.chapter_number || '-' }}章
            </template>
          </el-table-column>
          <el-table-column prop="core_event" label="核心事件" min-width="200" show-overflow-tooltip />
          <el-table-column prop="mood" label="情绪基调" width="120" />
          <el-table-column prop="plot_status" label="情节状态" min-width="150" show-overflow-tooltip />
          <el-table-column label="操作" width="140">
            <template #default="{ row }">
              <el-button type="primary" text size="small" @click="openPlotDialog(row)">编辑</el-button>
              <el-button type="danger" text size="small" @click="handleDeletePlot(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
      
      <!-- 伏笔追踪 -->
      <el-tab-pane label="伏笔追踪" name="foreshadowing">
        <div class="tab-header">
          <div class="filter-area">
            <el-select v-model="forshadowFilter.status" placeholder="状态筛选" clearable size="small" @change="loadForeshadowing">
              <el-option v-for="s in forshadowStatuses" :key="s.value" :label="s.label" :value="s.value" />
            </el-select>
            <el-select v-model="forshadowFilter.plot_line" placeholder="情节线" clearable size="small" @change="loadForeshadowing">
              <el-option v-for="l in plotLines" :key="l.value" :label="l.label" :value="l.value" />
            </el-select>
          </div>
          <el-button type="primary" size="small" @click="openForshadowDialog">
            <el-icon><Plus /></el-icon>
            添加伏笔
          </el-button>
        </div>
        
        <el-table :data="foreshadowingList" stripe>
          <el-table-column prop="code" label="编码" width="80" />
          <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
          <el-table-column prop="foreshadowing_type" label="类型" width="80" />
          <el-table-column prop="plot_line" label="情节线" width="100" />
          <el-table-column prop="expected_recycle" label="预计回收" width="120" show-overflow-tooltip />
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="getStatusType(row.status)" size="small">
                {{ getStatusLabel(row.status) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="100">
            <template #default="{ row }">
              <el-button type="danger" text size="small" @click="handleDeleteForshadow(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
      
      <!-- 卷级摘要 -->
      <el-tab-pane label="卷级摘要" name="volume">
        <div class="tab-header">
          <span>每卷结束后生成的摘要，用于跨卷衔接</span>
          <el-button type="primary" size="small" @click="openVolumeDialog">
            <el-icon><Plus /></el-icon>
            添加摘要
          </el-button>
        </div>
        
        <div class="volume-list">
          <el-card v-for="vol in volumeSummaryList" :key="vol.id" class="volume-card">
            <template #header>
              <div class="volume-header">
                <div>
                  <strong>第{{ vol.volume_number }}卷</strong>
                  <span v-if="vol.title" style="margin-left: 10px">{{ vol.title }}</span>
                </div>
                <div>
                  <el-tag size="small">{{ vol.chapter_range || '未设置' }}</el-tag>
                  <el-tag size="small" type="info" style="margin-left: 5px">{{ vol.total_word_count }}字</el-tag>
                  <el-button type="danger" text size="small" @click="handleDeleteVolume(vol)" style="margin-left: 10px">删除</el-button>
                </div>
              </div>
            </template>
            <div class="volume-summary">
              {{ vol.summary || '暂无摘要' }}
            </div>
          </el-card>
          
          <el-empty v-if="volumeSummaryList.length === 0" description="暂无卷级摘要" />
        </div>
      </el-tab-pane>
    </el-tabs>
    
    <!-- 情节进展对话框 -->
    <el-dialog v-model="showPlotDialog" :title="editingPlot ? '编辑情节进展' : '添加情节进展'" width="65%" top="3vh">
      <!-- AI 辅助区域 -->
      <div class="ai-assist">
        <el-input
          v-model="plotAIHint"
          placeholder="给AI一点提示，如：重点关注角色心理变化"
          clearable
        >
          <template #prepend><el-icon><MagicStick /></el-icon></template>
          <template #append>
            <el-button type="primary" @click="handlePlotAIGenerate">
              🤖 AI生成
            </el-button>
          </template>
        </el-input>
      </div>

      <el-form :model="plotForm" label-width="100px">
        <el-form-item label="章节" required>
          <el-select v-model="plotForm.chapter_id" placeholder="选择章节" style="width: 100%" :disabled="editingPlot !== null">
            <el-option
              v-for="ch in chapters"
              :key="ch.id"
              :label="`第${ch.chapter_number}章 ${ch.title || ''}`"
              :value="ch.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="核心事件">
          <el-input v-model="plotForm.core_event" type="textarea" :rows="3" placeholder="本章的核心事件" />
        </el-form-item>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="情绪基调">
              <el-input v-model="plotForm.mood" placeholder="如：紧张、温馨、悬疑" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="情节状态">
              <el-input v-model="plotForm.plot_status" placeholder="各情节线的状态" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="角色变化">
          <el-input v-model="plotForm.character_changes" type="textarea" :rows="2" placeholder="角色状态变化" />
        </el-form-item>
        <el-form-item label="伏笔操作">
          <el-input v-model="plotForm.foreshadowing_ops" type="textarea" :rows="2" placeholder="伏笔的埋设/回收" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showPlotDialog = false">取消</el-button>
        <el-button type="primary" @click="handleSavePlot">💾 保存</el-button>
      </template>
    </el-dialog>
    
    <!-- 伏笔对话框 -->
    <el-dialog v-model="showForshadowDialog" title="添加伏笔" width="500px">
      <!-- AI 辅助区域 -->
      <div class="ai-assist">
        <el-input
          v-model="aiHint"
          placeholder="给AI一点提示，如：设计一个关于身世之谜的悬念伏笔"
          clearable
          :disabled="aiLoading"
        >
          <template #prepend>
            <el-icon><MagicStick /></el-icon>
          </template>
          <template #append>
            <el-button
              type="primary"
              :loading="aiLoading"
              @click="handleAISuggestForeshadowingStream"
            >
              🤖 AI生成
            </el-button>
          </template>
        </el-input>
      </div>

      <el-form :model="forshadowForm" label-width="80px">
        <el-form-item label="编码" required>
          <el-input v-model="forshadowForm.code" placeholder="如：F01" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="forshadowForm.description" type="textarea" :rows="2" placeholder="伏笔描述" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="forshadowForm.foreshadowing_type" style="width: 100%">
            <el-option v-for="t in forshadowTypes" :key="t.value" :label="t.label" :value="t.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="情节线">
          <el-select v-model="forshadowForm.plot_line" style="width: 100%">
            <el-option v-for="l in plotLines" :key="l.value" :label="l.label" :value="l.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="预计回收">
          <el-input v-model="forshadowForm.expected_recycle" placeholder="如：Ch10-15 或 第二卷" />
        </el-form-item>
        <el-form-item label="关联角色">
          <el-input v-model="forshadowForm.related_characters" placeholder="关联的角色" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="forshadowForm.notes" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showForshadowDialog = false">取消</el-button>
        <el-button type="primary" @click="handleSaveForshadow">保存</el-button>
      </template>
    </el-dialog>
    
    <!-- 卷级摘要对话框 -->
    <el-dialog v-model="showVolumeDialog" title="添加卷级摘要" width="70%" top="5vh">
      <!-- AI 辅助区域 -->
      <div class="ai-assist">
        <el-input
          v-model="volumeAIHint"
          placeholder="给AI一点提示，如：重点关注角色成长线"
          clearable
        >
          <template #prepend><el-icon><MagicStick /></el-icon></template>
          <template #append>
            <el-button type="primary" @click="handleVolumeAIGenerate">
              🤖 AI生成摘要
            </el-button>
          </template>
        </el-input>
      </div>

      <el-form :model="volumeForm" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="卷号" required>
              <el-input-number v-model="volumeForm.volume_number" :min="1" style="width:100%" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="卷标题">
              <el-input v-model="volumeForm.title" placeholder="如：启程" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="总字数">
              <el-input-number v-model="volumeForm.total_word_count" :min="0" :step="1000" style="width:100%" disabled />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="选择章节" required>
          <el-select
            v-model="volumeSelectedChapters"
            multiple
            filterable
            placeholder="选择本卷包含的章节"
            style="width: 100%"
            :teleported="true"
            :append-to-body="true"
            @change="onVolumeChaptersChange"
          >
            <el-option
              v-for="ch in chapters"
              :key="ch.id"
              :label="`第${ch.chapter_number}章 ${ch.title || '未命名'}（${ch.word_count || 0}字）`"
              :value="ch.id"
            />
          </el-select>
          <div v-if="volumeForm.chapter_range" style="margin-top: 6px; color: #909399; font-size: 13px;">
            📖 {{ volumeForm.chapter_range }} | 📝 {{ volumeForm.total_word_count?.toLocaleString() }} 字
          </div>
        </el-form-item>

        <el-form-item label="摘要">
          <el-input v-model="volumeForm.summary" type="textarea" :rows="10" placeholder="本卷的主要情节、角色发展、伏笔状态等" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showVolumeDialog = false">取消</el-button>
        <el-button type="primary" @click="handleSaveVolume">💾 保存</el-button>
      </template>
    </el-dialog>

    <PromptEditor
      v-model:visible="showPromptEditor"
      :system-prompt="promptData.system"
      :user-prompt="promptData.user"
      title="📝 伏笔生成 Prompt"
      @confirm="handlePromptConfirm"
    />

    <StreamOutput
      ref="streamRef"
      v-model:visible="showStreamOutput"
      title="🤖 AI 生成伏笔"
      @complete="handleStreamComplete"
      @stop="handleStreamStop"
    />
  </div>
</template>

<style scoped lang="scss">
.indices-page {
  background: #fff;
  padding: 20px;
  border-radius: 8px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  
  .header-left {
    display: flex;
    align-items: center;
    gap: 15px;
    
    h2 {
      margin: 0;
      color: #303133;
    }
  }
}

.indices-tabs {
  :deep(.el-tabs__header) {
    margin-bottom: 20px;
  }
}

.tab-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
  
  span {
    color: #909399;
    font-size: 14px;
  }
  
  .filter-area {
    display: flex;
    gap: 10px;
  }
}

.volume-list {
  .volume-card {
    margin-bottom: 15px;
    
    .volume-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    
    .volume-summary {
      color: #606266;
      font-size: 14px;
      line-height: 1.6;
      white-space: pre-wrap;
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
</style>
