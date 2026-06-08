<script setup lang="ts">
import { ref, reactive, markRaw, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Edit, User, Check, Notebook, Loading, Plus, Delete, Document } from '@element-plus/icons-vue'
import api from '@/api/client'
import { initSuggestStream } from '@/api'
import StreamOutput from '@/components/ai/StreamOutput.vue'
import type { StreamCallbacks } from '@/api'

const router = useRouter()
const currentStep = ref(0)

// ==================== 基础信息 ====================
const form = reactive({
  name: '',
  description: '',
  author: '',
  genre: '都市',
  target_word_count: 100000,
  hint: '',
})

const genres = ['都市', '玄幻', '科幻', '仙侠', '历史', '悬疑', '言情', '武侠', '游戏', '奇幻']
const wordCounts = [
  { label: '5万字', value: 50000 },
  { label: '10万字', value: 100000 },
  { label: '30万字', value: 300000 },
  { label: '50万字', value: 500000 },
  { label: '100万字', value: 1000000 },
]

// ==================== 世界观 ====================
interface WorldItem {
  category: string
  title: string
  content: string
  is_core: boolean
}
const worldItems = ref<WorldItem[]>([])
const worldLoading = ref(false)
const worldHint = ref('')

// ==================== 角色 ====================
interface CharacterDraft {
  name: string
  role_type: string
  age: string
  identity: string
  profile: string
}
const makeDraft = (role: string): CharacterDraft => ({ name: '', role_type: role, age: '', identity: '', profile: '' })
const protagonistDraft = reactive<CharacterDraft>(makeDraft('main'))
const heroineDraft = reactive<CharacterDraft>(makeDraft('main'))
const villainDraft = reactive<CharacterDraft>(makeDraft('main'))
const characterLoading = ref(false)
const characterHint = ref('')
const activeCharacterTab = ref('protagonist')

// ==================== 流式输出 ====================
const showStreamOutput = ref(false)
const streamRef = ref<InstanceType<typeof StreamOutput> | null>(null)
let streamController: AbortController | null = null
let pendingStreamType = ''

// ==================== 大纲 ====================
interface OutlineChapter {
  chapter_number: number
  title: string
  blueprint: string
}
const outlineChapters = ref<OutlineChapter[]>([])
const outlineLoading = ref(false)
const outlineHint = ref('')

// ==================== 步骤 ====================
const steps = [
  { title: '基础信息', desc: '名称、简介、类型', icon: markRaw(Edit) },
  { title: '世界观设定', desc: '世界规则与背景', icon: markRaw(Notebook) },
  { title: '核心角色', desc: '主角与关键人物', icon: markRaw(User) },
  { title: '章节大纲', desc: '全书章节规划', icon: markRaw(Document) },
  { title: '确认创建', desc: '检查并创建项目', icon: markRaw(Check) }
]

// ==================== 导航 ====================
const nextStep = () => {
  if (currentStep.value === 0 && !form.name) {
    ElMessage.warning('请填写小说名称')
    return
  }
  if (currentStep.value < 4) currentStep.value++
}
const prevStep = () => { if (currentStep.value > 0) currentStep.value-- }

// ==================== AI 世界观 ====================
const generateWorld = () => {
  worldLoading.value = true
  pendingStreamType = 'worldbuilding'
  showStreamOutput.value = true
  setTimeout(() => {
    streamRef.value?.startStreaming()
    streamController = initSuggestStream(
      { suggest_type: 'worldbuilding', project_name: form.name, description: form.description, genre: form.genre, hint: worldHint.value || undefined },
      { onThinking: (t) => streamRef.value?.appendThinking(t), onContent: (t) => streamRef.value?.appendContent(t), onDone: () => streamRef.value?.setDone(), onError: (m) => streamRef.value?.setError(m) }
    )
  }, 100)
}

// ==================== AI 角色 ====================
const characterRoleMap: Record<string, { role: string; extra: string }> = {
  protagonist: { role: 'main', extra: '请创建一个男性主角，要有鲜明的特点和成长弧线。' },
  heroine: { role: 'main', extra: '请创建一个女性角色，作为女主/女主角，要有独立的性格和魅力。' },
  villain: { role: 'supporting', extra: '请创建一个反派/对抗者角色，要有合理的动机和威胁感。' },
}

const generateCharacter = () => {
  characterLoading.value = true
  const tab = activeCharacterTab.value
  pendingStreamType = `character_${tab}`
  const roleInfo = characterRoleMap[tab]
  const mergedHint = [roleInfo.extra, characterHint.value].filter(Boolean).join('\n')
  showStreamOutput.value = true
  setTimeout(() => {
    streamRef.value?.startStreaming()
    streamController = initSuggestStream(
      { suggest_type: 'character', project_name: form.name, description: form.description, genre: form.genre, hint: mergedHint, existing_world: worldItems.value.length > 0 ? worldItems.value : undefined, role_type: roleInfo.role },
      { onThinking: (t) => streamRef.value?.appendThinking(t), onContent: (t) => streamRef.value?.appendContent(t), onDone: () => streamRef.value?.setDone(), onError: (m) => streamRef.value?.setError(m) }
    )
  }, 100)
}

