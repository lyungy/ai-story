<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/client'

const route = useRoute()
const router = useRouter()
const projectId = route.params.projectId
const chapterId = route.params.chapterId

const project = ref(null)
const chapter = ref(null)
const characters = ref([])
const foreshadowing = ref([])
const templates = ref([])
const loading = ref(true)
const generating = ref(false)
const showPreview = ref(false)
const showContextPanel = ref(false)
const showPromptPreview = ref(false)
const promptPreviewData = ref(null)

// 加载数据
const loadData = async () => {
  loading.value = true
  try {
    const [projectData, chapterData, charactersData, foreshadowingData, templatesData] = await Promise.all([
      api.get(`/projects/${projectId}`),
      api.get(`/chapters/${chapterId}`),
      api.get(`/projects/${projectId}/characters`),
      api.get(`/projects/${projectId}/foreshadowing`),
      api.get('/templates', { params: { category: 'prompt' } })
    ])
    
    project.value = projectData
    chapter.value = chapterData
    characters.value = charactersData
    foreshadowing.value = foreshadowingData
    templates.value = templatesData
  } catch (error) {
    ElMessage.error('加载数据失败')
    console.error(error)
  } finally {
    loading.value = false
  }
}

// 保存章节
const handleSave = async () => {
  try {
    await api.put(`/chapters/${chapterId}`, {
      title: chapter.value.title,
      content: chapter.value.content
    })
    ElMessage.success('保存成功')
  } catch (error) {
    ElMessage.error('保存失败')
  }
}

// 使用完整Prompt组装的AI生成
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
        confirmButtonText: '生成',
        cancelButtonText: '取消',
        inputType: 'textarea',
        inputPlaceholder: '可选：添加特殊要求...',
        inputValue: type === 'continue' ? '从上一章结尾自然衔接，继续写下去' : ''
      }
    )
    
    if (userInput === undefined) return
    
    generating.value = true
    ElMessage.info('正在组装上下文并生成，请稍候...')
    
    // 调用新的章节生成接口
    const result = await api.post('/ai/ai/generate-chapter', {
      project_id: parseInt(projectId),
      chapter_id: parseInt(chapterId),
      provider: 'MiMo',
      model: 'mimo-v2.5-pro',
      user_input: userInput,
      preview_only: false
    })
    
    if (result.success && result.content) {
      if (type === 'continue') {
        chapter.value.content = (chapter.value.content || '') + '\n\n' + result.content
      } else {
        chapter.value.content = result.content
      }
      ElMessage.success(`生成完成！使用了 ${result.prompt?.metadata?.char_count || '?'} 字符上下文`)
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('生成失败: ' + (error.message || error))
    }
  } finally {
    generating.value = false
  }
}

// 预览Prompt（不调用AI）
const handlePreviewPrompt = async () => {
  try {
    generating.value = true
    
    const result = await api.post('/ai/ai/preview-prompt', {
      project_id: parseInt(projectId),
      chapter_id: parseInt(chapterId),
      provider: 'MiMo',
      model: 'mimo-v2.5-pro',
      preview_only: true
    })
    
    if (result.success) {
      promptPreviewData.value = result.data
      showPromptPreview.value = true
    }
  } catch (error) {
    ElMessage.error('预览失败')
  } finally {
    generating.value = false
  }
}

