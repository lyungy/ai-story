<script setup lang="ts">
import { ref, reactive, markRaw, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Edit, User, Check, Notebook, Loading } from '@element-plus/icons-vue'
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
  hint: '',  // 用户补充要求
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
const promptData = ref({ system: '', user: '' })
const streamRef = ref<InstanceType<typeof StreamOutput> | null>(null)
let streamController: AbortController | null = null
let pendingStreamType = '' // 'worldbuilding' | 'character_main' | 'character_heroine' | 'character_villain'

// ==================== 步骤 ====================
const steps = [
  { title: '基础信息', icon: markRaw(Edit) },
  { title: '世界观设定', icon: markRaw(Notebook) },
  { title: '核心角色', icon: markRaw(User) },
  { title: '确认创建', icon: markRaw(Check) }
]

// ==================== Step 导航 ====================
const nextStep = () => {
  if (currentStep.value === 0 && !form.name) {
    ElMessage.warning('请填写小说名称')
    return
  }
  if (currentStep.value < 3) currentStep.value++
}

const prevStep = () => {
  if (currentStep.value > 0) currentStep.value--
}

// ==================== AI 生成世界观 ====================
const generateWorld = () => {
  worldLoading.value = true
  worldItems.value = []

  pendingStreamType = 'worldbuilding'
  showStreamOutput.value = true

  setTimeout(() => {
    streamRef.value?.startStreaming()
    streamController = initSuggestStream(
      {
        suggest_type: 'worldbuilding',
        project_name: form.name,
        description: form.description,
        genre: form.genre,
        hint: worldHint.value || undefined,
      },
      {
        onThinking: (text) => streamRef.value?.appendThinking(text),
        onContent: (text) => streamRef.value?.appendContent(text),
        onDone: () => streamRef.value?.setDone(),
        onError: (msg) => streamRef.value?.setError(msg),
      }
    )
  }, 100)
}

// ==================== AI 生成角色 ====================
const generateCharacter = (roleType: 'main' | 'supporting') => {
  characterLoading.value = true
  pendingStreamType = `character_${activeCharacterTab.value}`
  showStreamOutput.value = true

  setTimeout(() => {
    streamRef.value?.startStreaming()
    streamController = initSuggestStream(
      {
        suggest_type: 'character',
        project_name: form.name,
        description: form.description,
        genre: form.genre,
        hint: characterHint.value || undefined,
        existing_world: worldItems.value.length > 0 ? worldItems.value : undefined,
        role_type: roleType,
      },
      {
        onThinking: (text) => streamRef.value?.appendThinking(text),
        onContent: (text) => streamRef.value?.appendContent(text),
        onDone: () => streamRef.value?.setDone(),
        onError: (msg) => streamRef.value?.setError(msg),
      }
    )
  }, 100)
}

// ==================== 流式完成处理 ====================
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
        const lastBrace = jsonStr.lastIndexOf('}')
        const lastBracket = jsonStr.lastIndexOf(']')
        const end = Math.max(lastBrace, lastBracket)
        if (end > start) jsonStr = jsonStr.substring(start, end + 1)
      }
    }
    const data = JSON.parse(jsonStr)

    if (pendingStreamType === 'worldbuilding') {
      // 世界观：数组格式
      const items = data.world_items || data
      if (Array.isArray(items)) {
        worldItems.value = items.map((w: any) => ({
          category: w.category || 'other',
          title: w.title || '未命名',
          content: w.content || '',
          is_core: w.is_core ?? false,
        }))
        ElMessage.success(`AI 已生成 ${worldItems.value.length} 条世界观，请审核`)
      }
      worldLoading.value = false
    } else {
      // 角色：填充对应的草稿对象
      const target = pendingStreamType === 'character_main' ? protagonistDraft
        : pendingStreamType === 'character_heroine' ? heroineDraft
        : villainDraft
      target.name = data.name || target.name
      target.role_type = data.role_type || target.role_type
      target.age = data.age || target.age
      target.identity = data.identity || target.identity
      target.profile = data.profile || target.profile
      ElMessage.success('AI 已填充角色信息，请审核修改')
      characterLoading.value = false
    }
  } catch {
    // JSON 解析失败，将原文填入
    if (pendingStreamType === 'worldbuilding') {
      worldItems.value = [{
        category: 'other',
        title: 'AI 生成内容（请手动整理）',
        content: content,
        is_core: true,
      }]
      worldLoading.value = false
      ElMessage.warning('AI 返回格式异常，已填入原始内容，请手动调整')
    } else {
      // 角色解析失败，将原文填入 profile
      const target = pendingStreamType === 'character_main' ? protagonistDraft
        : pendingStreamType === 'character_heroine' ? heroineDraft
        : villainDraft
      target.profile = content
      characterLoading.value = false
      ElMessage.warning('AI 返回格式异常，已填入原文，请手动调整')
    }
  }
}