// ==================== 流式完成 ====================
const handleStreamComplete = (content: string) => {
  showStreamOutput.value = false
  try {
    let jsonStr = content.trim()
    const codeBlockMatch = jsonStr.match(/```(?:json)?\s*([\s\S]*?)\s*```/)
    if (codeBlockMatch) jsonStr = codeBlockMatch[1].trim()
    if (!jsonStr.startsWith('{') && !jsonStr.startsWith('[')) {
      const firstBrace = jsonStr.indexOf('{')
      const firstBracket = jsonStr.indexOf('[')
      let start = -1
      if (firstBrace === -1) start = firstBracket
      else if (firstBracket === -1) start = firstBrace
      else start = Math.min(firstBrace, firstBracket)
      if (start !== -1) {
        const end = Math.max(jsonStr.lastIndexOf('}'), jsonStr.lastIndexOf(']'))
        if (end > start) jsonStr = jsonStr.substring(start, end + 1)
      }
    }
    const data = JSON.parse(jsonStr)
    if (pendingStreamType === 'worldbuilding') {
      const items = data.world_items || data
      if (Array.isArray(items)) {
        worldItems.value = items.map((w: any) => ({ category: w.category || 'other', title: w.title || '未命名', content: w.content || '', is_core: w.is_core ?? false }))
        ElMessage.success(`AI 已生成 ${worldItems.value.length} 条世界观，请审核`)
      }
      worldLoading.value = false
    } else if (pendingStreamType.startsWith('character')) {
      const target = pendingStreamType === 'character_protagonist' ? protagonistDraft : pendingStreamType === 'character_heroine' ? heroineDraft : villainDraft
      target.name = data.name || target.name
      target.role_type = data.role_type || target.role_type
      target.age = data.age || target.age
      target.identity = data.identity || target.identity
      target.profile = data.profile || target.profile
      ElMessage.success('AI 已填充角色信息，请审核修改')
      characterLoading.value = false
    } else if (pendingStreamType === 'outline') {
      const chapters = data.chapters || data
      if (Array.isArray(chapters)) {
        outlineChapters.value = chapters.map((c: any, i: number) => ({
          chapter_number: c.chapter_number || i + 1,
          title: c.title || '',
          blueprint: c.blueprint || '',
        }))
        ElMessage.success(`AI 已生成 ${outlineChapters.value.length} 章大纲，请审核`)
      }
      outlineLoading.value = false
    }
  } catch {
    if (pendingStreamType === 'worldbuilding') {
      worldItems.value = [{ category: 'other', title: 'AI 生成内容（请手动整理）', content, is_core: true }]
      worldLoading.value = false
      ElMessage.warning('AI 返回格式异常，已填入原始内容')
    } else if (pendingStreamType.startsWith('character')) {
      const target = pendingStreamType === 'character_protagonist' ? protagonistDraft : pendingStreamType === 'character_heroine' ? heroineDraft : villainDraft
      target.profile = content
      characterLoading.value = false
      ElMessage.warning('AI 返回格式异常，已填入原文')
    } else if (pendingStreamType === 'outline') {
      outlineChapters.value = [{ chapter_number: 1, title: 'AI 生成内容（请手动整理）', blueprint: content }]
      outlineLoading.value = false
      ElMessage.warning('AI 返回格式异常，已填入原始内容')
    }
  }
}
const handleStreamStop = () => streamController?.abort()

// ==================== AI 大纲 ====================
const generateOutline = () => {
  outlineLoading.value = true
  pendingStreamType = 'outline'
  showStreamOutput.value = true
  setTimeout(() => {
    streamRef.value?.startStreaming()
    streamController = initSuggestStream(
      {
        suggest_type: 'outline',
        project_name: form.name,
        description: form.description,
        genre: form.genre,
        hint: outlineHint.value || undefined,
        target_word_count: form.target_word_count,
        existing_world: worldItems.value.length > 0 ? worldItems.value : undefined,
        existing_characters: [protagonistDraft, heroineDraft, villainDraft].filter(c => c.name.trim()).map(c => ({ name: c.name, identity: c.identity, profile: c.profile })),
      },
      {
        onThinking: (t) => streamRef.value?.appendThinking(t),
        onContent: (t) => streamRef.value?.appendContent(t),
        onDone: () => streamRef.value?.setDone(),
        onError: (m) => streamRef.value?.setError(m),
      }
    )
  }, 100)
}

const addOutlineChapter = () => {
  const next = outlineChapters.value.length > 0 ? Math.max(...outlineChapters.value.map(c => c.chapter_number)) + 1 : 1
  outlineChapters.value.push({ chapter_number: next, title: '', blueprint: '' })
}
const removeOutlineChapter = (i: number) => { outlineChapters.value.splice(i, 1) }

