<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/client'
import { aiApi, aiStream } from '@/api'
import PromptEditor from '@/components/ai/PromptEditor.vue'
import StreamOutput from '@/components/ai/StreamOutput.vue'
import type { StreamCallbacks } from '@/api'

const route = useRoute()
const router = useRouter()
const projectId = Number(route.params.id)

const project = ref<any>(null)
const characters = ref<any[]>([])
const loading = ref(false)
const showEditor = ref(false)
const editingCharacter = ref<any>(null)
const aiLoading = ref(false)
const aiHint = ref('')
// Prompt 编辑 + 流式输出
const showPromptEditor = ref(false)
const showStreamOutput = ref(false)
const promptData = ref({ system: '', user: '' })
const streamRef = ref<InstanceType<typeof StreamOutput> | null>(null)
let streamController: AbortController | null = null

// 表单
const form = ref({
  name: '',
  role_type: 'main',
  age: '',
  identity: '',
  profile: ''
})

const roleTypes = [
  { value: 'main', label: '主角', color: '#409eff' },
  { value: 'supporting', label: '配角', color: '#67c23a' },
  { value: 'minor', label: '龙套', color: '#909399' }
]

// 加载数据
const loadData = async () => {
  loading.value = true
  try {
    const [projectRes, charsRes] = await Promise.all([
      api.get(`/projects/${projectId}`),
      api.get(`/projects/${projectId}/characters`)
    ])
    project.value = projectRes
    characters.value = charsRes
  } catch (error) {
    ElMessage.error(error?.message || '加载数据失败')
  } finally {
    loading.value = false
  }
}

// 打开创建对话框
const openCreate = () => {
  editingCharacter.value = null
  form.value = { name: '', role_type: 'main', age: '', identity: '', profile: '' }
  showEditor.value = true
}

// 打开编辑对话框
const openEdit = (char: any) => {
  editingCharacter.value = char
  form.value = {
    name: char.name,
    role_type: char.role_type,
    age: char.age || '',
    identity: char.identity || '',
    profile: char.profile || ''
  }
  showEditor.value = true
}

// AI 智能生成：先组装 prompt 展示给用户
const handleAISuggest = async () => {
  aiLoading.value = true
  try {
    const res = await aiApi.suggest({
      project_id: projectId,
      suggest_type: 'character',
      hint: aiHint.value || undefined
    })
    // suggest 接口返回的是已组装好的 prompt，拆分 system/user
    // 但我们用 raw 字段获取原始 prompt
    if (res.raw) {
      // raw 是完整的 AI 返回文本，从中提取 prompt
      // 实际上 suggest 接口不返回 prompt 拆分，需要走另一个接口
    }
    // 简化：直接用 suggest 的结果填充
    if (res.data) {
      form.value.name = res.data.name || form.value.name
      form.value.role_type = res.data.role_type || form.value.role_type
      form.value.age = res.data.age || form.value.age
      form.value.identity = res.data.identity || form.value.identity
      form.value.profile = res.data.profile || form.value.profile
      ElMessage.success('AI已生成角色，可手动调整后保存')
    }
  } catch (error: any) {
    ElMessage.error(error?.message || 'AI生成失败')
  } finally {
    aiLoading.value = false
  }
}

// AI 流式生成：先预览 prompt，再流式输出
const handleAISuggestStream = async () => {
  // 构建 prompt
  const hint = aiHint.value ? `\n用户要求：${aiHint.value}` : ''
  const systemPrompt = '你是一位专业的小说角色设计师。请根据小说信息创建有深度的角色。严格按JSON格式返回。'
  const userPrompt = `小说：《${project.value?.name || ''}》 类型：${project.value?.genre || '未设置'}

已有角色：
${characters.value.map(c => `- ${c.name}（${c.role_type}，${c.identity || '未知'}）`).join('\n') || '暂无'}
${hint}

请创建一个新角色，严格按以下JSON格式返回：
{"name":"角色名","role_type":"main/supporting/minor","age":"年龄","identity":"身份","profile":"详细设定(200-400字)"}

要求：角色名有特色，身份与世界观一致，profile有细节。`

  promptData.value = { system: systemPrompt, user: userPrompt }
  showPromptEditor.value = true
}

