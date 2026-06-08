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
const worldItems = ref<any[]>([])
const loading = ref(false)
const showEditor = ref(false)
const editingItem = ref<any>(null)
const aiLoading = ref(false)
const aiHint = ref('')
const showPromptEditor = ref(false)
const showStreamOutput = ref(false)
const promptData = ref({ system: '', user: '' })
const streamRef = ref<InstanceType<typeof StreamOutput> | null>(null)
let streamController: AbortController | null = null

// 表单
const form = ref({
  category: 'basics',
  title: '',
  content: '',
  is_core: false
})

const categories = [
  { value: 'basics', label: '基础设定', icon: '📋' },
  { value: 'rules', label: '核心规则', icon: '📜' },
  { value: 'society', label: '社会结构', icon: '🏛️' },
  { value: 'locations', label: '地点', icon: '🏰' },
  { value: 'organizations', label: '组织', icon: '🏢' },
  { value: 'items', label: '物品', icon: '⚔️' },
  { value: 'magic', label: '能力体系', icon: '✨' },
  { value: 'history', label: '历史', icon: '📚' },
  { value: 'races', label: '种族/群体', icon: '👥' },
  { value: 'other', label: '其他', icon: '📌' }
]

// 加载数据
const loadData = async () => {
  loading.value = true
  try {
    const [projectRes, itemsRes] = await Promise.all([
      api.get(`/projects/${projectId}`),
      api.get(`/projects/${projectId}/worldbuilding`)
    ])
    project.value = projectRes
    worldItems.value = itemsRes
  } catch (error) {
    ElMessage.error(error?.message || '加载数据失败')
  } finally {
    loading.value = false
  }
}

// 打开创建对话框
const openCreate = () => {
  editingItem.value = null
  form.value = { category: 'basics', title: '', content: '', is_core: false }
  showEditor.value = true
}

// 打开编辑对话框
const openEdit = (item: any) => {
  editingItem.value = item
  form.value = {
    category: item.category,
    title: item.title,
    content: item.content || '',
    is_core: item.is_core
  }
  showEditor.value = true
}

// AI 流式生成：先预览 prompt，再流式输出
const handleAISuggestStream = async () => {
  const hint = aiHint.value ? `\n用户要求：${aiHint.value}` : ''
  const existing = worldItems.value.map((w: any) => `- [${w.category}] ${w.title}: ${(w.content || '').substring(0, 80)}`).join('\n') || '暂无'

  promptData.value = {
    system: '你是一位专业的小说世界观架构师。请根据小说信息创建世界观设定。严格按JSON格式返回。',
    user: `小说：《${project.value?.name || ''}》 类型：${project.value?.genre || '未设置'}
简介：${project.value?.description || '暂无'}

已有世界观：
${existing}
${hint}

请创建一条新的世界观设定，严格按以下JSON格式返回：
{"category":"basics/rules/society/locations/organizations/items/magic/history/races/other","title":"标题","content":"详细内容(150-300字)","is_core":true/false}

要求：与已有设定不重复不矛盾，内容具体有画面感。`,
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
      temperature: 0.8,
      max_tokens: 2000,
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
    let jsonStr = content
    const match = content.match(/```(?:json)?\s*\n?(\{[\s\S]*?\})\s*```/)
    if (match) jsonStr = match[1]
    else { const b = content.match(/\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}/); if (b) jsonStr = b[0] }
    const data = JSON.parse(jsonStr)
    form.value.category = data.category || form.value.category
    form.value.title = data.title || form.value.title
    form.value.content = data.content || form.value.content
    form.value.is_core = data.is_core ?? form.value.is_core
    ElMessage.success('AI已生成世界观设定，可手动调整后保存')
  } catch {
    form.value.content = content
    ElMessage.warning('AI返回内容格式异常，已填入内容，请手动调整')
  }
}

const handleStreamStop = () => streamController?.abort()

// 保存
const handleSave = async () => {
  if (!form.value.title) {
    ElMessage.warning('请输入标题')
    return
  }
  
  try {
    if (editingItem.value) {
      await api.put(`/worldbuilding/${editingItem.value.id}`, form.value)
      ElMessage.success('更新成功')
    } else {
      await api.post(`/projects/${projectId}/worldbuilding`, form.value)
      ElMessage.success('创建成功')
    }
    showEditor.value = false
    loadData()
  } catch (error) {
    ElMessage.error(error?.message || '保存失败')
  }
}

// 删除
const handleDelete = async (item: any) => {
  try {
    await ElMessageBox.confirm('确定要删除此设定吗？', '提示', { type: 'warning' })
    await api.delete(`/worldbuilding/${item.id}`)
    ElMessage.success('删除成功')
    loadData()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error?.message || '删除失败')
  }
}

// 获取分类图标
const getCategoryIcon = (category: string) => {
  return categories.find(c => c.value === category)?.icon || '📌'
}

// 获取分类标签
const getCategoryLabel = (category: string) => {
  return categories.find(c => c.value === category)?.label || category
}

// 按分类分组
const groupedItems = computed(() => {
  const groups: Record<string, any[]> = {}
  for (const item of worldItems.value) {
    if (!groups[item.category]) {
      groups[item.category] = []
    }
    groups[item.category].push(item)
  }
  return groups
})

onMounted(loadData)
</script>