// ==================== 世界观操作 ====================
const addWorldItem = () => { worldItems.value.push({ category: 'other', title: '', content: '', is_core: false }) }
const removeWorldItem = (i: number) => { worldItems.value.splice(i, 1) }

const worldCategories = [
  { value: 'basics', label: '基础设定', color: '#409eff' },
  { value: 'rules', label: '核心规则', color: '#e6a23c' },
  { value: 'society', label: '社会结构', color: '#67c23a' },
  { value: 'locations', label: '地点', color: '#909399' },
  { value: 'organizations', label: '组织', color: '#f56c6c' },
  { value: 'items', label: '物品', color: '#b37feb' },
  { value: 'magic', label: '力量体系', color: '#e6a23c' },
  { value: 'history', label: '历史', color: '#909399' },
  { value: 'races', label: '种族', color: '#67c23a' },
  { value: 'tech', label: '科技', color: '#409eff' },
  { value: 'other', label: '其他', color: '#c0c4cc' },
]

const getCategoryColor = (cat: string) => worldCategories.find(c => c.value === cat)?.color || '#c0c4cc'
const getCategoryLabel = (cat: string) => worldCategories.find(c => c.value === cat)?.label || cat

// ==================== 创建 ====================
const creating = ref(false)
const handleCreate = async () => {
  creating.value = true
  try {
    const project = await api.post('/projects', { name: form.name, description: form.description, author: form.author, genre: form.genre, target_word_count: form.target_word_count })
    for (const item of worldItems.value) {
      if (item.title.trim()) {
        await api.post(`/projects/${project.id}/worldbuilding`, { category: item.category, title: item.title, content: item.content, is_core: item.is_core }).catch(() => {})
      }
    }
    for (const char of [protagonistDraft, heroineDraft, villainDraft]) {
      if (char.name.trim()) {
        await api.post(`/projects/${project.id}/characters`, { name: char.name, role_type: char.role_type, age: char.age, identity: char.identity, profile: char.profile }).catch(() => {})
      }
    }
    // 4. 批量创建章节（大纲）
    for (const ch of outlineChapters.value) {
      if (ch.title.trim()) {
        await api.post(`/projects/${project.id}/chapters`, {
          chapter_number: ch.chapter_number,
          volume_number: 1,
          title: ch.title,
          content: '',
          blueprint: ch.blueprint,
        }).catch(() => {})
      }
    }
    ElMessage.success('项目创建成功！')
    router.push(`/projects/${project.id}`)
  } catch (e: any) {
    ElMessage.error(e?.message || '创建失败')
  } finally { creating.value = false }
}

const summaryText = computed(() => {
  const parts = [`${form.genre}类`]
  if (worldItems.value.length) parts.push(`${worldItems.value.length} 条世界观`)
  const n = [protagonistDraft, heroineDraft, villainDraft].filter(c => c.name.trim()).length
  if (n) parts.push(`${n} 个角色`)
  if (outlineChapters.value.length) parts.push(`${outlineChapters.value.length} 章大纲`)
  return parts.join(' · ')
})
</script>

