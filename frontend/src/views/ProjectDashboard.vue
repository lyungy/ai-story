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
const worldItems = ref([])
const loading = ref(true)

// 批量选择
const selectMode = ref(false)
const selectedChapters = ref<number[]>([])

// 加载项目数据
const loadData = async () => {
  loading.value = true
  try {
    // 并行加载所有数据
    const [projectData, statsData, chaptersData, charactersData, foreshadowingData, worldData] = await Promise.all([
      api.get(`/projects/${projectId}`),
      api.get(`/projects/${projectId}/stats`),
      api.get(`/projects/${projectId}/chapters`),
      api.get(`/projects/${projectId}/characters`),
      api.get(`/projects/${projectId}/foreshadowing`),
      api.get(`/projects/${projectId}/worldbuilding`)
    ])
    
    project.value = projectData
    stats.value = statsData
    chapters.value = chaptersData
    characters.value = charactersData
    foreshadowing.value = foreshadowingData
    worldItems.value = worldData
  } catch (error) {
    ElMessage.error(error?.message || '加载项目数据失败')
    console.error(error)
  } finally {
    loading.value = false
  }
}

// 跳转到新建章节页面
const handleCreateChapter = () => {
  router.push(`/projects/${projectId}/chapters/new`)
}



// 跳转到章节编辑
const goToChapter = (chapterId) => {
  if (selectMode.value) {
    toggleSelect(chapterId)
    return
  }
  router.push(`/projects/${projectId}/chapters/${chapterId}`)
}

// 切换选择
const toggleSelect = (id: number) => {
  const i = selectedChapters.value.indexOf(id)
  if (i > -1) selectedChapters.value.splice(i, 1)
  else selectedChapters.value.push(id)
}

// 全选/取消全选
const toggleSelectAll = () => {
  if (selectedChapters.value.length === chapters.value.length) {
    selectedChapters.value = []
  } else {
    selectedChapters.value = chapters.value.map(c => c.id)
  }
}

// 切换选择模式
const toggleSelectMode = () => {
  selectMode.value = !selectMode.value
  if (!selectMode.value) selectedChapters.value = []
}

// 批量删除
const handleBatchDelete = async () => {
  if (selectedChapters.value.length === 0) return
  try {
    await ElMessageBox.confirm(
      `确定删除选中的 ${selectedChapters.value.length} 个章节吗？此操作无法撤销。`,
      '批量删除',
      { type: 'error', confirmButtonText: '确定删除', cancelButtonText: '取消' }
    )
    loading.value = true
    await api.post('/chapters/batch-delete', { ids: selectedChapters.value })
    ElMessage.success(`已删除 ${selectedChapters.value.length} 个章节`)
    selectedChapters.value = []
    selectMode.value = false
    loadData()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error?.message || '批量删除失败')
  } finally {
    loading.value = false
  }
}

