<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/client'

const route = useRoute()
const router = useRouter()
const projectId = Number(route.params.id)

const project = ref<any>(null)
const chapters = ref<any[]>([])
const loading = ref(false)
const showGenerateDialog = ref(false)
const generating = ref(false)
const generatingChapter = ref('')

// 生成设置
const generateForm = ref({
  chapter_number: 0,
  title: '',
  outline: '',
  use_ai: true
})

// 加载数据
const loadData = async () => {
  loading.value = true
  try {
    const [projectRes, chaptersRes] = await Promise.all([
      api.get(`/projects/${projectId}`),
      api.get(`/projects/${projectId}/chapters`)
    ])
    project.value = projectRes
    chapters.value = chaptersRes
  } catch (error) {
    ElMessage.error('加载数据失败')
  } finally {
    loading.value = false
  }
}

// 打开生成对话框
const openGenerate = () => {
  const nextChapter = chapters.value.length > 0 
    ? Math.max(...chapters.value.map(c => c.chapter_number)) + 1 
    : 1
  
  generateForm.value = {
    chapter_number: nextChapter,
    title: '',
    outline: '',
    use_ai: true
  }
  showGenerateDialog.value = true
}

// 生成章节
const handleGenerate = async () => {
  if (!generateForm.value.title) {
    ElMessage.warning('请输入章节标题')
    return
  }
  
  generating.value = true
  generatingChapter.value = `正在生成第${generateForm.value.chapter_number}章...`
  
  try {
    const result = await api.post(`/projects/${projectId}/chapters/generate`, generateForm.value)
    ElMessage.success('章节生成成功')
    showGenerateDialog.value = false
    loadData()
  } catch (error) {
    ElMessage.error('生成失败')
  } finally {
    generating.value = false
    generatingChapter.value = ''
  }
}

// 编辑章节
const editChapter = (chapter: any) => {
  router.push(`/projects/${projectId}/chapters/${chapter.id}`)
}

