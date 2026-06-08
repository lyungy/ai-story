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

// 搜索/筛选/排序
const searchQuery = ref('')
const statusFilter = ref('all')  // all | draft | completed
const sortBy = ref('chapter_number')  // chapter_number | word_count | updated_at
const sortOrder = ref<'asc' | 'desc'>('asc')
const groupByVolume = ref(true)
const viewMode = ref<'card' | 'outline'>('card')  // 卡片视图 / 大纲视图

const filteredChapters = computed(() => {
  let list = [...chapters.value]
  // 搜索
  if (searchQuery.value) {
    const q = searchQuery.value.toLowerCase()
    list = list.filter(c => (c.title || '').toLowerCase().includes(q) || String(c.chapter_number).includes(q))
  }
  // 状态筛选
  if (statusFilter.value !== 'all') {
    list = list.filter(c => c.status === statusFilter.value)
  }
  // 排序
  list.sort((a, b) => {
    let va = a[sortBy.value] || 0
    let vb = b[sortBy.value] || 0
    if (sortBy.value === 'updated_at') { va = new Date(va).getTime(); vb = new Date(vb).getTime() }
    return sortOrder.value === 'asc' ? va - vb : vb - va
  })
  return list
})

const volumeGroups = computed(() => {
  if (!groupByVolume.value) return null
  const groups = new Map<number, any[]>()
  for (const ch of filteredChapters.value) {
    const vol = ch.volume_number || 1
    if (!groups.has(vol)) groups.set(vol, [])
    groups.get(vol)!.push(ch)
  }
  return groups
})

const toggleSort = (field: string) => {
  if (sortBy.value === field) {
    sortOrder.value = sortOrder.value === 'asc' ? 'desc' : 'asc'
  } else {
    sortBy.value = field
    sortOrder.value = 'asc'
  }
}

// 选择模式
const selectMode = ref(false)
const selectedChapters = ref<number[]>([])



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
    ElMessage.error(error?.message || '加载数据失败')
  } finally {
    loading.value = false
  }
}

// 跳转到新建章节页面
const handleQuickCreate = () => {
  router.push(`/projects/${projectId}/chapters/new`)
}

// 编辑章节
const editChapter = (chapter: any) => {
  if (selectMode.value) {
    toggleSelect(chapter.id)
    return
  }
  router.push(`/projects/${projectId}/chapters/${chapter.id}`)
}

// 切换选择状态
const toggleSelect = (chapterId: number) => {
  const index = selectedChapters.value.indexOf(chapterId)
  if (index > -1) {
    selectedChapters.value.splice(index, 1)
  } else {
    selectedChapters.value.push(chapterId)
  }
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
  if (!selectMode.value) {
    selectedChapters.value = []
  }
}

// 删除单个章节
const handleDelete = async (chapter: any, event?: Event) => {
  if (event) {
    event.stopPropagation()
  }
  
  try {
    await ElMessageBox.confirm(
      `确定要删除第${chapter.chapter_number}章「${chapter.title || '未命名章节'}」吗？`,
      '删除确认',
      { 
        type: 'warning',
        confirmButtonText: '删除',
        cancelButtonText: '取消'
      }
    )
    
    await api.delete(`/chapters/${chapter.id}`)
    ElMessage.success('删除成功')
    loadData()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error?.message || '删除失败')
  }
}