const handleStreamStop = () => streamController?.abort()

// ==================== 世界观编辑 ====================
const addWorldItem = () => {
  worldItems.value.push({ category: 'other', title: '', content: '', is_core: false })
}

const removeWorldItem = (index: number) => {
  worldItems.value.splice(index, 1)
}

const worldCategories = [
  { value: 'basics', label: '基础设定' },
  { value: 'rules', label: '核心规则' },
  { value: 'society', label: '社会结构' },
  { value: 'locations', label: '地点' },
  { value: 'organizations', label: '组织' },
  { value: 'items', label: '物品' },
  { value: 'magic', label: '力量体系' },
  { value: 'history', label: '历史' },
  { value: 'races', label: '种族' },
  { value: 'tech', label: '科技' },
  { value: 'other', label: '其他' },
]

// ==================== 创建项目 ====================
const creating = ref(false)

const handleCreate = async () => {
  creating.value = true
  try {
    // 1. 创建项目
    const project = await api.post('/projects', {
      name: form.name,
      description: form.description,
      author: form.author,
      genre: form.genre,
      target_word_count: form.target_word_count,
    })

    // 2. 批量创建世界观
    for (const item of worldItems.value) {
      if (item.title.trim()) {
        await api.post(`/projects/${project.id}/worldbuilding`, {
          category: item.category,
          title: item.title,
          content: item.content,
          is_core: item.is_core,
        }).catch(e => console.error('创建世界观失败:', e))
      }
    }

    // 3. 创建角色
    const chars = [protagonistDraft, heroineDraft, villainDraft]
    for (const char of chars) {
      if (char.name.trim()) {
        await api.post(`/projects/${project.id}/characters`, {
          name: char.name,
          role_type: char.role_type,
          age: char.age,
          identity: char.identity,
          profile: char.profile,
        }).catch(e => console.error('创建角色失败:', e))
      }
    }

    ElMessage.success('项目创建成功！')
    router.push(`/projects/${project.id}`)
  } catch (error: any) {
    ElMessage.error(error?.message || '创建失败，请重试')
  } finally {
    creating.value = false
  }
}

// ==================== 工具函数 ====================
const getCategoryLabel = (cat: string) => {
  return worldCategories.find(c => c.value === cat)?.label || cat
}

const summaryText = computed(() => {
  const parts = [`${form.genre}类`]
  if (worldItems.value.length) parts.push(`${worldItems.value.length} 条世界观`)
  const charCount = [protagonistDraft, heroineDraft, villainDraft].filter(c => c.name.trim()).length
  if (charCount) parts.push(`${charCount} 个角色`)
  return parts.join(' · ')
})
</script>