<template>
  <div class="wizard-page">
    <!-- 背景装饰 -->
    <div class="bg-decor bg-decor-1"></div>
    <div class="bg-decor bg-decor-2"></div>

    <div class="wizard-container">
      <!-- 标题 -->
      <div class="wizard-header">
        <div class="header-icon">✍️</div>
        <h1>创建新小说</h1>
        <p class="subtitle">AI 辅助你一步步构建完整的小说世界</p>
      </div>

      <!-- 步骤条 -->
      <div class="steps-bar">
        <div
          v-for="(step, i) in steps"
          :key="i"
          class="step-item"
          :class="{ active: currentStep === i, done: currentStep > i }"
          @click="i < currentStep ? currentStep = i : null"
        >
          <div class="step-dot">
            <el-icon v-if="currentStep > i" :size="16"><Check /></el-icon>
            <span v-else>{{ i + 1 }}</span>
          </div>
          <div class="step-text">
            <div class="step-title">{{ step.title }}</div>
            <div class="step-desc">{{ step.desc }}</div>
          </div>
          <div v-if="i < steps.length - 1" class="step-line"></div>
        </div>
      </div>

      <!-- 内容区 -->
      <div class="step-content">

        <!-- ==================== Step 1: 基础信息 ==================== -->
        <div v-if="currentStep === 0" class="step-panel fade-in">
          <div class="panel-title">
            <span class="panel-icon">📝</span>
            <div>
              <h2>基础信息</h2>
              <p>填写小说的基本信息，后续步骤可调用 AI 辅助生成</p>
            </div>
          </div>

          <el-form label-position="top" class="main-form">
            <el-form-item label="小说名称" required>
              <el-input v-model="form.name" placeholder="例如：灭世程序员、三体、斗破苍穹..." size="large" class="name-input" />
            </el-form-item>

            <el-form-item label="小说简介">
              <el-input
                v-model="form.description"
                type="textarea"
                :rows="4"
                placeholder="描述你的故事背景、主线剧情、核心冲突...&#10;&#10;写得越详细，AI 生成的世界观和角色越贴合你的想法"
              />
            </el-form-item>

            <div class="form-row">
              <el-form-item label="作者">
                <el-input v-model="form.author" placeholder="你的笔名" />
              </el-form-item>
              <el-form-item label="小说类型">
                <el-select v-model="form.genre" style="width: 100%">
                  <el-option v-for="g in genres" :key="g" :label="g" :value="g" />
                </el-select>
              </el-form-item>
              <el-form-item label="目标字数">
                <el-select v-model="form.target_word_count" style="width: 100%">
                  <el-option v-for="wc in wordCounts" :key="wc.value" :label="wc.label" :value="wc.value" />
                </el-select>
              </el-form-item>
            </div>

            <el-form-item label="对 AI 的补充要求（可选）">
              <el-input v-model="form.hint" type="textarea" :rows="2" placeholder="例如：世界观要有修仙体系、主角是女性、故事发生在未来宇宙..." />
            </el-form-item>
          </el-form>
        </div>

        <!-- ==================== Step 2: 世界观 ==================== -->
        <div v-if="currentStep === 1" class="step-panel fade-in">
          <div class="panel-title">
            <span class="panel-icon">🌍</span>
            <div>
              <h2>世界观设定</h2>
              <p>手动添加世界观条目，或让 AI 根据基础信息辅助生成</p>
            </div>
            <div class="panel-actions">
              <el-input v-model="worldHint" placeholder="给 AI 的补充要求..." clearable size="small" style="width: 220px" />
              <el-button type="primary" :loading="worldLoading" @click="generateWorld" round>
                <span v-if="!worldLoading">🤖 AI 辅助生成</span>
                <span v-else>生成中...</span>
              </el-button>
            </div>
          </div>

          <!-- 世界观卡片列表 -->
          <transition-group name="card-list" tag="div" class="world-list">
            <div v-for="(item, index) in worldItems" :key="index" class="world-card">
              <div class="world-card-left" :style="{ borderColor: getCategoryColor(item.category) }">
                <div class="world-card-header">
                  <el-select v-model="item.category" size="small" style="width: 130px">
                    <el-option v-for="cat in worldCategories" :key="cat.value" :label="cat.label" :value="cat.value">
                      <span style="display:flex;align-items:center;gap:6px">
                        <span :style="{ background: cat.color, width: '8px', height: '8px', borderRadius: '50%', display: 'inline-block' }"></span>
                        {{ cat.label }}
                      </span>
                    </el-option>
                  </el-select>
                  <el-input v-model="item.title" placeholder="设定标题" size="small" style="flex: 1; margin: 0 12px" />
                  <el-tag v-if="item.is_core" type="danger" size="small" effect="dark">核心</el-tag>
                  <el-switch v-model="item.is_core" size="small" style="margin: 0 8px" />
                  <el-button :icon="Delete" type="danger" text circle size="small" @click="removeWorldItem(index)" />
                </div>
                <el-input v-model="item.content" type="textarea" :rows="3" placeholder="设定内容..." resize="vertical" />
              </div>
            </div>
          </transition-group>

          <!-- 添加按钮 -->
          <el-button class="add-world-btn" @click="addWorldItem" :icon="Plus" dashed>
            手动添加一条世界观
          </el-button>

          <!-- AI 加载提示 -->
          <transition name="fade">
            <div v-if="worldLoading" class="ai-loading-bar">
              <el-icon class="is-loading"><Loading /></el-icon>
              <span>AI 正在构建世界观，结果将追加到列表...</span>
            </div>
          </transition>
        </div>

        <!-- ==================== Step 3: 角色 ==================== -->
        <div v-if="currentStep === 2" class="step-panel fade-in">
          <div class="panel-title">
            <span class="panel-icon">👥</span>
            <div>
              <h2>核心角色</h2>
              <p>手动填写角色信息，或让 AI 根据小说设定辅助生成</p>
            </div>
          </div>

          <el-tabs v-model="activeCharacterTab" class="char-tabs">
            <el-tab-pane name="protagonist">
              <template #label>
                <span class="tab-label">🌟 主角</span>
              </template>
              <div class="char-panel">
                <div class="char-toolbar">
                  <el-input v-model="characterHint" placeholder="给 AI 的补充要求..." clearable size="small" style="flex: 1" />
                  <el-button type="primary" :loading="characterLoading && pendingStreamType === 'character_protagonist'" @click="generateCharacter()" round>
                    🤖 AI 辅助生成
                  </el-button>
                </div>
                <el-form label-position="top">
                  <div class="form-row">
                    <el-form-item label="姓名"><el-input v-model="protagonistDraft.name" placeholder="主角姓名" /></el-form-item>
                    <el-form-item label="年龄"><el-input v-model="protagonistDraft.age" placeholder="年龄" /></el-form-item>
                    <el-form-item label="身份"><el-input v-model="protagonistDraft.identity" placeholder="身份 / 职业" /></el-form-item>
                  </div>
                  <el-form-item label="人物设定">
                    <el-input v-model="protagonistDraft.profile" type="textarea" :rows="6" placeholder="外貌、性格、背景故事、能力、弱点、口头禅..." />
                  </el-form-item>
                </el-form>
                <div v-if="characterLoading && pendingStreamType === 'character_protagonist'" class="ai-loading-bar">
                  <el-icon class="is-loading"><Loading /></el-icon><span>AI 生成中...</span>
                </div>
              </div>
            </el-tab-pane>

            <el-tab-pane name="heroine">
              <template #label>
                <span class="tab-label">💖 女主</span>
              </template>
              <div class="char-panel">
                <div class="char-toolbar">
                  <el-input v-model="characterHint" placeholder="给 AI 的补充要求..." clearable size="small" style="flex: 1" />
                  <el-button type="primary" :loading="characterLoading && pendingStreamType === 'character_heroine'" @click="generateCharacter()" round>
                    🤖 AI 辅助生成
                  </el-button>
                </div>
                <el-form label-position="top">
                  <div class="form-row">
                    <el-form-item label="姓名"><el-input v-model="heroineDraft.name" placeholder="女主姓名" /></el-form-item>
                    <el-form-item label="年龄"><el-input v-model="heroineDraft.age" placeholder="年龄" /></el-form-item>
                    <el-form-item label="身份"><el-input v-model="heroineDraft.identity" placeholder="身份 / 职业" /></el-form-item>
                  </div>
                  <el-form-item label="人物设定">
                    <el-input v-model="heroineDraft.profile" type="textarea" :rows="6" placeholder="外貌、性格、背景故事、能力、弱点..." />
                  </el-form-item>
                </el-form>
                <div v-if="characterLoading && pendingStreamType === 'character_heroine'" class="ai-loading-bar">
                  <el-icon class="is-loading"><Loading /></el-icon><span>AI 生成中...</span>
                </div>
              </div>
            </el-tab-pane>

            <el-tab-pane name="villain">
              <template #label>
                <span class="tab-label">👹 反派</span>
              </template>
              <div class="char-panel">
                <div class="char-toolbar">
                  <el-input v-model="characterHint" placeholder="给 AI 的补充要求..." clearable size="small" style="flex: 1" />
                  <el-button type="primary" :loading="characterLoading && pendingStreamType === 'character_villain'" @click="generateCharacter()" round>
                    🤖 AI 辅助生成
                  </el-button>
                </div>
                <el-form label-position="top">
                  <div class="form-row">
                    <el-form-item label="姓名"><el-input v-model="villainDraft.name" placeholder="反派姓名" /></el-form-item>
                    <el-form-item label="年龄"><el-input v-model="villainDraft.age" placeholder="年龄" /></el-form-item>
                    <el-form-item label="身份"><el-input v-model="villainDraft.identity" placeholder="身份 / 职业" /></el-form-item>
                  </div>
                  <el-form-item label="人物设定">
                    <el-input v-model="villainDraft.profile" type="textarea" :rows="6" placeholder="外貌、性格、背景故事、能力、弱点..." />
                  </el-form-item>
                </el-form>
                <div v-if="characterLoading && pendingStreamType === 'character_villain'" class="ai-loading-bar">
                  <el-icon class="is-loading"><Loading /></el-icon><span>AI 生成中...</span>
                </div>
              </div>
            </el-tab-pane>
          </el-tabs>
        </div>

        <!-- ==================== Step 4: 章节大纲 ==================== -->
        <div v-if="currentStep === 3" class="step-panel fade-in">
          <div class="panel-title">
            <span class="panel-icon">📋</span>
            <div>
              <h2>章节大纲</h2>
              <p>AI 根据前面的信息生成全书章节规划，可选跳过</p>
            </div>
            <div class="panel-actions">
              <el-input v-model="outlineHint" placeholder="给 AI 的补充要求..." clearable size="small" style="width: 220px" />
              <el-button type="primary" :loading="outlineLoading" @click="generateOutline" round>
                🤖 AI 辅助生成
              </el-button>
            </div>
          </div>

          <!-- 大纲列表 -->
          <div class="outline-list">
            <div v-for="(ch, i) in outlineChapters" :key="i" class="outline-card">
              <div class="outline-header">
                <span class="outline-num">第{{ ch.chapter_number }}章</span>
                <el-input v-model="ch.title" placeholder="章节标题" size="small" style="flex: 1; margin: 0 12px" />
                <el-button :icon="Delete" type="danger" text circle size="small" @click="removeOutlineChapter(i)" />
              </div>
              <el-input v-model="ch.blueprint" type="textarea" :rows="2" placeholder="剧情概要..." resize="vertical" />
            </div>
          </div>

          <div class="outline-actions">
            <el-button @click="addOutlineChapter" :icon="Plus" dashed>手动添加一章</el-button>
            <el-button @click="outlineChapters = []" text type="info" v-if="outlineChapters.length > 0">清空大纲</el-button>
          </div>

          <div v-if="outlineLoading" class="ai-loading-bar">
            <el-icon class="is-loading"><Loading /></el-icon>
            <span>AI 正在设计章节大纲...</span>
          </div>

          <el-alert type="info" show-icon :closable="false" style="margin-top: 16px" title="此步骤可跳过，稍后可在章节管理中手动创建" />
        </div>

        <!-- ==================== Step 5: 确认 ==================== -->
        <div v-if="currentStep === 4" class="step-panel fade-in">
          <div class="panel-title">
            <span class="panel-icon">✅</span>
            <div>
              <h2>确认创建</h2>
              <p>{{ summaryText }}</p>
            </div>
          </div>

          <div class="confirm-grid">
            <!-- 基础信息卡片 -->
            <div class="confirm-card">
              <div class="confirm-card-header">📝 基础信息</div>
              <div class="confirm-card-body">
                <div class="kv"><span class="k">名称</span><span class="v">{{ form.name }}</span></div>
                <div class="kv"><span class="k">类型</span><span class="v"><el-tag size="small">{{ form.genre }}</el-tag></span></div>
                <div class="kv"><span class="k">目标</span><span class="v">{{ (form.target_word_count / 10000).toFixed(0) }}万字</span></div>
                <div class="kv" v-if="form.author"><span class="k">作者</span><span class="v">{{ form.author }}</span></div>
                <div class="kv" v-if="form.description"><span class="k">简介</span><span class="v desc">{{ form.description }}</span></div>
              </div>
            </div>

            <!-- 世界观卡片 -->
            <div class="confirm-card" v-if="worldItems.length > 0">
              <div class="confirm-card-header">🌍 世界观 <el-tag size="small" type="info">{{ worldItems.length }} 条</el-tag></div>
              <div class="confirm-card-body">
                <div v-for="(item, i) in worldItems" :key="i" class="world-summary-item">
                  <span class="dot" :style="{ background: getCategoryColor(item.category) }"></span>
                  <el-tag size="small" :type="item.is_core ? 'danger' : 'info'" effect="plain">{{ getCategoryLabel(item.category) }}</el-tag>
                  <span class="title">{{ item.title }}</span>
                </div>
              </div>
            </div>

            <!-- 角色卡片 -->
            <div class="confirm-card">
              <div class="confirm-card-header">👥 角色</div>
              <div class="confirm-card-body">
                <template v-for="(char, key) in [{ d: protagonistDraft, label: '主角', emoji: '🌟' }, { d: heroineDraft, label: '女主', emoji: '💖' }, { d: villainDraft, label: '反派', emoji: '👹' }]" :key="key">
                  <div v-if="char.d.name" class="char-summary-item">
                    <span class="char-avatar">{{ char.d.name[0] }}</span>
                    <div class="char-info">
                      <div class="char-name">{{ char.emoji }} {{ char.d.name }}</div>
                      <div class="char-meta">{{ char.d.identity }} {{ char.d.age ? `· ${char.d.age}岁` : '' }}</div>
                    </div>
                  </div>
                </template>
                <div v-if="!protagonistDraft.name && !heroineDraft.name && !villainDraft.name" class="empty-hint">未设置角色</div>
              </div>
            </div>

            <!-- 大纲卡片 -->
            <div class="confirm-card" v-if="outlineChapters.length > 0">
              <div class="confirm-card-header">📋 章节大纲 <el-tag size="small" type="info">{{ outlineChapters.length }} 章</el-tag></div>
              <div class="confirm-card-body">
                <div v-for="ch in outlineChapters" :key="ch.chapter_number" class="outline-summary-item">
                  <span class="outline-num">{{ ch.chapter_number }}</span>
                  <span class="outline-title">{{ ch.title }}</span>
                </div>
              </div>
            </div>
          </div>

          <el-alert type="info" show-icon :closable="false" style="margin-top: 20px" title="创建后可以随时在项目设置中修改这些设定" />
        </div>
      </div>

      <!-- 底部操作栏 -->
      <div class="wizard-footer">
        <el-button v-if="currentStep > 0" @click="prevStep" size="large">上一步</el-button>
        <div class="spacer"></div>
        <el-button @click="router.push('/')" size="large">取消</el-button>
        <el-button v-if="currentStep < 4" type="primary" @click="nextStep" size="large" :disabled="currentStep === 0 && !form.name">
          下一步
        </el-button>
        <el-button v-if="currentStep === 4" type="primary" size="large" :loading="creating" @click="handleCreate" class="create-btn">
          🚀 创建项目
        </el-button>
      </div>
    </div>

    <StreamOutput ref="streamRef" v-model:visible="showStreamOutput" :title="pendingStreamType === 'worldbuilding' ? '🌍 AI 构建世界观' : pendingStreamType === 'outline' ? '📋 AI 生成章节大纲' : '👤 AI 生成角色'" @complete="handleStreamComplete" @stop="handleStreamStop" />
  </div>