// 批量删除
const handleBatchDelete = async () => {
  if (selectedChapters.value.length === 0) {
    ElMessage.warning('请先选择要删除的章节')
    return
  }
  
  try {
    await ElMessageBox.confirm(
      `确定要删除选中的 ${selectedChapters.value.length} 个章节吗？此操作无法撤销。`,
      '批量删除确认',
      { 
        type: 'error',
        confirmButtonText: '确定删除',
        cancelButtonText: '取消'
      }
    )
    
    loading.value = true
    
    // 调用批量删除接口
    await api.post('/chapters/batch-delete', { ids: selectedChapters.value })
    
    ElMessage.success(`成功删除 ${selectedChapters.value.length} 个章节`)
    selectedChapters.value = []
    selectMode.value = false
    loadData()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error?.message || '批量删除失败')
  } finally {
    loading.value = false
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

// 是否全选
const isAllSelected = computed(() => {
  return chapters.value.length > 0 && selectedChapters.value.length === chapters.value.length
})

// 是否部分选中
const isIndeterminate = computed(() => {
  return selectedChapters.value.length > 0 && selectedChapters.value.length < chapters.value.length
})

onMounted(loadData)
</script>

<template>
  <div class="chapter-list-page" v-loading="loading">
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
        
        <!-- 选择模式按钮 -->
        <el-button 
          :type="selectMode ? 'warning' : 'default'" 
          @click="toggleSelectMode"
          :disabled="chapters.length === 0"
        >
          <el-icon><Select /></el-icon>
          {{ selectMode ? '取消选择' : '批量选择' }}
        </el-button>
        
        <!-- 批量删除按钮 -->
        <el-button 
          v-if="selectMode && selectedChapters.length > 0"
          type="danger" 
          @click="handleBatchDelete"
        >
          <el-icon><Delete /></el-icon>
          删除选中 ({{ selectedChapters.length }})
        </el-button>
        
        <el-button type="primary" @click="handleQuickCreate">
          <el-icon><Plus /></el-icon>
          新建章节
        </el-button>
      </div>
    </div>
    
    <!-- 搜索/筛选工具栏 -->
    <div class="filter-toolbar">
      <el-input v-model="searchQuery" placeholder="搜索章节标题..." clearable prefix-icon="Search" style="width: 240px" size="default" />
      <div class="filter-group">
        <el-radio-group v-model="statusFilter" size="default">
          <el-radio-button value="all">全部</el-radio-button>
          <el-radio-button value="draft">草稿</el-radio-button>
          <el-radio-button value="completed">已完成</el-radio-button>
        </el-radio-group>
      </div>
      <div class="sort-group">
        <el-button-group>
          <el-button :type="sortBy === 'chapter_number' ? 'primary' : 'default'" @click="toggleSort('chapter_number')" size="default">
            章节号 {{ sortBy === 'chapter_number' ? (sortOrder === 'asc' ? '↑' : '↓') : '' }}
          </el-button>
          <el-button :type="sortBy === 'word_count' ? 'primary' : 'default'" @click="toggleSort('word_count')" size="default">
            字数 {{ sortBy === 'word_count' ? (sortOrder === 'asc' ? '↑' : '↓') : '' }}
          </el-button>
          <el-button :type="sortBy === 'updated_at' ? 'primary' : 'default'" @click="toggleSort('updated_at')" size="default">
            更新 {{ sortBy === 'updated_at' ? (sortOrder === 'asc' ? '↑' : '↓') : '' }}
          </el-button>
        </el-button-group>
      </div>
      <el-switch v-model="groupByVolume" active-text="按卷分组" size="default" />
      <el-radio-group v-model="viewMode" size="default">
        <el-radio-button value="card">卡片</el-radio-button>
        <el-radio-button value="outline">大纲</el-radio-button>
      </el-radio-group>
    </div>

    <!-- 选择模式提示栏 -->
    <div v-if="selectMode" class="select-toolbar">
      <div class="select-info">
        <el-checkbox 
          :model-value="isAllSelected"
          :indeterminate="isIndeterminate"
          @change="toggleSelectAll"
        >
          全选
        </el-checkbox>
        <span class="selected-count">
          已选择 {{ selectedChapters.length }} / {{ chapters.length }} 章
        </span>
      </div>
      <div class="select-actions">
        <el-button 
          type="danger" 
          size="small"
          :disabled="selectedChapters.length === 0"
          @click="handleBatchDelete"
        >
          删除选中
        </el-button>
      </div>
    </div>
    
    <!-- 空状态 -->
    <div v-if="chapters.length === 0" class="empty-state">
      <div class="empty-icon">📝</div>
      <h2>开始创作你的故事</h2>
      <p>使用AI生成第一章，或手动创建章节</p>
      <el-button type="primary" size="large" @click="handleQuickCreate">
        <el-icon><Plus /></el-icon>
        创建第一章
      </el-button>
    </div>
    
    <!-- 章节列表 -->
    <div v-else class="chapters-content">
      <!-- 按卷分组 -->
      <template v-if="groupByVolume && volumeGroups">
        <div v-for="[vol, volChapters] in volumeGroups" :key="vol" class="volume-group">
          <div class="volume-header">
            <span class="volume-title">📚 第{{ vol }}卷</span>
            <span class="volume-meta">{{ volChapters.length }} 章 · {{ volChapters.reduce((s, c) => s + (c.word_count || 0), 0).toLocaleString() }} 字</span>
          </div>
          <div class="chapters-grid">
            <div
              v-for="chapter in volChapters"
              :key="chapter.id"
          class="chapter-card"
          :class="{ 
            selected: selectedChapters.includes(chapter.id),
            'select-mode': selectMode 
          }"
          @click="editChapter(chapter)"
        >
          <!-- 选择框 -->
          <div v-if="selectMode" class="card-checkbox" @click.stop="toggleSelect(chapter.id)">
            <el-checkbox 
              :model-value="selectedChapters.includes(chapter.id)"
              @change="toggleSelect(chapter.id)"
            />
          </div>
          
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
            <el-button link type="danger" @click.stop="handleDelete(chapter, $event)">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </div>
          </div>
          </div>
        </div>
      </template>

      <!-- 平铺列表 -->
      <template v-else>
        <div class="chapters-grid">
          <div
            v-for="chapter in filteredChapters"
            :key="chapter.id"
            class="chapter-card"
            :class="{ selected: selectedChapters.includes(chapter.id), 'select-mode': selectMode }"
            @click="editChapter(chapter)"
          >
            <div v-if="selectMode" class="card-checkbox" @click.stop="toggleSelect(chapter.id)">
              <el-checkbox :model-value="selectedChapters.includes(chapter.id)" @change="toggleSelect(chapter.id)" />
            </div>
            <div class="chapter-header">
              <div class="chapter-number">第{{ chapter.chapter_number }}章</div>
              <el-tag :type="getStatusTag(chapter.status).type" size="small">{{ getStatusTag(chapter.status).label }}</el-tag>
            </div>
            <h3 class="chapter-title">{{ chapter.title || '未命名章节' }}</h3>
            <div class="chapter-meta">
              <span class="meta-item"><el-icon><Document /></el-icon> {{ (chapter.word_count || 0).toLocaleString() }} 字</span>
              <span class="meta-item" v-if="chapter.created_at"><el-icon><Calendar /></el-icon> {{ new Date(chapter.created_at).toLocaleDateString() }}</span>
            </div>
            <div class="chapter-actions">
              <el-button link type="primary" @click.stop="editChapter(chapter)"><el-icon><Edit /></el-icon> 编辑</el-button>
              <el-button link type="danger" @click.stop="handleDelete(chapter, $event)"><el-icon><Delete /></el-icon> 删除</el-button>
            </div>
          </div>
          <div v-if="!selectMode" class="chapter-card add-card" @click="handleQuickCreate">
            <el-icon :size="48"><Plus /></el-icon>
            <span>添加新章节</span>
          </div>
        </div>
      </template>

      <!-- 大纲视图 -->
      <div v-if="viewMode === 'outline' && filteredChapters.length > 0" class="outline-view">
        <div v-for="ch in filteredChapters" :key="ch.id" class="outline-item" @click="editChapter(ch)">
          <div class="outline-head">
            <span class="outline-num">第{{ ch.chapter_number }}章</span>
            <span class="outline-title">{{ ch.title || '未命名章节' }}</span>
            <el-tag :type="getStatusTag(ch.status).type" size="small">{{ getStatusTag(ch.status).label }}</el-tag>
            <span class="outline-words">{{ (ch.word_count || 0).toLocaleString() }} 字</span>
          </div>
          <div class="outline-blueprint" v-if="ch.blueprint">{{ ch.blueprint }}</div>
          <div class="outline-blueprint empty" v-else>暂无章节规划</div>
        </div>
      </div>

      <el-empty v-if="filteredChapters.length === 0 && chapters.length > 0" description="没有匹配的章节">
        <el-button @click="searchQuery = ''; statusFilter = 'all'">清除筛选</el-button>
      </el-empty>
    </div>
    

  </div>