// 删除章节
const handleDeleteChapter = async (chapter, event) => {
  event.stopPropagation()
  try {
    await ElMessageBox.confirm(
      `确定删除第${chapter.chapter_number}章「${chapter.title || '未命名'}」吗？`,
      '删除确认',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
    await api.delete(`/chapters/${chapter.id}`)
    ElMessage.success('删除成功')
    loadData()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error?.message || '删除失败')
  }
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
    <div class="stats-cards" @click="router.push(`/projects/${projectId}/stats`)" style="cursor: pointer">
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

    <!-- 快捷入口 -->
    <div class="quick-links">
      <div class="quick-link-card" @click="router.push(`/projects/${projectId}/novel-map`)">
        <span class="ql-icon">🗺️</span>
        <span class="ql-text">小说地图</span>
        <span class="ql-desc">Mermaid 图表总览全貌</span>
      </div>
      <div class="quick-link-card" @click="router.push(`/projects/${projectId}/stats`)">
        <span class="ql-icon">📊</span>
        <span class="ql-text">写作统计</span>
        <span class="ql-desc">字数趋势与成就</span>
      </div>
      <div class="quick-link-card" @click="router.push(`/projects/${projectId}/consistency`)">
        <span class="ql-icon">🔍</span>
        <span class="ql-text">一致性检查</span>
        <span class="ql-desc">AI 检查角色/情节/世界观/伏笔</span>
      </div>
    </div>
    
    <!-- 主内容区 -->
    <div class="main-content">
      <!-- 左侧：章节列表 -->
      <div class="section chapters-section">
        <div class="section-header">
          <h2>📖 章节列表</h2>
          <div class="actions">
            <el-button 
              :type="selectMode ? 'warning' : 'default'" 
              size="small"
              @click="toggleSelectMode"
              :disabled="chapters.length === 0"
            >
              <el-icon><Select /></el-icon>
              {{ selectMode ? '取消选择' : '批量选择' }}
            </el-button>
            <el-button 
              v-if="selectMode && selectedChapters.length > 0"
              type="danger" 
              size="small"
              @click="handleBatchDelete"
            >
              <el-icon><Delete /></el-icon>
              删除选中 ({{ selectedChapters.length }})
            </el-button>
            <el-button type="primary" @click="handleCreateChapter">
              <el-icon><Plus /></el-icon>
              新建章节
            </el-button>
          </div>
        </div>
        
        <!-- 选择模式全选栏 -->
        <div v-if="selectMode && chapters.length > 0" class="select-bar">
          <el-checkbox 
            :model-value="selectedChapters.length === chapters.length"
            :indeterminate="selectedChapters.length > 0 && selectedChapters.length < chapters.length"
            @change="toggleSelectAll"
          >全选</el-checkbox>
          <span class="select-count">已选 {{ selectedChapters.length }} / {{ chapters.length }}</span>
        </div>
        
        <div class="chapter-list" v-if="chapters.length > 0">
          <div 
            v-for="chapter in chapters" 
            :key="chapter.id"
            class="chapter-item"
            :class="{ selected: selectedChapters.includes(chapter.id) }"
            @click="goToChapter(chapter.id)"
          >
            <div class="chapter-info">
              <el-checkbox 
                v-if="selectMode"
                :model-value="selectedChapters.includes(chapter.id)"
                @click.stop
                @change="toggleSelect(chapter.id)"
                class="item-checkbox"
              />
              <span class="chapter-num">第{{ chapter.chapter_number }}章</span>
              <span class="chapter-title">{{ chapter.title || '未命名' }}</span>
            </div>
            <div class="chapter-meta">
              <span class="word-count">{{ chapter.word_count || 0 }}字</span>
              <el-tag size="small" :type="chapter.status === 'completed' ? 'success' : 'info'">
                {{ chapter.status === 'completed' ? '已完成' : '草稿' }}
              </el-tag>
              <el-button v-if="!selectMode" link type="danger" size="small" @click.stop="handleDeleteChapter(chapter, $event)">
                <el-icon><Delete /></el-icon>
              </el-button>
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
        
        <!-- 世界观面板 -->
        <el-card class="panel">
          <template #header>
            <div class="panel-header">
              <span>🌍 世界观</span>
              <el-button text size="small" @click="router.push(`/projects/${projectId}/worldbuilding`)">
                查看全部
              </el-button>
            </div>
          </template>
          
          <div class="world-list" v-if="worldItems.length > 0">
            <div v-for="item in worldItems.slice(0, 5)" :key="item.id" class="world-item">
              <el-tag size="small" :type="item.is_core ? 'danger' : 'info'">
                {{ item.category }}
              </el-tag>
              <span class="world-title">{{ item.title }}</span>
            </div>
          </div>
          <el-empty v-else description="暂无世界观设定" :image-size="60" />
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
  
  &.selected {
    background: #ecf5ff;
    border: 1px solid #409eff;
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

.select-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 15px;
  background: #fef9c3;
  border: 1px solid #fbbf24;
  border-radius: 8px;
  margin-bottom: 12px;
  
  .select-count {
    font-size: 13px;
    color: #92400e;
  }
}

.item-checkbox {
  margin-right: 4px;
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

.world-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.world-item {
  display: flex;
  align-items: center;
  gap: 10px;
  
  .world-title {
    flex: 1;
    font-size: 14px;
    color: #303133;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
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

.quick-links {
  display: flex;
  gap: 16px;
  margin-bottom: 20px;
}

.quick-link-card {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 18px 24px;
  background: linear-gradient(135deg, #f5f3ff 0%, #e8f4fd 100%);
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.2s;
  border: 1px solid transparent;

  &:hover {
    border-color: #667eea;
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(102,126,234,0.15);
  }

  .ql-icon { font-size: 28px; }
  .ql-text { font-size: 16px; font-weight: 600; color: #1a1a2e; }
  .ql-desc { font-size: 12px; color: #999; margin-left: auto; }
}
</style>