<template>
  <div class="wizard-page">
    <div class="wizard-container">
      <h1>📚 创建新小说项目</h1>
      <p class="subtitle">AI 辅助你一步步构建小说世界</p>

      <!-- 步骤指示器 -->
      <el-steps :active="currentStep" finish-status="success" class="steps">
        <el-step v-for="(step, index) in steps" :key="index" :title="step.title" :icon="step.icon" />
      </el-steps>

      <div class="step-content">
        <!-- ==================== Step 1: 基础信息 ==================== -->
        <div v-if="currentStep === 0" class="step-panel">
          <h2>📝 基础信息</h2>
          <p class="hint">填写小说的基本信息，AI 将根据这些内容生成世界观和角色</p>

          <el-form label-position="top">
            <el-form-item label="小说名称" required>
              <el-input v-model="form.name" placeholder="例如：灭世程序员" size="large" />
            </el-form-item>

            <el-form-item label="小说简介">
              <el-input
                v-model="form.description"
                type="textarea"
                :rows="4"
                placeholder="简单描述你的故事背景、主线剧情、核心冲突...&#10;&#10;例如：一个普通程序员意外获得了改写现实代码的能力，在代码觉醒者与普通人之间的冲突中，他必须做出选择..."
              />
            </el-form-item>

            <el-row :gutter="20">
              <el-col :span="8">
                <el-form-item label="作者">
                  <el-input v-model="form.author" placeholder="你的笔名" />
                </el-form-item>
              </el-col>
              <el-col :span="8">
                <el-form-item label="小说类型">
                  <el-select v-model="form.genre" style="width: 100%">
                    <el-option v-for="g in genres" :key="g" :label="g" :value="g" />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="8">
                <el-form-item label="目标字数">
                  <el-select v-model="form.target_word_count" style="width: 100%">
                    <el-option v-for="wc in wordCounts" :key="wc.value" :label="wc.label" :value="wc.value" />
                  </el-select>
                </el-form-item>
              </el-col>
            </el-row>

            <el-form-item label="对 AI 的补充要求（可选）">
              <el-input
                v-model="form.hint"
                type="textarea"
                :rows="2"
                placeholder="例如：世界观要有修仙体系、主角是女性、故事发生在未来..."
              />
            </el-form-item>
          </el-form>
        </div>

        <!-- ==================== Step 2: 世界观设定 ==================== -->
        <div v-if="currentStep === 1" class="step-panel">
          <div class="step-header">
            <div>
              <h2>🌍 世界观设定</h2>
              <p class="hint">手动填写世界观，或让 AI 辅助生成后再编辑调整</p>
            </div>
            <div class="step-actions">
              <el-input
                v-model="worldHint"
                placeholder="给 AI 的补充要求..."
                clearable
                style="width: 200px; margin-right: 10px"
                size="small"
              />
              <el-button type="primary" size="small" :loading="worldLoading" @click="generateWorld">
                🤖 AI 辅助生成
              </el-button>
            </div>
          </div>

          <!-- 世界观列表 -->
          <div class="world-list">
            <div v-for="(item, index) in worldItems" :key="index" class="world-card">
              <div class="world-card-header">
                <el-select v-model="item.category" size="small" style="width: 120px">
                  <el-option v-for="cat in worldCategories" :key="cat.value" :label="cat.label" :value="cat.value" />
                </el-select>
                <el-input v-model="item.title" placeholder="设定标题" size="small" style="flex: 1; margin: 0 10px" />
                <el-switch v-model="item.is_core" active-text="核心" size="small" />
                <el-button type="danger" text size="small" @click="removeWorldItem(index)" style="margin-left: 8px">
                  🗑️
                </el-button>
              </div>
              <el-input
                v-model="item.content"
                type="textarea"
                :rows="3"
                placeholder="设定内容..."
                class="world-content"
              />
            </div>
          </div>

          <!-- 手动添加按钮 -->
          <el-button @click="addWorldItem" style="margin-top: 12px">
            ✏️ 手动添加一条
          </el-button>

          <!-- 加载中提示 -->
          <div v-if="worldLoading" class="loading-hint">
            <el-icon class="is-loading" :size="16"><Loading /></el-icon>
            <span>AI 生成中，结果将追加到列表...</span>
          </div>
        </div>

        <!-- ==================== Step 3: 核心角色 ==================== -->
        <div v-if="currentStep === 2" class="step-panel">
          <div class="step-header">
            <div>
              <h2>👥 核心角色</h2>
              <p class="hint">手动填写角色信息，或让 AI 辅助生成后再编辑调整</p>
            </div>
          </div>

          <el-tabs v-model="activeCharacterTab" class="character-tabs">
            <!-- 主角 -->
            <el-tab-pane label="🌟 主角" name="protagonist">
              <div class="character-form">
                <div class="char-toolbar">
                  <el-input v-model="characterHint" placeholder="给 AI 的补充要求..." clearable size="small" style="width: 200px" />
                  <el-button type="primary" size="small" :loading="characterLoading && pendingStreamType === 'character_main'" @click="generateCharacter('main')">
                    🤖 AI 辅助生成
                  </el-button>
                </div>
                <el-form label-position="top">
                  <el-row :gutter="20">
                    <el-col :span="8">
                      <el-form-item label="姓名"><el-input v-model="protagonistDraft.name" placeholder="主角姓名" /></el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="年龄"><el-input v-model="protagonistDraft.age" placeholder="年龄" /></el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="身份"><el-input v-model="protagonistDraft.identity" placeholder="身份/职业" /></el-form-item>
                    </el-col>
                  </el-row>
                  <el-form-item label="人物设定">
                    <el-input v-model="protagonistDraft.profile" type="textarea" :rows="6" placeholder="外貌、性格、背景故事、能力、弱点..." />
                  </el-form-item>
                </el-form>
                <div v-if="characterLoading && pendingStreamType === 'character_main'" class="loading-hint">
                  <el-icon class="is-loading" :size="16"><Loading /></el-icon>
                  <span>AI 生成中，结果将填入表单...</span>
                </div>
              </div>
            </el-tab-pane>

            <!-- 女主 -->
            <el-tab-pane label="💖 女主" name="heroine">
              <div class="character-form">
                <div class="char-toolbar">
                  <el-input v-model="characterHint" placeholder="给 AI 的补充要求..." clearable size="small" style="width: 200px" />
                  <el-button type="primary" size="small" :loading="characterLoading && pendingStreamType === 'character_heroine'" @click="generateCharacter('supporting')">
                    🤖 AI 辅助生成
                  </el-button>
                </div>
                <el-form label-position="top">
                  <el-row :gutter="20">
                    <el-col :span="8">
                      <el-form-item label="姓名"><el-input v-model="heroineDraft.name" placeholder="女主姓名" /></el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="年龄"><el-input v-model="heroineDraft.age" placeholder="年龄" /></el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="身份"><el-input v-model="heroineDraft.identity" placeholder="身份/职业" /></el-form-item>
                    </el-col>
                  </el-row>
                  <el-form-item label="人物设定">
                    <el-input v-model="heroineDraft.profile" type="textarea" :rows="6" placeholder="外貌、性格、背景故事、能力、弱点..." />
                  </el-form-item>
                </el-form>
                <div v-if="characterLoading && pendingStreamType === 'character_heroine'" class="loading-hint">
                  <el-icon class="is-loading" :size="16"><Loading /></el-icon>
                  <span>AI 生成中...</span>
                </div>
              </div>
            </el-tab-pane>

            <!-- 反派 -->
            <el-tab-pane label="👹 反派" name="villain">
              <div class="character-form">
                <div class="char-toolbar">
                  <el-input v-model="characterHint" placeholder="给 AI 的补充要求..." clearable size="small" style="width: 200px" />
                  <el-button type="primary" size="small" :loading="characterLoading && pendingStreamType === 'character_villain'" @click="generateCharacter('supporting')">
                    🤖 AI 辅助生成
                  </el-button>
                </div>
                <el-form label-position="top">
                  <el-row :gutter="20">
                    <el-col :span="8">
                      <el-form-item label="姓名"><el-input v-model="villainDraft.name" placeholder="反派姓名" /></el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="年龄"><el-input v-model="villainDraft.age" placeholder="年龄" /></el-form-item>
                    </el-col>
                    <el-col :span="8">
                      <el-form-item label="身份"><el-input v-model="villainDraft.identity" placeholder="身份/职业" /></el-form-item>
                    </el-col>
                  </el-row>
                  <el-form-item label="人物设定">
                    <el-input v-model="villainDraft.profile" type="textarea" :rows="6" placeholder="外貌、性格、背景故事、能力、弱点..." />
                  </el-form-item>
                </el-form>
                <div v-if="characterLoading && pendingStreamType === 'character_villain'" class="loading-hint">
                  <el-icon class="is-loading" :size="16"><Loading /></el-icon>
                  <span>AI 生成中...</span>
                </div>
              </div>
            </el-tab-pane>
          </el-tabs>
        </div>

        <!-- ==================== Step 4: 确认创建 ==================== -->
        <div v-if="currentStep === 3" class="step-panel">
          <h2>✅ 确认创建</h2>

          <div class="summary">
            <div class="summary-section">
              <h3>📝 基础信息</h3>
              <div class="summary-item"><span class="label">小说名称：</span><span class="value">{{ form.name }}</span></div>
              <div class="summary-item"><span class="label">类型：</span><span class="value">{{ form.genre }}</span></div>
              <div class="summary-item"><span class="label">目标字数：</span><span class="value">{{ (form.target_word_count / 10000).toFixed(0) }}万字</span></div>
              <div class="summary-item" v-if="form.author"><span class="label">作者：</span><span class="value">{{ form.author }}</span></div>
              <div class="summary-item" v-if="form.description"><span class="label">简介：</span><span class="value desc">{{ form.description }}</span></div>
            </div>

            <el-divider />

            <div class="summary-section" v-if="worldItems.length > 0">
              <h3>🌍 世界观（{{ worldItems.length }} 条）</h3>
              <div v-for="(item, i) in worldItems" :key="i" class="summary-world-item">
                <el-tag size="small" :type="item.is_core ? 'danger' : 'info'">{{ getCategoryLabel(item.category) }}</el-tag>
                <span class="world-title">{{ item.title }}</span>
              </div>
            </div>

            <el-divider v-if="worldItems.length > 0" />

            <div class="summary-section">
              <h3>👥 角色</h3>
              <div v-if="protagonistDraft.name" class="summary-item">
                <span class="label">主角：</span>
                <span class="value">{{ protagonistDraft.name }} - {{ protagonistDraft.identity }}</span>
              </div>
              <div v-if="heroineDraft.name" class="summary-item">
                <span class="label">女主：</span>
                <span class="value">{{ heroineDraft.name }} - {{ heroineDraft.identity }}</span>
              </div>
              <div v-if="villainDraft.name" class="summary-item">
                <span class="label">反派：</span>
                <span class="value">{{ villainDraft.name }} - {{ villainDraft.identity }}</span>
              </div>
              <div v-if="!protagonistDraft.name && !heroineDraft.name && !villainDraft.name" class="summary-item">
                <span class="label">角色：</span><span class="value">未设置</span>
              </div>
            </div>
          </div>

          <el-alert type="info" show-icon :closable="false" title="创建后可以随时修改这些设定" />
        </div>
      </div>

      <!-- 操作按钮 -->
      <div class="wizard-actions">
        <el-button v-if="currentStep > 0" @click="prevStep">← 上一步</el-button>
        <div class="spacer" />
        <el-button @click="router.push('/')">取消</el-button>
        <el-button v-if="currentStep < 3" type="primary" @click="nextStep" :disabled="currentStep === 0 && !form.name">
          下一步 →
        </el-button>
        <el-button v-if="currentStep === 3" type="success" size="large" :loading="creating" @click="handleCreate">
          🚀 创建项目
        </el-button>
      </div>
    </div>

    <!-- 流式输出弹窗 -->
    <StreamOutput
      ref="streamRef"
      v-model:visible="showStreamOutput"
      :title="pendingStreamType === 'worldbuilding' ? '🌍 AI 构建世界观' : '👤 AI 生成角色'"
      @complete="handleStreamComplete"
      @stop="handleStreamStop"
    />
  </div>
