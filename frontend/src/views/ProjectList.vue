<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/client'

const router = useRouter()
const projects = ref<any[]>([])
const loading = ref(false)
const showCreateDialog = ref(false)

// 创建项目表单
const createForm = ref({
  name: '',
  genre: '玄幻',
  description: '',
  target_word_count: 10000,
  use_template: true
})

const genreOptions = [
  '玄幻', '仙侠', '都市', '科幻', '悬疑', '历史', '言情', '武侠', '奇幻', '其他'
]

// 加载项目列表
const loadProjects = async () => {
  loading.value = true
  try {
    projects.value = await api.get('/projects')
  } catch (error) {
    ElMessage.error(error?.message || '加载项目失败')
  } finally {
    loading.value = false
  }
}

// 快速创建项目
const handleQuickCreate = async () => {
  if (!createForm.value.name) {
    ElMessage.warning('请输入项目名称')
    return
  }
  
  try {
    const result = await api.post('/workflow/quick-start', createForm.value)
    ElMessage.success(result.message)
    showCreateDialog.value = false
    
    // 跳转到新项目
    router.push(`/projects/${result.project_id}`)
  } catch (error) {
    ElMessage.error(error?.message || '创建失败')
  }
}

// 删除项目
const handleDelete = async (project: any) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除项目「${project.name}」吗？此操作不可恢复！`,
      '警告',
      { type: 'warning', confirmButtonText: '确定删除', cancelButtonText: '取消' }
    )
    
    await api.delete(`/projects/${project.id}/full?confirm=true`)
    ElMessage.success('删除成功')
    loadProjects()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error(error?.message || '删除失败')
    }
  }
}

// 获取进度百分比
const getProgress = (project: any) => {
  if (!project.target_word_count) return 0
  return Math.min(((project.current_word_count || 0) / project.target_word_count * 100), 100)
}

// 获取进度状态
const getProgressStatus = (percent: number) => {
  if (percent >= 100) return 'success'
  if (percent >= 60) return ''
  if (percent >= 30) return 'warning'
  return 'exception'
}

onMounted(loadProjects)
</script>

<template>
  <div class="project-list-page">
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <h1>📖 我的小说</h1>
        <span class="project-count">{{ projects.length }} 个项目</span>
      </div>
      
      <el-button type="primary" size="large" @click="showCreateDialog = true">
        <el-icon><Plus /></el-icon>
        创建新小说
      </el-button>
    </div>
    
    <!-- 空状态 -->
    <div v-if="!loading && projects.length === 0" class="empty-state">
      <div class="empty-icon">📚</div>
      <h2>开始你的创作之旅</h2>
      <p>创建你的第一部小说，让AI助你一臂之力</p>
      <el-button type="primary" size="large" @click="showCreateDialog = true">
        立即开始
      </el-button>
    </div>
    
    <!-- 项目列表 -->
    <div v-else class="projects-grid" v-loading="loading">
      <div
        v-for="project in projects"
        :key="project.id"
        class="project-card"
        @click="router.push(`/projects/${project.id}`)"
      >
        <!-- 卡片头部 -->
        <div class="card-header">
          <div class="card-title">
            <h3>{{ project.name }}</h3>
            <el-tag size="small">{{ project.genre || '未分类' }}</el-tag>
          </div>
          
          <el-dropdown @click.stop>
            <el-button link>
              <el-icon><More /></el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item @click="router.push(`/projects/${project.id}`)">
                  <el-icon><View /></el-icon>
                  查看详情
                </el-dropdown-item>
                <el-dropdown-item @click="router.push(`/projects/${project.id}/export`)">
                  <el-icon><Download /></el-icon>
                  导出
                </el-dropdown-item>
                <el-dropdown-item divided @click="handleDelete(project)">
                  <el-icon><Delete /></el-icon>
                  <span style="color: #f56c6c">删除</span>
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
        
        <!-- 描述 -->
        <p class="card-desc">{{ project.description || '暂无描述' }}</p>
        
        <!-- 进度 -->
        <div class="card-progress">
          <div class="progress-info">
            <span>{{ ((project.current_word_count || 0) / 10000).toFixed(2) }}万字</span>
            <span>/{{ (project.target_word_count / 10000).toFixed(1) }}万字</span>
          </div>
          <el-progress
            :percentage="getProgress(project)"
            :status="getProgressStatus(getProgress(project))"
            :show-text="false"
            :stroke-width="8"
          />
        </div>
        
        <!-- 底部信息 -->
        <div class="card-footer">
          <span class="footer-item">
            <el-icon><Calendar /></el-icon>
            {{ new Date(project.created_at).toLocaleDateString() }}
          </span>
          <span class="footer-item">
            <el-icon><Document /></el-icon>
            {{ project.chapter_count || 0 }}章
          </span>
        </div>
      </div>
      
      <!-- 新建卡片 -->
      <div class="project-card add-card" @click="showCreateDialog = true">
        <el-icon :size="48"><Plus /></el-icon>
        <span>创建新小说</span>
      </div>
    </div>
    
    <!-- 创建对话框 -->
    <el-dialog
      v-model="showCreateDialog"
      title="创建新小说"
      width="600px"
    >
      <el-form :model="createForm" label-width="100px">
        <el-form-item label="小说名称" required>
          <el-input
            v-model="createForm.name"
            placeholder="输入你的小说名称"
            maxlength="50"
            show-word-limit
          />
        </el-form-item>
        
        <el-form-item label="小说类型">
          <el-select v-model="createForm.genre" style="width: 100%">
            <el-option
              v-for="genre in genreOptions"
              :key="genre"
              :label="genre"
              :value="genre"
            />
          </el-select>
        </el-form-item>
        
        <el-form-item label="简介">
          <el-input
            v-model="createForm.description"
            type="textarea"
            :rows="4"
            placeholder="简单描述你的故事背景和主线..."
          />
        </el-form-item>
        
        <el-form-item label="目标字数">
          <el-input-number
            v-model="createForm.target_word_count"
            :min="5000"
            :max="1000000"
            :step="5000"
          />
          <span style="margin-left: 10px; color: #909399">字</span>
        </el-form-item>
        
        <el-form-item label="使用模板">
          <el-switch v-model="createForm.use_template" />
          <span class="form-tip">自动创建世界观和角色模板，快速开始创作</span>
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="handleQuickCreate">
          <el-icon><MagicStick /></el-icon>
          开始创作
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped lang="scss">
.project-list-page {
  max-width: 1200px;
  margin: 0 auto;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 32px;
  
  .header-left {
    display: flex;
    align-items: baseline;
    gap: 16px;
    
    h1 {
      margin: 0;
      font-size: 28px;
    }
    
    .project-count {
      color: #909399;
      font-size: 14px;
    }
  }
}

.empty-state {
  text-align: center;
  padding: 80px 0;
  
  .empty-icon {
    font-size: 80px;
    margin-bottom: 24px;
  }
  
  h2 {
    margin: 0 0 12px 0;
    color: #303133;
  }
  
  p {
    color: #909399;
    margin-bottom: 32px;
  }
}

.projects-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 20px;
}

.project-card {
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

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
  
  .card-title {
    display: flex;
    align-items: center;
    gap: 10px;
    
    h3 {
      margin: 0;
      font-size: 18px;
    }
  }
}

.card-desc {
  color: #606266;
  font-size: 14px;
  margin-bottom: 20px;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.card-progress {
  margin-bottom: 16px;
  
  .progress-info {
    display: flex;
    justify-content: space-between;
    margin-bottom: 8px;
    font-size: 13px;
    color: #606266;
  }
}

.card-footer {
  display: flex;
  gap: 20px;
  
  .footer-item {
    display: flex;
    align-items: center;
    gap: 4px;
    font-size: 13px;
    color: #909399;
  }
}

.form-tip {
  margin-left: 12px;
  font-size: 12px;
  color: #909399;
}
</style>
