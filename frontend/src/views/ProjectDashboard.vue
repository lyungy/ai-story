<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/client'

const route = useRoute()
const router = useRouter()
const projectId = route.params.id

const project = ref(null)
const stats = ref(null)
const chapters = ref([])
const characters = ref([])
const foreshadowing = ref([])
const loading = ref(true)

// 加载项目数据
const loadData = async () => {
  loading.value = true
  try {
    // 并行加载所有数据
    const [projectData, statsData, chaptersData, charactersData, foreshadowingData] = await Promise.all([
      api.get(`/projects/${projectId}`),
      api.get(`/projects/${projectId}/stats`),
      api.get(`/projects/${projectId}/chapters`),
      api.get(`/projects/${projectId}/characters`),
      api.get(`/projects/${projectId}/foreshadowing`)
    ])
    
    project.value = projectData
    stats.value = statsData
    chapters.value = chaptersData
    characters.value = charactersData
    foreshadowing.value = foreshadowingData
  } catch (error) {
    ElMessage.error('加载项目数据失败')
    console.error(error)
  } finally {
    loading.value = false
  }
}

// 创建新章节
const handleCreateChapter = async () => {
  try {
    const nextChapterNum = chapters.value.length
    const result = await api.post(`/projects/${projectId}/chapters`, {
      volume_number: 1,
      chapter_number: nextChapterNum,
      title: `第${nextChapterNum}章 未命名`,
      content: ''
    })
    
    ElMessage.success('章节创建成功')
    router.push(`/projects/${projectId}/chapters/${result.id}`)
  } catch (error) {
    ElMessage.error('创建章节失败')
  }
}

// AI生成章节
const handleAIGenerate = async () => {
  try {
    const { value: outline } = await ElMessageBox.prompt(
      '请描述本章的主要内容...',
      'AI生成章节',
      {
        confirmButtonText: '开始生成',
        cancelButtonText: '取消',
        inputType: 'textarea',
        inputPlaceholder: '例如：主角发现了一个惊人的秘密...'
      }
    )
    
    if (!outline) return
    
    ElMessage.info('正在生成中，请稍候...')
    
    const result = await api.post(`/ai/ai/generate-chapter`, {
      project_id: parseInt(projectId),
      chapter_number: chapters.value.length,
      outline: outline
    })
    
    if (result.chapter_id) {
      ElMessage.success('生成成功！')
      router.push(`/projects/${projectId}/chapters/${result.chapter_id}`)
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('生成失败')
    }
  }
}

// 跳转到章节编辑
const goToChapter = (chapterId) => {
  router.push(`/projects/${projectId}/chapters/${chapterId}`)
}

// 获取角色状态颜色
const getRoleTypeColor = (type) => {
  const colors = {
    main: '#409eff',
    supporting: '#67c23a',
    minor: '#909399'
  }
  return colors[type] || '#909399'
}

// 获取伏笔状态
const getForeshadowingStatus = (status) => {
  const map = {
    active: { label: '待回收', type: 'warning' },
    resolved: { label: '已回收', type: 'success' },
    abandoned: { label: '已放弃', type: 'info' }
  }
  return map[status] || { label: status, type: 'info' }
}

onMounted(loadData)
</script>