// 简单模式AI生成（保留旧接口兼容）
const handleSimpleGenerate = async () => {
  try {
    const { value: input } = await ElMessageBox.prompt(
      '请输入提示词：',
      'AI生成（简单模式）',
      {
        confirmButtonText: '生成',
        cancelButtonText: '取消',
        inputType: 'textarea',
      }
    )
    
    if (input === undefined) return
    
    generating.value = true
    
    const result = await api.post('/ai/ai/generate', {
      provider: 'MiMo',
      model: 'mimo-v2.5-pro',
      prompt: input,
      max_tokens: 4000
    })
    
    if (result.content) {
      chapter.value.content = result.content
      ElMessage.success('生成完成')
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('生成失败')
    }
  } finally {
    generating.value = false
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
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

// 记录情节进展
const handleRecordProgress = async () => {
  try {
    const { value: formData } = await ElMessageBox.prompt(
      '记录本章的关键事件和变化...',
      '记录情节进展',
      {
        confirmButtonText: '保存',
        cancelButtonText: '取消',
        inputType: 'textarea'
      }
    )
    
    if (!formData) return
    
    await api.post(`/projects/${projectId}/plot-progress`, {
      chapter_id: parseInt(chapterId),
      core_event: formData
    })
    
    ElMessage.success('情节进展已记录')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('记录失败')
    }
  }
}

// 计算字数
const wordCount = computed(() => {
  return chapter.value?.content?.length || 0
})

// 获取角色颜色
const getRoleColor = (type) => {
  const colors = { main: '#409eff', supporting: '#67c23a', minor: '#909399' }
  return colors[type] || '#909399'
}

// 获取伏笔状态
const getFSStatus = (status) => {
  const map = { active: '待回收', resolved: '已回收', abandoned: '已放弃' }
  return map[status] || status
}

onMounted(loadData)
</script>

<template>
  <div class="editor-page" v-loading="loading">
    <!-- 顶部工具栏 -->
    <div class="toolbar">
      <div class="toolbar-left">
        <el-button @click="router.push(`/projects/${projectId}`)">
          <el-icon><ArrowLeft /></el-icon>
          返回工作台
        </el-button>
        
        <el-divider direction="vertical" />
        
        <span class="chapter-info" v-if="chapter">
          第{{ chapter.chapter_number }}章
          <el-input 
            v-model="chapter.title" 
            placeholder="章节标题"
            style="width: 200px; margin-left: 10px;"
          />
        </span>
        
        <el-tag 
          v-if="chapter"
          :type="chapter.status === 'completed' ? 'success' : 'info'"
          style="margin-left: 10px;"
        >
          {{ chapter.status === 'completed' ? '已完成' : '草稿' }}
        </el-tag>
      </div>
      
      <div class="toolbar-right">
        <span class="word-count">{{ wordCount }} 字</span>
        
        <el-button-group>
          <el-button 
            type="primary" 
            @click="handleAIGenerate('generate')"
            :loading="generating"
          >
            <el-icon><MagicStick /></el-icon>
            AI生成（完整）
          </el-button>
          <el-button 
            @click="handleAIGenerate('continue')"
            :loading="generating"
          >
            <el-icon><Right /></el-icon>
            续写
          </el-button>
        </el-button-group>
        
        <el-dropdown>
          <el-button>
            更多AI选项
            <el-icon><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item @click="handlePreviewPrompt">
                🔍 预览Prompt上下文
              </el-dropdown-item>
              <el-dropdown-item @click="handleSimpleGenerate">
                ⚡ 简单模式生成
              </el-dropdown-item>
              <el-dropdown-item divided @click="handleAIGenerate('rewrite')">
                ✏️ 重写段落
              </el-dropdown-item>
              <el-dropdown-item @click="handleAIGenerate('dialogue')">
                💬 生成对话
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        
        <el-button @click="showContextPanel = !showContextPanel">
          <el-icon><InfoFilled /></el-icon>
          侧边栏
        </el-button>
        
        <el-button @click="showPreview = !showPreview">
          <el-icon><View /></el-icon>
          预览
        </el-button>
        
        <el-button type="success" @click="handleSave">
          <el-icon><Check /></el-icon>
          保存
        </el-button>
        
        <el-dropdown>
          <el-button>
            操作
            <el-icon><ArrowDown /></el-icon>
          </el-button>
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
    
    <!-- 主编辑区 -->
    <div class="editor-main">
      <!-- 左侧上下文面板 -->
      <div class="context-panel" v-show="showContextPanel">
        <el-card class="panel-card">
          <template #header>
            <span>👥 角色参考</span>
          </template>
          <div class="character-list">
            <div v-for="char in characters" :key="char.id" class="char-item">
              <el-avatar :size="28" :style="{ background: getRoleColor(char.role_type) }">
                {{ char.name[0] }}
              </el-avatar>
              <div class="char-info">
                <div class="char-name">{{ char.name }}</div>
                <div class="char-identity">{{ char.identity }}</div>
              </div>
            </div>
          </div>
        </el-card>
        
        <el-card class="panel-card">
          <template #header>
            <span>🔮 伏笔提醒</span>
          </template>
          <div class="foreshadowing-list">
            <div v-for="f in foreshadowing" :key="f.id" class="fs-item">
              <div class="fs-code">{{ f.code }}</div>
              <div class="fs-desc">{{ f.description }}</div>
              <el-tag size="small" :type="f.status === 'active' ? 'warning' : 'success'">
                {{ getFSStatus(f.status) }}
              </el-tag>
            </div>
          </div>
        </el-card>
      </div>
      
      <!-- 编辑器 -->
      <div class="editor-container" v-if="chapter">
        <div v-if="!showPreview" class="editor-wrapper">
          <el-input
            v-model="chapter.content"
            type="textarea"
            :autosize="{ minRows: 30 }"
            placeholder="开始写作..."
            class="editor-textarea"
          />
        </div>
        
        <!-- 预览 -->
        <div v-else class="preview-wrapper">
          <div class="preview-content">
            <h1>第{{ chapter.chapter_number }}章 {{ chapter.title }}</h1>
            <div class="preview-text" v-html="chapter.content?.replace(/\n/g, '<br>')"></div>
          </div>
        </div>
      </div>
    </div>
    
    <!-- Prompt预览对话框 -->
    <el-dialog
      v-model="showPromptPreview"
      title="Prompt上下文预览"
      width="80%"
      top="5vh"
    >
      <div v-if="promptPreviewData" class="prompt-preview">
        <el-alert type="info" :closable="false" style="margin-bottom: 20px;">
          <template #title>
            上下文统计：{{ promptPreviewData.metadata?.char_count }} 字符，约 {{ promptPreviewData.metadata?.token_estimate }} tokens
            | 包含：{{ promptPreviewData.metadata?.included_sections?.join(', ') }}
          </template>
        </el-alert>
        
        <el-tabs>
          <el-tab-pane label="System Prompt">
            <pre class="prompt-content">{{ promptPreviewData.system }}</pre>
          </el-tab-pane>
          <el-tab-pane label="User Prompt">
            <pre class="prompt-content">{{ promptPreviewData.user }}</pre>
          </el-tab-pane>
        </el-tabs>
      </div>
    </el-dialog>
  </div>
</template>

<style scoped lang="scss">
.editor-page {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: #fff;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 20px;
  border-bottom: 1px solid #ebeef5;
  background: #fafafa;
  
  .toolbar-left {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  
  .toolbar-right {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  
  .word-count {
    color: #909399;
    font-size: 14px;
  }
}

.editor-main {
  flex: 1;
  display: flex;
  overflow: hidden;
}

.context-panel {
  width: 280px;
  border-right: 1px solid #ebeef5;
  overflow-y: auto;
  padding: 15px;
  background: #f5f7fa;
  
  .panel-card {
    margin-bottom: 15px;
  }
}

.character-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.char-item {
  display: flex;
  align-items: center;
  gap: 8px;
  
  .char-info {
    .char-name {
      font-weight: 500;
      font-size: 14px;
    }
    
    .char-identity {
      font-size: 12px;
      color: #909399;
    }
  }
}

.foreshadowing-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.fs-item {
  padding: 10px;
  background: #fff;
  border-radius: 4px;
  
  .fs-code {
    font-weight: bold;
    color: #e6a23c;
    margin-bottom: 5px;
  }
  
  .fs-desc {
    font-size: 13px;
    color: #606266;
    margin-bottom: 5px;
  }
}

.editor-container {
  flex: 1;
  overflow-y: auto;
  padding: 30px;
}

.editor-wrapper {
  max-width: 800px;
  margin: 0 auto;
  
  :deep(.el-textarea__inner) {
    font-size: 16px;
    line-height: 1.8;
    border: none;
    box-shadow: none;
    padding: 0;
    
    &:focus {
      box-shadow: none;
    }
  }
}

.preview-wrapper {
  max-width: 800px;
  margin: 0 auto;
}

.preview-content {
  h1 {
    text-align: center;
    margin-bottom: 30px;
    color: #303133;
  }
  
  .preview-text {
    font-size: 16px;
    line-height: 2;
    color: #303133;
  }
}

.prompt-preview {
  .prompt-content {
    background: #f5f7fa;
    padding: 20px;
    border-radius: 4px;
    font-family: 'Courier New', Courier, monospace;
    font-size: 13px;
    line-height: 1.6;
    white-space: pre-wrap;
    word-wrap: break-word;
    max-height: 500px;
    overflow-y: auto;
  }
}
</style>