<template>
  <div class="worldbuilding-page" v-loading="loading">
    <!-- 顶部导航 -->
    <div class="page-nav">
      <el-breadcrumb>
        <el-breadcrumb-item :to="{ path: '/projects' }">小说管理</el-breadcrumb-item>
        <el-breadcrumb-item :to="{ path: `/projects/${projectId}` }">{{ project?.name }}</el-breadcrumb-item>
        <el-breadcrumb-item>世界观设定</el-breadcrumb-item>
      </el-breadcrumb>
    </div>
    
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <h1>🌍 世界观设定</h1>
        <el-tag>{{ worldItems.length }} 项设定</el-tag>
      </div>
      
      <div class="header-right">
        <el-button @click="router.push(`/projects/${projectId}`)">
          <el-icon><Back /></el-icon>
          返回小说
        </el-button>
        <el-button type="primary" @click="openCreate">
          <el-icon><Plus /></el-icon>
          添加设定
        </el-button>
      </div>
    </div>
    
    <!-- 空状态 -->
    <div v-if="worldItems.length === 0" class="empty-state">
      <div class="empty-icon">🌍</div>
      <h2>开始构建你的世界观</h2>
      <p>添加世界规则、地点、组织等设定，让故事更有深度</p>
      <el-button type="primary" size="large" @click="openCreate">
        添加第一个设定
      </el-button>
    </div>
    
    <!-- 设定列表（按分类） -->
    <div v-else class="world-content">
      <div v-for="(items, category) in groupedItems" :key="category" class="category-section">
        <div class="category-header">
          <span class="category-icon">{{ getCategoryIcon(category) }}</span>
          <h2>{{ getCategoryLabel(category) }}</h2>
          <el-tag>{{ items.length }}</el-tag>
        </div>
        
        <div class="items-grid">
          <div
            v-for="item in items"
            :key="item.id"
            class="item-card"
            @click="openEdit(item)"
          >
            <div class="item-header">
              <h3>{{ item.title }}</h3>
              <el-tag v-if="item.is_core" type="warning" size="small">核心</el-tag>
            </div>
            
            <p class="item-content">{{ item.content?.substring(0, 150) }}{{ item.content?.length > 150 ? '...' : '' }}</p>
            
            <div class="item-actions">
              <el-button link type="primary" @click.stop="openEdit(item)">
                <el-icon><Edit /></el-icon>
                编辑
              </el-button>
              <el-button link type="danger" @click.stop="handleDelete(item)">
                <el-icon><Delete /></el-icon>
                删除
              </el-button>
            </div>
          </div>
        </div>
      </div>
    </div>
    
    <!-- 编辑对话框 -->
    <el-dialog
      v-model="showEditor"
      :title="editingItem ? '编辑设定' : '添加设定'"
      width="70%"
      top="5vh"
    >
      <!-- AI 辅助区域（仅新建时显示） -->
      <div v-if="!editingItem" class="ai-assist">
        <el-input
          v-model="aiHint"
          placeholder="给AI一点提示，如：需要一个繁华的未来都市、一套完整的魔法体系"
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
            <el-form-item label="分类" required>
              <el-select v-model="form.category" style="width: 100%">
                <el-option
                  v-for="cat in categories"
                  :key="cat.value"
                  :label="`${cat.icon} ${cat.label}`"
                  :value="cat.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="核心设定">
              <el-switch v-model="form.is_core" />
              <span class="form-tip">核心设定会在AI生成时优先参考</span>
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-form-item label="标题" required>
          <el-input v-model="form.title" placeholder="设定名称" />
        </el-form-item>
        
        <el-form-item label="内容" required>
          <el-input
            v-model="form.content"
            type="textarea"
            :rows="12"
            placeholder="详细描述这项设定..."
          />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showEditor = false">取消</el-button>
        <el-button type="primary" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>

    <PromptEditor
      v-model:visible="showPromptEditor"
      :system-prompt="promptData.system"
      :user-prompt="promptData.user"
      title="📝 世界观生成 Prompt"
      @confirm="handlePromptConfirm"
    />

    <StreamOutput
      ref="streamRef"
      v-model:visible="showStreamOutput"
      title="🤖 AI 生成世界观"
      @complete="handleStreamComplete"
      @stop="handleStreamStop"
    />
  </div>
</template>

<style scoped lang="scss">
.worldbuilding-page {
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

.world-content {
  display: flex;
  flex-direction: column;
  gap: 32px;
}

.category-section {
  background: #fff;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
}

.category-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 1px solid #f0f0f0;
  
  .category-icon {
    font-size: 28px;
  }
  
  h2 {
    margin: 0;
    font-size: 20px;
  }
}

.items-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 16px;
}

.item-card {
  padding: 20px;
  background: #f8f9fa;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  
  &:hover {
    background: #ecf5ff;
    transform: translateY(-2px);
  }
}

.item-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  
  h3 {
    margin: 0;
    font-size: 16px;
  }
}

.item-content {
  color: #606266;
  font-size: 14px;
  line-height: 1.6;
  margin-bottom: 16px;
}

.item-actions {
  display: flex;
  gap: 12px;
}

.form-tip {
  margin-left: 12px;
  font-size: 12px;
  color: #909399;
}

.ai-assist {
  margin-bottom: 20px;
  padding: 16px;
  background: linear-gradient(135deg, #f5f3ff 0%, #ede9fe 100%);
  border-radius: 8px;
  border: 1px solid #ddd6fe;
}
</style>