</template>

<style scoped lang="scss">
.chapter-list-page {
  max-width: 1200px;
  margin: 0 auto;
}

.filter-toolbar {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px 20px;
  background: #fff;
  border-radius: 12px;
  margin-bottom: 20px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.04);

  .sort-group { margin-left: auto; }
}

.outline-view {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 20px;
}

.outline-item {
  padding: 14px 18px;
  background: #fff;
  border-radius: 10px;
  border: 1px solid #f0f0f0;
  cursor: pointer;
  transition: all 0.2s;

  &:hover { border-color: #667eea; box-shadow: 0 2px 8px rgba(102,126,234,0.1); }

  .outline-head {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .outline-num {
    font-weight: 700;
    color: #667eea;
    font-size: 14px;
    flex-shrink: 0;
  }
  .outline-title {
    font-weight: 600;
    font-size: 14px;
    color: #333;
    flex: 1;
  }
  .outline-words {
    font-size: 12px;
    color: #aaa;
  }
  .outline-blueprint {
    margin-top: 8px;
    font-size: 13px;
    color: #666;
    line-height: 1.6;
    padding-left: 52px;

    &.empty { color: #ccc; font-style: italic; }
  }
}

.volume-group {
  margin-bottom: 24px;

  .volume-header {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 10px 0;
    margin-bottom: 12px;
    border-bottom: 2px solid #f0f0f0;

    .volume-title {
      font-size: 16px;
      font-weight: 700;
      color: #1a1a2e;
    }
    .volume-meta {
      font-size: 13px;
      color: #aaa;
    }
  }
}

.page-nav {
  margin-bottom: 20px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  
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
    align-items: center;
  }
}

// 选择模式工具栏
.select-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 20px;
  background: #fef9c3;
  border: 1px solid #fbbf24;
  border-radius: 8px;
  margin-bottom: 20px;
  
  .select-info {
    display: flex;
    align-items: center;
    gap: 16px;
  }
  
  .selected-count {
    font-size: 14px;
    color: #92400e;
  }
  
  .select-actions {
    display: flex;
    gap: 8px;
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
  position: relative;
  border: 2px solid transparent;
  
  &:hover {
    transform: translateY(-4px);
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.1);
  }
  
  &.select-mode {
    &:hover {
      border-color: #409eff;
    }
  }
  
  &.selected {
    border-color: #409eff;
    background: #ecf5ff;
    
    &:hover {
      border-color: #337ecc;
    }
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

.card-checkbox {
  position: absolute;
  top: 12px;
  left: 12px;
  z-index: 10;
}

.chapter-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  padding-left: 32px;
  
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


</style>