// Prompt 确认后开始流式生成
const handlePromptConfirm = (data: { system: string; user: string }) => {
  showPromptEditor.value = false
  showStreamOutput.value = true

  // 等待组件挂载
  setTimeout(() => {
    streamRef.value?.startStreaming()

    const callbacks: StreamCallbacks = {
      onThinking: (text) => streamRef.value?.appendThinking(text),
      onContent: (text) => streamRef.value?.appendContent(text),
      onDone: () => streamRef.value?.setDone(),
      onError: (msg) => streamRef.value?.setError(msg),
    }

    streamController = aiStream({
      messages: [
        { role: 'system', content: data.system },
        { role: 'user', content: data.user },
      ],
      temperature: 0.8,
      max_tokens: 2000,
    }, callbacks)
  }, 100)
}

// 流式完成：解析 JSON 填入表单
const handleStreamComplete = (content: string) => {
  showStreamOutput.value = false
  try {
    // 尝试从内容中提取 JSON
    let jsonStr = content
    const match = content.match(/```(?:json)?\s*\n?(\{[\s\S]*?\})\s*```/)
    if (match) jsonStr = match[1]
    else {
      const braceMatch = content.match(/\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}/)
      if (braceMatch) jsonStr = braceMatch[0]
    }
    const data = JSON.parse(jsonStr)
    form.value.name = data.name || form.value.name
    form.value.role_type = data.role_type || form.value.role_type
    form.value.age = data.age || form.value.age
    form.value.identity = data.identity || form.value.identity
    form.value.profile = data.profile || form.value.profile
    ElMessage.success('AI已生成角色，可手动调整后保存')
  } catch {
    // JSON 解析失败，把内容放到 profile 里
    form.value.profile = content
    ElMessage.warning('AI返回内容格式异常，已填入简介，请手动调整')
  }
}

// 停止流式生成
const handleStreamStop = () => {
  streamController?.abort()
}

// 保存
const handleSave = async () => {
  if (!form.value.name) {
    ElMessage.warning('请输入角色名称')
    return
  }
  
  try {
    if (editingCharacter.value) {
      await api.put(`/characters/${editingCharacter.value.id}`, form.value)
      ElMessage.success('更新成功')
    } else {
      await api.post(`/projects/${projectId}/characters`, form.value)
      ElMessage.success('创建成功')
    }
    showEditor.value = false
    loadData()
  } catch (error) {
    ElMessage.error(error?.message || '保存失败')
  }
}

// 删除
const handleDelete = async (char: any) => {
  try {
    await ElMessageBox.confirm(`确定要删除角色「${char.name}」吗？`, '提示', { type: 'warning' })
    await api.delete(`/characters/${char.id}`)
    ElMessage.success('删除成功')
    loadData()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error?.message || '删除失败')
  }
}

// 获取角色类型标签
const getRoleTypeLabel = (type: string) => {
  return roleTypes.find(r => r.value === type)?.label || type
}

// 获取角色类型颜色
const getRoleTypeColor = (type: string) => {
  return roleTypes.find(r => r.value === type)?.color || '#909399'
}

// 按类型分组
const groupedCharacters = computed(() => {
  const groups: Record<string, any[]> = {
    main: [],
    supporting: [],
    minor: []
  }
  for (const char of characters.value) {
    if (groups[char.role_type]) {
      groups[char.role_type].push(char)
    }
  }
  return groups
})

onMounted(loadData)
</script>

