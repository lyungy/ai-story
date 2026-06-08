<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/api/client'
import WorkflowPanel from '@/components/WorkflowPanel.vue'

const route = useRoute()
const router = useRouter()
const projectId = Number(route.params.id)

const project = ref<any>(null)
const nextAction = ref<any>(null)
const loading = ref(false)

// 加载项目信息
const loadProject = async () => {
  loading.value = true
  try {
    project.value = await api.get(`/projects/${projectId}`)
    
    // 获取下一步建议
    nextAction.value = await api.get(`/projects/${projectId}/workflow/next-action`)
  } catch (error) {
    ElMessage.error(error?.message || '加载项目失败')
    router.push('/projects')
  } finally {
    loading.value = false
  }
}

// 跳转到下一步
const goToNextAction = () => {
  if (nextAction.value?.action?.link) {
    router.push(nextAction.value.action.link)
  }
}

// 获取状态颜色
const getStatusColor = (status: string) => {
  switch (status) {
    case 'completed': return '#67c23a'
    case 'in_progress': return '#409eff'
    default: return '#909399'
  }
}

onMounted(loadProject)
</script>

<template>
  <div class="project-detail" v-loading="loading">
    <!-- 顶部导航 -->
    <div class="page-nav">
      <el-breadcrumb>
        <el-breadcrumb-item :to="{ path: '/projects' }">小说管理</el-breadcrumb-item>
        <el-breadcrumb-item>{{ project?.name || '项目详情' }}</el-breadcrumb-item>
      </el-breadcrumb>
    </div>
    
    <!-- 项目头部信息 -->
    <div class="project-header" v-if="project">
      <div class="header-left">
        <h1>{{ project.name }}</h1>
        <div class="project-meta">
          <el-tag>{{ project.genre || '未分类' }}</el-tag>
          <span class="meta-item">🎯 目标: {{ (project.target_word_count / 10000).toFixed(1) }}万字</span>
          <span class="meta-item">📅 {{ new Date(project.created_at).toLocaleDateString() }}</span>
        </div>
        <p class="project-desc" v-if="project.description">{{ project.description }}</p>
      </div>
      
      <div class="header-right">
        <el-button @click="router.push(`/projects/${projectId}/export`)">
          <el-icon><Download /></el-icon>
          导出
        </el-button>
        <el-button type="primary" @click="router.push(`/projects/${projectId}/edit`)">
          <el-icon><Edit /></el-icon>
          编辑
        </el-button>
      </div>
    </div>
    
    <!-- 下一步建议 -->
    <div v-if="nextAction && !nextAction.completed" class="next-action-card">
      <div class="action-content">
        <div class="action-icon">🎯</div>
        <div class="action-info">
          <h3>{{ nextAction.message }}</h3>
          <p v-if="nextAction.action?.suggestion">{{ nextAction.action.suggestion }}</p>
        </div>
      </div>
      <el-button type="primary" @click="goToNextAction">
        {{ nextAction.action?.title || '继续' }}
        <el-icon><ArrowRight /></el-icon>
      </el-button>
    </div>
    
    <div v-else-if="nextAction?.completed" class="next-action-card completed">
      <div class="action-content">
        <div class="action-icon">🎉</div>
        <div class="action-info">
          <h3>恭喜！所有步骤已完成</h3>
          <p>你可以导出作品或继续优化</p>
        </div>
      </div>
      <el-button type="success" @click="router.push(`/projects/${projectId}/export`)">
        导出作品
      </el-button>
    </div>
    
    <!-- 主要内容区 -->
    <div class="main-content">
      <!-- 左侧：工作流 -->
      <div class="content-left">
        <WorkflowPanel :project-id="projectId" />
      </div>
      
      <!-- 右侧：快捷操作 -->
      <div class="content-right">
        <!-- 快捷入口 -->
        <div class="quick-access">
          <h3>快捷入口</h3>
          <div class="access-grid">
            <div class="access-item" @click="router.push(`/projects/${projectId}/worldbuilding`)">
              <div class="access-icon">🌍</div>
              <span>世界观</span>
            </div>
            <div class="access-item" @click="router.push(`/projects/${projectId}/characters`)">
              <div class="access-icon">👤</div>
              <span>角色</span>
            </div>
            <div class="access-item" @click="router.push(`/projects/${projectId}/chapters`)">
              <div class="access-icon">📖</div>
              <span>章节</span>
            </div>
            <div class="access-item" @click="router.push(`/projects/${projectId}/indices`)">
              <div class="access-icon">📊</div>
              <span>索引</span>
            </div>
            <div class="access-item" @click="router.push(`/projects/${projectId}/consistency`)">
              <div class="access-icon">🔍</div>
              <span>一致性</span>
            </div>
            <div class="access-item" @click="router.push(`/projects/${projectId}/export`)">
              <div class="access-icon">📤</div>
              <span>导出</span>
            </div>
          </div>
        </div>
        
        <!-- 项目统计 -->
        <div class="project-stats" v-if="project">
          <h3>项目统计</h3>
          <div class="stats-list">
            <div class="stat-item">
              <span class="stat-label">目标字数</span>
              <span class="stat-value">{{ (project.target_word_count / 10000).toFixed(1) }}万</span>
            </div>
            <div class="stat-item">
              <span class="stat-label">当前字数</span>
              <span class="stat-value">{{ ((project.current_word_count || 0) / 10000).toFixed(2) }}万</span>
            </div>
            <div class="stat-item">
              <span class="stat-label">完成度</span>
              <span class="stat-value">
                {{ project.target_word_count ? ((project.current_word_count || 0) / project.target_word_count * 100).toFixed(1) : 0 }}%
              </span>
            </div>
          </div>
        </div>
        
        <!-- 创作提示 -->
        <div class="tips-card">
          <h3>💡 创作提示</h3>
          <ul>
            <li>先完成世界观和角色设定，再开始写作</li>
            <li>使用AI生成初稿，然后人工润色</li>
            <li>定期检查一致性，避免前后矛盾</li>
            <li>善用伏笔追踪，让故事更有深度</li>
          </ul>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped lang="scss">