</template>

<style scoped lang="scss">
// ==================== 页面 ====================
.wizard-page {
  min-height: 100vh;
  background: #f0f2f5;
  padding: 40px 20px 80px;
  position: relative;
  overflow: hidden;
}

.bg-decor {
  position: absolute;
  border-radius: 50%;
  filter: blur(120px);
  opacity: 0.4;
  pointer-events: none;
}
.bg-decor-1 {
  width: 600px; height: 600px;
  background: linear-gradient(135deg, #667eea, #764ba2);
  top: -200px; right: -100px;
}
.bg-decor-2 {
  width: 400px; height: 400px;
  background: linear-gradient(135deg, #f093fb, #f5576c);
  bottom: -100px; left: -100px;
}

// ==================== 容器 ====================
.wizard-container {
  max-width: 880px;
  margin: 0 auto;
  position: relative;
  z-index: 1;
}

// ==================== 头部 ====================
.wizard-header {
  text-align: center;
  margin-bottom: 36px;

  .header-icon {
    font-size: 48px;
    margin-bottom: 12px;
  }

  h1 {
    margin: 0;
    font-size: 32px;
    font-weight: 700;
    color: #1a1a2e;
    letter-spacing: -0.5px;
  }

  .subtitle {
    margin: 8px 0 0;
    color: #8c8c8c;
    font-size: 15px;
  }
}

// ==================== 步骤条 ====================
.steps-bar {
  display: flex;
  align-items: flex-start;
  justify-content: center;
  gap: 0;
  margin-bottom: 32px;
  padding: 24px 32px;
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.04);
}

.step-item {
  display: flex;
  align-items: center;
  gap: 10px;
  position: relative;
  cursor: default;
  padding: 0 20px;

  &:first-child { padding-left: 0; }

  .step-dot {
    width: 36px; height: 36px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 14px;
    font-weight: 600;
    background: #f0f0f0;
    color: #bbb;
    transition: all 0.3s;
    flex-shrink: 0;
  }

  .step-text {
    .step-title {
      font-size: 14px;
      font-weight: 600;
      color: #bbb;
      transition: color 0.3s;
    }
    .step-desc {
      font-size: 12px;
      color: #ddd;
      margin-top: 2px;
      transition: color 0.3s;
    }
  }

  .step-line {
    position: absolute;
    right: -20px;
    top: 18px;
    width: 40px;
    height: 2px;
    background: #eee;
  }

  &.active {
    .step-dot {
      background: linear-gradient(135deg, #667eea, #764ba2);
      color: #fff;
      box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
    }
    .step-title { color: #1a1a2e; }
    .step-desc { color: #8c8c8c; }
  }

  &.done {
    cursor: pointer;
    .step-dot {
      background: #52c41a;
      color: #fff;
    }
    .step-title { color: #52c41a; }
    .step-desc { color: #aaa; }
    .step-line { background: #52c41a; }
  }
}

// ==================== 内容面板 ====================
.step-content {
  min-height: 480px;
}

.step-panel {
  background: #fff;
  border-radius: 16px;
  padding: 32px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.04);
}

.panel-title {
  display: flex;
  align-items: flex-start;
  gap: 14px;
  margin-bottom: 28px;

  .panel-icon {
    font-size: 32px;
    line-height: 1;
  }

  h2 {
    margin: 0;
    font-size: 20px;
    font-weight: 700;
    color: #1a1a2e;
  }

  p {
    margin: 4px 0 0;
    color: #8c8c8c;
    font-size: 14px;
  }

  .panel-actions {
    margin-left: auto;
    display: flex;
    align-items: center;
    gap: 10px;
    flex-shrink: 0;
  }
}

// ==================== 表单 ====================
.main-form {
  :deep(.el-form-item__label) {
    font-weight: 600;
    color: #333;
  }
}

.name-input :deep(.el-input__wrapper) {
  padding: 8px 16px;
  font-size: 16px;
}

.form-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 0 20px;
}

// ==================== 世界观卡片 ====================
.world-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.world-card {
  .world-card-left {
    border-left: 4px solid #409eff;
    border-radius: 8px;
    padding: 16px 20px;
    background: #fafafa;
    transition: all 0.2s;

    &:hover {
      background: #f5f5f5;
      box-shadow: 0 2px 8px rgba(0,0,0,0.04);
    }
  }

  .world-card-header {
    display: flex;
    align-items: center;
    margin-bottom: 12px;
  }
}

.add-world-btn {
  width: 100%;
  margin-top: 16px;
  border-style: dashed;
  height: 48px;
  font-size: 14px;
  color: #8c8c8c;
  &:hover { color: #667eea; border-color: #667eea; }
}

// ==================== 角色 Tabs ====================
.char-tabs {
  :deep(.el-tabs__header) {
    margin-bottom: 24px;
  }
  :deep(.el-tabs__item) {
    font-size: 15px;
    padding: 0 24px;
    height: 44px;
    line-height: 44px;
  }
  :deep(.el-tabs__active-bar) {
    height: 3px;
    border-radius: 2px;
  }
}

.tab-label { font-size: 15px; }

// ==================== 大纲 ====================
.outline-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.outline-card {
  border: 1px solid #f0f0f0;
  border-radius: 8px;
  padding: 14px 16px;
  background: #fafafa;
  transition: all 0.2s;
  &:hover { background: #f5f5f5; }

  .outline-header {
    display: flex;
    align-items: center;
    margin-bottom: 10px;
  }
  .outline-num {
    font-weight: 700;
    color: #667eea;
    font-size: 14px;
    flex-shrink: 0;
    width: 60px;
  }
}

.outline-actions {
  display: flex;
  gap: 12px;
  margin-top: 16px;
}

.outline-summary-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 0;
  border-bottom: 1px solid #f8f8f8;

  &:last-child { border-bottom: none; }

  .outline-num {
    font-weight: 700;
    color: #667eea;
    font-size: 13px;
    width: 50px;
    flex-shrink: 0;
  }
  .outline-title {
    font-size: 13px;
    color: #333;
  }
}

.char-panel {
  .char-toolbar {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 24px;
    padding: 16px 20px;
    background: #f8f9ff;
    border-radius: 10px;
    border: 1px solid #e8eaff;
  }
}

// ==================== AI 加载条 ====================
.ai-loading-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 16px;
  padding: 14px 20px;
  background: linear-gradient(90deg, #ecf5ff, #f0f5ff);
  border-radius: 10px;
  border: 1px solid #d4e0ff;
  color: #409eff;
  font-size: 14px;
  font-weight: 500;
}

// ==================== 确认页 ====================
.confirm-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.confirm-card {
  border: 1px solid #f0f0f0;
  border-radius: 12px;
  overflow: hidden;

  &:last-child {
    grid-column: 1 / -1;
  }

  .confirm-card-header {
    padding: 14px 20px;
    background: #fafafa;
    font-weight: 600;
    font-size: 15px;
    color: #333;
    border-bottom: 1px solid #f0f0f0;
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .confirm-card-body {
    padding: 16px 20px;
  }
}

.kv {
  display: flex;
  align-items: flex-start;
  margin-bottom: 10px;
  line-height: 1.6;

  .k {
    width: 50px;
    flex-shrink: 0;
    color: #aaa;
    font-size: 13px;
  }
  .v {
    color: #333;
    font-weight: 500;
    font-size: 14px;
  }
  .v.desc {
    font-weight: 400;
    color: #666;
    font-size: 13px;
    line-height: 1.6;
  }
}

.world-summary-item {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;

  .dot {
    width: 8px; height: 8px;
    border-radius: 50%;
    flex-shrink: 0;
  }
  .title { font-size: 13px; color: #333; }
}

.char-summary-item {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;

  .char-avatar {
    width: 40px; height: 40px;
    border-radius: 10px;
    background: linear-gradient(135deg, #667eea, #764ba2);
    color: #fff;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    font-size: 16px;
    flex-shrink: 0;
  }
  .char-info {
    .char-name { font-weight: 600; font-size: 14px; color: #333; }
    .char-meta { font-size: 12px; color: #aaa; margin-top: 2px; }
  }
}

.empty-hint {
  color: #ccc;
  font-size: 14px;
  text-align: center;
  padding: 20px;
}

// ==================== 底部 ====================
.wizard-footer {
  display: flex;
  align-items: center;
  margin-top: 24px;
  padding: 20px 32px;
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.04);

  .spacer { flex: 1; }
}

.create-btn {
  background: linear-gradient(135deg, #52c41a, #389e0d) !important;
  border: none !important;
  box-shadow: 0 4px 12px rgba(82, 196, 26, 0.4);
  font-weight: 600;
  padding: 12px 32px !important;
}

// ==================== 动画 ====================
.fade-in {
  animation: fadeIn 0.3s ease;
}
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}

.fade-enter-active, .fade-leave-active { transition: opacity 0.3s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

.card-list-enter-active { transition: all 0.3s ease; }
.card-list-enter-from { opacity: 0; transform: translateY(-10px); }
</style>