// 删除章节
const handleDelete = async (chapter: any) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除第${chapter.chapter_number}章「${chapter.title}」吗？`,
      '警告',
      { type: 'warning' }
    )
    
    await api.delete(`/chapters/${chapter.id}`)
    ElMessage.success('删除成功')
    loadData()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error('删除失败')
  }
}

// 获取状态标签
const getStatusTag = (status: string) => {
  const statusMap: Record<string, { label: string; type: string }> = {
    'draft': { label: '草稿', type: 'info' },
    'completed': { label: '已完成', type: 'success' },
    'published': { label: '已发布', type: '' }
  }
  return statusMap[status] || { label: status, type: 'info' }
}

// 计算总字数
const totalWords = computed(() => {
  return chapters.value.reduce((sum, ch) => sum + (ch.word_count || 0), 0)
})

onMounted(loadData)
</script>

<template>
  <div class="chapter-list-page" v-loading="loading">
    <!-- 顶部导航 -->
    <div class="page-nav">
      <el-breadcrumb>
        <el-breadcrumb-item :to="{ path: '/projects' }">项目管理</el-breadcrumb-item>
        <el-breadcrumb-item :to="{ path: `/projects/${projectId}` }">{{ project?.name }}</el-breadcrumb-item>
        <el-breadcrumb-item>章节管理</el-breadcrumb-item>
      </el-breadcrumb>
    </div>
    
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <h1>📖 章节管理</h1>
        <el-tag>{{ chapters.length }} 章</el-tag>
        <el-tag type="info">共 {{ totalWords.toLocaleString() }} 字</el-tag>
      </div>
      
      <div class="header-right">
        <el-button @click="router.push(`/projects/${projectId}`)">
          <el-icon><Back /></el-icon>
          返回项目
        </el-button>
        <el-button type="primary" @click="openGenerate">
          <el-icon><MagicStick /></el-icon>
          AI生成章节
        </el-button>
      </div>
    </div>
    
    <!-- 空状态 -->
    <div v-if="chapters.length === 0" class="empty-state">
      <div class="empty-icon">📝</div>
      <h2>开始创作你的故事</h2>
      <p>使用AI生成第一章，或手动创建章节</p>
      <el-button type="primary" size="large" @click="openGenerate">
        <el-icon><MagicStick /></el-icon>
        AI生成第一章
      </el-button>
    </div>
    
    <!-- 章节列表 -->
    <div v-else class="chapters-content">
      <div class="chapters-grid">
        <div
          v-for="chapter in chapters"
          :key="chapter.id"
          class="chapter-card"
          @click="editChapter(chapter)"
        >
          <div class="chapter-header">
            <div class="chapter-number">第{{ chapter.chapter_number }}章</div>
            <el-tag :type="getStatusTag(chapter.status).type" size="small">
              {{ getStatusTag(chapter.status).label }}
            </el-tag>
          </div>
          
          <h3 class="chapter-title">{{ chapter.title || '未命名章节' }}</h3>
          
          <div class="chapter-meta">
            <span class="meta-item">
              <el-icon><Document /></el-icon>
              {{ (chapter.word_count || 0).toLocaleString() }} 字
            </span>
            <span class="meta-item" v-if="chapter.created_at">
              <el-icon><Calendar /></el-icon>
              {{ new Date(chapter.created_at).toLocaleDateString() }}
            </span>
          </div>
          
          <div class="chapter-preview" v-if="chapter.content">
            {{ chapter.content.substring(0, 100) }}...
          </div>
          
          <div class="chapter-actions">
            <el-button link type="primary" @click.stop="editChapter(chapter)">
              <el-icon><Edit /></el-icon>
              编辑
            </el-button>
            <el-button link type="danger" @click.stop="handleDelete(chapter)">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </div>
        </div>
        
        <!-- 添加新章节卡片 -->
        <div class="chapter-card add-card" @click="openGenerate">
          <el-icon :size="48"><Plus /></el-icon>
          <span>添加新章节</span>
        </div>
      </div>
    </div>
    
    <!-- 生成对话框 -->
    <el-dialog
      v-model="showGenerateDialog"
      title="AI生成章节"
      width="600px"
      :close-on-click-modal="!generating"
    >
      <el-form :model="generateForm" label-width="100px">
        <el-form-item label="章节号">
          <el-input-number v-model="generateForm.chapter_number" :min="1" />
        </el-form-item>
        
        <el-form-item label="章节标题" required>
          <el-input v-model="generateForm.title" placeholder="输入章节标题" />
        </el-form-item>
        
        <el-form-item label="章节大纲">
          <el-input
            v-model="generateForm.outline"
            type="textarea"
            :rows="4"
            placeholder="描述本章的主要内容和情节发展..."
          />
        </el-form-item>
        
        <el-form-item label="使用AI">
          <el-switch v-model="generateForm.use_ai" />
          <span class="form-tip">AI会根据世界观和角色自动生成内容</span>
        </el-form-item>
      </el-form>
      
      <!-- 生成进度 -->
      <div v-if="generating" class="generating-progress">
        <el-icon class="is-loading"><Loading /></el-icon>
        <span>{{ generatingChapter }}</span>
      </div>
      
      <template #footer>
        <el-button @click="showGenerateDialog = false" :disabled="generating">取消</el-button>
        <el-button type="primary" @click="handleGenerate" :loading="generating">
          {{ generating ? '生成中...' : '开始生成' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped lang="scss">
.chapter-list-page {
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

.chapters-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 20px;
}

.chapter-card {
  background: #fff;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
  cursor: pointer;
  transition: all 0.3s;
  
  &:hover {
    transform: translateY(-4px);
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.1);
  }
  
  &.add-card {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    min-height: 200px;
    border: 2px dashed #dcdfe6;
    background: #fafafa;
    color: #909399;
    
    &:hover {
      border-color: #409eff;
      color: #409eff;
      background: #ecf5ff;
    }
    
    span {
      margin-top: 12px;
      font-size: 16px;
    }
  }
}

.chapter-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  
  .chapter-number {
    font-size: 14px;
    color: #909399;
    font-weight: 600;
  }
}

.chapter-title {
  margin: 0 0 16px 0;
  font-size: 18px;
}

.chapter-meta {
  display: flex;
  gap: 16px;
  margin-bottom: 12px;
  
  .meta-item {
    display: flex;
    align-items: center;
    gap: 4px;
    font-size: 13px;
    color: #606266;
  }
}

.chapter-preview {
  color: #909399;
  font-size: 14px;
  line-height: 1.6;
  margin-bottom: 16px;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.chapter-actions {
  display: flex;
  gap: 12px;
  border-top: 1px solid #f0f0f0;
  padding-top: 12px;
}

.generating-progress {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 16px;
  background: #ecf5ff;
  border-radius: 8px;
  margin-top: 16px;
  color: #409eff;
}

.form-tip {
  margin-left: 12px;
  font-size: 12px;
  color: #909399;
}
</style>