.project-detail {
  max-width: 1400px;
  margin: 0 auto;
}

.page-nav {
  margin-bottom: 20px;
}

.project-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding: 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  color: #fff;
  margin-bottom: 20px;
  
  h1 {
    margin: 0 0 12px 0;
    font-size: 28px;
  }
  
  .project-meta {
    display: flex;
    align-items: center;
    gap: 16px;
    margin-bottom: 12px;
    
    .meta-item {
      font-size: 14px;
      opacity: 0.9;
    }
  }
  
  .project-desc {
    margin: 0;
    opacity: 0.9;
    font-size: 14px;
    max-width: 600px;
  }
  
  .header-right {
    display: flex;
    gap: 12px;
    
    .el-button {
      background: rgba(255, 255, 255, 0.2);
      border: 1px solid rgba(255, 255, 255, 0.3);
      color: #fff;
      
      &:hover {
        background: rgba(255, 255, 255, 0.3);
      }
    }
  }
}

.next-action-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px;
  background: #ecf5ff;
  border-radius: 12px;
  margin-bottom: 20px;
  border: 2px solid #409eff;
  
  &.completed {
    background: #f0f9eb;
    border-color: #67c23a;
  }
  
  .action-content {
    display: flex;
    align-items: center;
    gap: 16px;
    
    .action-icon {
      font-size: 32px;
    }
    
    .action-info {
      h3 {
        margin: 0 0 4px 0;
        font-size: 16px;
      }
      
      p {
        margin: 0;
        color: #606266;
        font-size: 14px;
      }
    }
  }
}

.main-content {
  display: grid;
  grid-template-columns: 1fr 320px;
  gap: 20px;
}

.content-right {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.quick-access {
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
  
  h3 {
    margin: 0 0 16px 0;
    font-size: 16px;
  }
  
  .access-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
  }
  
  .access-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
    padding: 16px 12px;
    background: #f8f9fa;
    border-radius: 8px;
    cursor: pointer;
    transition: all 0.2s;
    
    &:hover {
      background: #ecf5ff;
      transform: translateY(-2px);
    }
    
    .access-icon {
      font-size: 24px;
    }
    
    span {
      font-size: 12px;
      color: #606266;
    }
  }
}

.project-stats {
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
  
  h3 {
    margin: 0 0 16px 0;
    font-size: 16px;
  }
  
  .stats-list {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  
  .stat-item {
    display: flex;
    justify-content: space-between;
    padding: 8px 0;
    border-bottom: 1px solid #f0f0f0;
    
    &:last-child {
      border-bottom: none;
    }
    
    .stat-label {
      color: #909399;
      font-size: 14px;
    }
    
    .stat-value {
      font-weight: 600;
      color: #303133;
    }
  }
}

.tips-card {
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
  
  h3 {
    margin: 0 0 16px 0;
    font-size: 16px;
  }
  
  ul {
    margin: 0;
    padding-left: 20px;
    
    li {
      color: #606266;
      font-size: 14px;
      line-height: 1.8;
    }
  }
}

@media (max-width: 1024px) {
  .main-content {
    grid-template-columns: 1fr;
  }
  
  .project-header {
    flex-direction: column;
    gap: 16px;
  }
}
</style>