<template>
  <div class="characters-page" v-loading="loading">
    <!-- 顶部导航 -->
    <div class="page-nav">
      <el-breadcrumb>
        <el-breadcrumb-item :to="{ path: '/projects' }">项目管理</el-breadcrumb-item>
        <el-breadcrumb-item :to="{ path: `/projects/${projectId}` }">{{ project?.name }}</el-breadcrumb-item>
        <el-breadcrumb-item>角色管理</el-breadcrumb-item>
      </el-breadcrumb>
    </div>
    
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <h1>👤 角色管理</h1>
        <el-tag>{{ characters.length }} 个角色</el-tag>
      </div>
      
      <div class="header-right">
        <el-button @click="router.push(`/projects/${projectId}`)">
          <el-icon><Back /></el-icon>
          返回项目
        </el-button>
        <el-button type="primary" @click="openCreate">
          <el-icon><Plus /></el-icon>
          添加角色
        </el-button>
      </div>
    </div>
    
    <!-- 空状态 -->
    <div v-if="characters.length === 0" class="empty-state">
      <div class="empty-icon">👥</div>
      <h2>开始创建你的角色</h2>
      <p>添加主角、配角，让你的故事人物鲜活起来</p>
      <el-button type="primary" size="large" @click="openCreate">
        创建第一个角色
      </el-button>
    </div>
    
    <!-- 角色列表（按类型） -->
    <div v-else class="characters-content">
      <!-- 主角 -->
      <div v-if="groupedCharacters.main.length > 0" class="role-section">
        <div class="section-header">
          <span class="section-icon">⭐</span>
          <h2>主角</h2>
          <el-tag type="primary">{{ groupedCharacters.main.length }}</el-tag>
        </div>
        
        <div class="characters-grid">
          <div
            v-for="char in groupedCharacters.main"
            :key="char.id"
            class="character-card main"
            @click="openEdit(char)"
          >
            <div class="char-avatar">👤</div>
            <div class="char-info">
              <h3>{{ char.name }}</h3>
              <p v-if="char.identity" class="char-identity">{{ char.identity }}</p>
              <p v-if="char.age" class="char-age">{{ char.age }}</p>
            </div>
            <div class="char-actions">
              <el-button link @click.stop="openEdit(char)">
                <el-icon><Edit /></el-icon>
              </el-button>
              <el-button link type="danger" @click.stop="handleDelete(char)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
        </div>
      </div>
      
      <!-- 配角 -->
      <div v-if="groupedCharacters.supporting.length > 0" class="role-section">
        <div class="section-header">
          <span class="section-icon">👥</span>
          <h2>配角</h2>
          <el-tag type="success">{{ groupedCharacters.supporting.length }}</el-tag>
        </div>
        
        <div class="characters-grid">
          <div
            v-for="char in groupedCharacters.supporting"
            :key="char.id"
            class="character-card"
            @click="openEdit(char)"
          >
            <div class="char-avatar">👤</div>
            <div class="char-info">
              <h3>{{ char.name }}</h3>
              <p v-if="char.identity" class="char-identity">{{ char.identity }}</p>
            </div>
            <div class="char-actions">
              <el-button link @click.stop="openEdit(char)">
                <el-icon><Edit /></el-icon>
              </el-button>
              <el-button link type="danger" @click.stop="handleDelete(char)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
        </div>
      </div>
      
      <!-- 龙套 -->
      <div v-if="groupedCharacters.minor.length > 0" class="role-section">
        <div class="section-header">
          <span class="section-icon">👤</span>
          <h2>龙套</h2>
          <el-tag>{{ groupedCharacters.minor.length }}</el-tag>
        </div>
        
        <div class="characters-grid">
          <div
            v-for="char in groupedCharacters.minor"
            :key="char.id"
            class="character-card minor"
            @click="openEdit(char)"
          >
            <div class="char-info">
              <h3>{{ char.name }}</h3>
              <p v-if="char.identity" class="char-identity">{{ char.identity }}</p>
            </div>
            <div class="char-actions">
              <el-button link @click.stop="openEdit(char)">
                <el-icon><Edit /></el-icon>
              </el-button>
              <el-button link type="danger" @click.stop="handleDelete(char)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
        </div>
      </div>
    </div>
    
    <!-- 编辑对话框 -->
    <el-dialog
      v-model="showEditor"
      :title="editingCharacter ? '编辑角色' : '创建角色'"
      width="70%"
      top="5vh"
    >
      <!-- AI 辅助区域（仅新建时显示） -->
      <div v-if="!editingCharacter" class="ai-assist">
        <el-input
          v-model="aiHint"
          placeholder="给AI一点提示，如：需要一个亦正亦邪的反派、一个温柔的女主角"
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
              @click="handleAISuggestStream"
            >
              🤖 AI生成
            </el-button>
          </template>
        </el-input>
      </div>

      <el-form :model="form" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="角色名称" required>
              <el-input v-model="form.name" placeholder="输入角色名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="角色类型" required>
              <el-select v-model="form.role_type" style="width: 100%">
                <el-option
                  v-for="type in roleTypes"
                  :key="type.value"
                  :label="type.label"
                  :value="type.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="年龄">
              <el-input v-model="form.age" placeholder="如：25岁" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="身份">
              <el-input v-model="form.identity" placeholder="如：天才程序员" />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-form-item label="角色简介">
          <el-input
            v-model="form.profile"
            type="textarea"
            :rows="8"
            placeholder="描述角色的外貌、性格、背景故事..."
          />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showEditor = false">取消</el-button>
        <el-button type="primary" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>

    <!-- Prompt 编辑面板 -->
    <PromptEditor
      v-model:visible="showPromptEditor"
      :system-prompt="promptData.system"
      :user-prompt="promptData.user"
      title="📝 角色生成 Prompt"
      @confirm="handlePromptConfirm"
    />

    <!-- 流式输出面板 -->
    <StreamOutput
      ref="streamRef"
      v-model:visible="showStreamOutput"
      title="🤖 AI 生成角色"
      @complete="handleStreamComplete"
      @stop="handleStreamStop"
    />
  </div>