</template>

<style scoped lang="scss">
.wizard-page {
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 40px 20px;
}

.wizard-container {
  max-width: 900px;
  margin: 0 auto;
  background: #fff;
  border-radius: 16px;
  padding: 40px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);

  h1 {
    text-align: center;
    margin: 0 0 8px 0;
    font-size: 28px;
    color: #303133;
  }

  .subtitle {
    text-align: center;
    color: #909399;
    margin: 0 0 30px 0;
  }
}

.steps { margin-bottom: 40px; }

.step-content { min-height: 400px; }

.step-panel {
  h2 { margin: 0 0 10px 0; color: #303133; }
  .hint { color: #909399; margin-bottom: 20px; }
}

.step-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 20px;

  .step-actions {
    display: flex;
    align-items: center;
    flex-shrink: 0;
  }
}

// 世界观卡片
.world-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.world-card {
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 16px;
  transition: box-shadow 0.2s;

  &:hover { box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08); }

  .world-card-header {
    display: flex;
    align-items: center;
    margin-bottom: 12px;
  }

  .world-content :deep(textarea) {
    font-size: 13px;
    line-height: 1.6;
  }
}

// 角色 Tabs
.character-tabs {
  :deep(.el-tabs__header) {
    margin-bottom: 20px;
  }
}

.character-form {
  .char-toolbar {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 20px;
  }
}

// 加载 / 空状态
.loading-state, .empty-state {
  text-align: center;
  padding: 60px 0;
  color: #909399;

  p { margin-top: 12px; }
}

.loading-hint {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
  padding: 10px 16px;
  background: #ecf5ff;
  border-radius: 6px;
  color: #409eff;
  font-size: 13px;
}

// 摘要
.summary {
  background: #f5f7fa;
  padding: 24px;
  border-radius: 8px;
  margin-bottom: 20px;

  .summary-section h3 {
    margin: 0 0 12px 0;
    color: #303133;
    font-size: 15px;
  }

  .summary-item {
    margin-bottom: 10px;
    line-height: 1.6;

    .label { color: #909399; margin-right: 8px; }
    .value { color: #303133; font-weight: 500; }
    .value.desc { font-weight: 400; font-size: 13px; color: #606266; }
  }

  .summary-world-item {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 8px;

    .world-title { font-size: 13px; color: #303133; }
  }
}

.wizard-actions {
  display: flex;
  align-items: center;
  margin-top: 30px;
  padding-top: 20px;
  border-top: 1px solid #ebeef5;

  .spacer { flex: 1; }
}
</style>