<template>
  <div class="dashboard-page" v-loading="loading">
    <!-- 顶部导航 -->
    <div class="top-nav">
      <div class="nav-left">
        <el-button @click="router.push('/')">
          <el-icon><ArrowLeft /></el-icon>
          返回
        </el-button>
        <h1>📚 {{ project?.name || '加载中...' }}</h1>
      </div>
      <div class="nav-right">
        <el-button @click="router.push(`/projects/${projectId}/settings`)">
          <el-icon><Setting /></el-icon>
          设置
        </el-button>
        <el-button @click="router.push(`/projects/${projectId}/export`)">
          <el-icon><Download /></el-icon>
          导出
        </el-button>
      </div>
    </div>
    
    <!-- 统计卡片 -->
    <div class="stats-cards">
      <el-card class="stat-card">
        <div class="stat-icon">📝</div>
        <div class="stat-info">
          <div class="stat-value">{{ stats?.chapters_count || 0 }}</div>
          <div class="stat-label">章节</div>
        </div>
      </el-card>
      
      <el-card class="stat-card">
        <div class="stat-icon">📊</div>
        <div class="stat-info">
          <div class="stat-value">{{ ((stats?.total_words || 0) / 10000).toFixed(1) }}万</div>
          <div class="stat-label">字数</div>
        </div>
      </el-card>
      
      <el-card class="stat-card">
        <div class="stat-icon">👥</div>
        <div class="stat-info">
          <div class="stat-value">{{ stats?.characters_count || 0 }}</div>
          <div class="stat-label">角色</div>
        </div>
      </el-card>
      
      <el-card class="stat-card">
        <div class="stat-icon">🔮</div>
        <div class="stat-info">
          <div class="stat-value">{{ stats?.foreshadowing_count || 0 }}</div>
          <div class="stat-label">伏笔</div>
        </div>
      </el-card>
      
      <el-card class="stat-card progress-card">
        <div class="stat-icon">🎯</div>
        <div class="stat-info">
          <div class="stat-value">{{ stats?.completion_rate || '0%' }}</div>
          <div class="stat-label">完成度</div>
          <el-progress 
            :percentage="parseFloat(stats?.completion_rate || 0)" 
            :show-text="false"
            :stroke-width="4"
          />
        </div>
      </el-card>
    </div>
    
    <!-- 主内容区 -->
    <div class="main-content">
      <!-- 左侧：章节列表 -->
      <div class="section chapters-section">
        <div class="section-header">
          <h2>📖 章节列表</h2>
          <div class="actions">
            <el-button type="primary" @click="handleCreateChapter">
              <el-icon><Plus /></el-icon>
              新建章节
            </el-button>
            <el-button @click="handleAIGenerate">
              <el-icon><MagicStick /></el-icon>
              AI生成
            </el-button>
          </div>
        </div>
        
        <div class="chapter-list" v-if="chapters.length > 0">
          <div 
            v-for="chapter in chapters" 
            :key="chapter.id"
            class="chapter-item"
            @click="goToChapter(chapter.id)"
          >
            <div class="chapter-info">
              <span class="chapter-num">第{{ chapter.chapter_number }}章</span>
              <span class="chapter-title">{{ chapter.title || '未命名' }}</span>
            </div>
            <div class="chapter-meta">
              <span class="word-count">{{ chapter.word_count || 0 }}字</span>
              <el-tag size="small" :type="chapter.status === 'completed' ? 'success' : 'info'">
                {{ chapter.status === 'completed' ? '已完成' : '草稿' }}
              </el-tag>
            </div>
          </div>
        </div>
        
        <el-empty v-else description="还没有章节，开始创作吧！">
          <el-button type="primary" @click="handleCreateChapter">
            创建第一章
          </el-button>
        </el-empty>
      </div>
      
      <!-- 右侧：角色和伏笔 -->
      <div class="side-panels">
        <!-- 角色面板 -->
        <el-card class="panel">
          <template #header>
            <div class="panel-header">
              <span>👥 角色</span>
              <el-button text size="small" @click="router.push(`/projects/${projectId}/characters`)">
                查看全部
              </el-button>
            </div>
          </template>
          
          <div class="character-list" v-if="characters.length > 0">
            <div v-for="char in characters.slice(0, 5)" :key="char.id" class="character-item">
              <el-avatar :size="32" :style="{ background: getRoleTypeColor(char.role_type) }">
                {{ char.name[0] }}
              </el-avatar>
              <div class="char-info">
                <div class="char-name">{{ char.name }}</div>
                <div class="char-role">{{ char.identity || char.role_type }}</div>
              </div>
            </div>
          </div>
          <el-empty v-else description="暂无角色" :image-size="60" />
        </el-card>
        
        <!-- 伏笔面板 -->
        <el-card class="panel">
          <template #header>
            <div class="panel-header">
              <span>🔮 伏笔</span>
              <el-button text size="small" @click="router.push(`/projects/${projectId}/indices`)">
                查看全部
              </el-button>
            </div>
          </template>
          
          <div class="foreshadowing-list" v-if="foreshadowing.length > 0">
            <div v-for="f in foreshadowing.slice(0, 5)" :key="f.id" class="foreshadowing-item">
              <div class="f-code">{{ f.code }}</div>
              <div class="f-desc">{{ f.description?.substring(0, 30) }}...</div>
              <el-tag size="small" :type="getForeshadowingStatus(f.status).type">
                {{ getForeshadowingStatus(f.status).label }}
              </el-tag>
            </div>
          </div>
          <el-empty v-else description="暂无伏笔" :image-size="60" />
        </el-card>
      </div>
    </div>
  </div>
</template>

<style scoped lang="scss">
.dashboard-page {
  padding: 20px;
  background: #f0f2f5;
  min-height: 100vh;
}

.top-nav {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  
  .nav-left {
    display: flex;
    align-items: center;
    gap: 15px;
    
    h1 {
      margin: 0;
      font-size: 24px;
    }
  }
  
  .nav-right {
    display: flex;
    gap: 10px;
  }
}

.stats-cards {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 15px;
  margin-bottom: 20px;
}

.stat-card {
  :deep(.el-card__body) {
    display: flex;
    align-items: center;
    gap: 15px;
    padding: 20px;
  }
  
  .stat-icon {
    font-size: 32px;
  }
  
  .stat-info {
    .stat-value {
      font-size: 24px;
      font-weight: bold;
      color: #303133;
    }
    
    .stat-label {
      color: #909399;
      font-size: 14px;
    }
  }
  
  &.progress-card {
    .stat-info {
      flex: 1;
    }
  }
}

.main-content {
  display: grid;
  grid-template-columns: 1fr 350px;
  gap: 20px;
}

.section {
  background: #fff;
  border-radius: 8px;
  padding: 20px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  
  h2 {
    margin: 0;
    font-size: 18px;
  }
  
  .actions {
    display: flex;
    gap: 10px;
  }
}

.chapter-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.chapter-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px;
  background: #f5f7fa;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  
  &:hover {
    background: #ecf5ff;
    transform: translateX(5px);
  }
  
  .chapter-info {
    display: flex;
    align-items: center;
    gap: 10px;
    
    .chapter-num {
      color: #409eff;
      font-weight: bold;
    }
    
    .chapter-title {
      color: #303133;
    }
  }
  
  .chapter-meta {
    display: flex;
    align-items: center;
    gap: 10px;
    
    .word-count {
      color: #909399;
      font-size: 14px;
    }
  }
}

.side-panels {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.panel {
  .panel-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
}

.character-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.character-item {
  display: flex;
  align-items: center;
  gap: 10px;
  
  .char-info {
    .char-name {
      font-weight: 500;
      color: #303133;
    }
    
    .char-role {
      font-size: 12px;
      color: #909399;
    }
  }
}

.foreshadowing-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.foreshadowing-item {
  display: flex;
  align-items: center;
  gap: 10px;
  
  .f-code {
    font-weight: bold;
    color: #e6a23c;
    min-width: 40px;
  }
  
  .f-desc {
    flex: 1;
    font-size: 14px;
    color: #606266;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}
</style>