</template>

<style scoped lang="scss">
.characters-page {
  max-width: 1200px;
  margin: 0 auto;
}

.page-nav {
  margin-bottom: 20px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 32px;
  
  .header-left {
    display: flex;
    align-items: center;
    gap: 16px;
    
    h1 {
      margin: 0;
      font-size: 28px;
    }
  }
  
  .header-right {
    display: flex;
    gap: 12px;
  }
}

.empty-state {
  text-align: center;
  padding: 80px 0;
  background: #fff;
  border-radius: 12px;
  
  .empty-icon {
    font-size: 80px;
    margin-bottom: 24px;
  }
  
  h2 {
    margin: 0 0 12px 0;
  }
  
  p {
    color: #909399;
    margin-bottom: 32px;
  }
}

.characters-content {
  display: flex;
  flex-direction: column;
  gap: 32px;
}

.role-section {
  background: #fff;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
}

.section-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 1px solid #f0f0f0;
  
  .section-icon {
    font-size: 28px;
  }
  
  h2 {
    margin: 0;
    font-size: 20px;
  }
}

.characters-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
}

.character-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  background: #f8f9fa;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  
  &:hover {
    background: #ecf5ff;
    transform: translateY(-2px);
  }
  
  &.main {
    border-left: 4px solid #409eff;
  }
  
  &.minor {
    .char-avatar {
      font-size: 24px;
    }
  }
}

.char-avatar {
  font-size: 36px;
}

.char-info {
  flex: 1;
  
  h3 {
    margin: 0 0 4px 0;
    font-size: 16px;
  }
  
  .char-identity {
    margin: 0;
    color: #606266;
    font-size: 14px;
  }
  
  .char-age {
    margin: 4px 0 0 0;
    color: #909399;
    font-size: 12px;
  }
}

.char-actions {
  display: flex;
  gap: 4px;
}

.ai-assist {
  margin-bottom: 20px;
  padding: 16px;
  background: linear-gradient(135deg, #f5f3ff 0%, #ede9fe 100%);
  border-radius: 8px;
  border: 1px solid #ddd6fe;
}
</style>
