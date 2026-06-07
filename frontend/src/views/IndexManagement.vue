<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { plotProgressApi, foreshadowingApi, volumeSummaryApi, chapterApi } from '@/api'
import type { PlotProgress, Foreshadowing, VolumeSummary, Chapter } from '@/api'

const route = useRoute()
const router = useRouter()
const projectId = Number(route.params.id)

const activeTab = ref('plot')
const chapters = ref<Chapter[]>([])

// 情节进展
const plotProgressList = ref<PlotProgress[]>([])
const showPlotDialog = ref(false)
const plotForm = ref<Partial<PlotProgress>>({})

// 伏笔
const foreshadowingList = ref<Foreshadowing[]>([])
const showForshadowDialog = ref(false)
const forshadowForm = ref<Partial<Foreshadowing>>({})
const forshadowFilter = ref({ status: '', plot_line: '' })

// 卷级摘要
const volumeSummaryList = ref<VolumeSummary[]>([])
const showVolumeDialog = ref(false)
const volumeForm = ref<Partial<VolumeSummary>>({})

// 伏笔类型
const forshadowTypes = [
  { value: '线索', label: '线索' },
  { value: '暗示', label: '暗示' },
  { value: '铺垫', label: '铺垫' },
  { value: '悬念', label: '悬念' },
  { value: '氛围', label: '氛围' }
]

// 伏笔状态
const forshadowStatuses = [
  { value: 'planned', label: '计划中' },
  { value: 'setup', label: '已埋设' },
  { value: 'recycled', label: '已回收' },
  { value: 'abandoned', label: '已放弃' }
]

// 情节线
const plotLines = [
  { value: '主线', label: '主线' },
  { value: '支线A', label: '支线A' },
  { value: '支线B', label: '支线B' },
  { value: '支线C', label: '支线C' }
]

// 加载章节列表
const loadChapters = async () => {
  try {
    chapters.value = await chapterApi.list(projectId)
  } catch (error) {
    console.error('加载章节失败:', error)
  }
}

// ==================== 情节进展 ====================
const loadPlotProgress = async () => {
  try {
    plotProgressList.value = await plotProgressApi.list(projectId)
  } catch (error) {
    ElMessage.error(error?.message || '加载情节进展失败')
  }
}

const openPlotDialog = () => {
  plotForm.value = {
    chapter_id: undefined,
    core_event: '',
    plot_status: '',
    character_changes: '',
    foreshadowing_ops: '',
    mood: ''
  }
  showPlotDialog.value = true
}

const handleSavePlot = async () => {
  if (!plotForm.value.chapter_id) {
    ElMessage.warning('请选择章节')
    return
  }
  
  try {
    await plotProgressApi.create(projectId, plotForm.value)
    ElMessage.success('创建成功')
    showPlotDialog.value = false
    loadPlotProgress()
  } catch (error) {
    ElMessage.error(error?.message || '创建失败')
  }
}

// ==================== 伏笔 ====================
const loadForeshadowing = async () => {
  try {
    const params: any = {}
    if (forshadowFilter.value.status) params.status = forshadowFilter.value.status
    if (forshadowFilter.value.plot_line) params.plot_line = forshadowFilter.value.plot_line
    foreshadowingList.value = await foreshadowingApi.list(projectId, params)
  } catch (error) {
    ElMessage.error(error?.message || '加载伏笔失败')
  }
}

const openForshadowDialog = () => {
  forshadowForm.value = {
    code: `F${String(foreshadowingList.value.length + 1).padStart(2, '0')}`,
    description: '',
    foreshadowing_type: '线索',
    plot_line: '主线',
    expected_recycle: '',
    related_characters: '',
    notes: ''
  }
  showForshadowDialog.value = true
}

const handleSaveForshadow = async () => {
  if (!forshadowForm.value.code?.trim()) {
    ElMessage.warning('请输入伏笔编码')
    return
  }
  
  try {
    await foreshadowingApi.create(projectId, forshadowForm.value)
    ElMessage.success('创建成功')
    showForshadowDialog.value = false
    loadForeshadowing()
  } catch (error) {
    ElMessage.error(error?.message || '创建失败')
  }
}

const handleDeleteForshadow = async (item: Foreshadowing) => {
  try {
    await ElMessageBox.confirm(`确定删除伏笔 ${item.code}？`, '确认', { type: 'warning' })
    await foreshadowingApi.delete(item.id)
    ElMessage.success('已删除')
    loadForeshadowing()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error?.message || '删除失败')
  }
}

const getStatusLabel = (status: string) => {
  return forshadowStatuses.find(s => s.value === status)?.label || status
}

const getStatusType = (status: string) => {
  switch (status) {
    case 'planned': return 'info'
    case 'setup': return 'warning'
    case 'recycled': return 'success'
    case 'abandoned': return 'danger'
    default: return ''
  }
}

// ==================== 卷级摘要 ====================
const loadVolumeSummaries = async () => {
  try {
    volumeSummaryList.value = await volumeSummaryApi.list(projectId)
  } catch (error) {
    ElMessage.error(error?.message || '加载卷级摘要失败')
  }
}

const openVolumeDialog = () => {
  volumeForm.value = {
    volume_number: volumeSummaryList.value.length + 1,
    title: '',
    chapter_range: '',
    total_word_count: 0,
    summary: ''
  }
  showVolumeDialog.value = true
}

const handleSaveVolume = async () => {
  if (!volumeForm.value.title?.trim()) {
    ElMessage.warning('请输入卷标题')
    return
  }
  
  try {
    await volumeSummaryApi.create(projectId, volumeForm.value)
    ElMessage.success('创建成功')
    showVolumeDialog.value = false
    loadVolumeSummaries()
  } catch (error) {
    ElMessage.error(error?.message || '创建失败')
  }
}

const handleDeleteVolume = async (item: VolumeSummary) => {
  try {
    await ElMessageBox.confirm(`确定删除第${item.volume_number}卷？`, '确认', { type: 'warning' })
    await volumeSummaryApi.delete(item.id)
    ElMessage.success('已删除')
    loadVolumeSummaries()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error?.message || '删除失败')
  }
}

// 返回项目
const goBack = () => {
  router.push(`/projects/${projectId}`)
}

onMounted(() => {
  loadChapters()
  loadPlotProgress()
  loadForeshadowing()
  loadVolumeSummaries()
})
</script>

<template>
  <div class="indices-page">
    <div class="page-header">
      <div class="header-left">
        <el-button @click="goBack">
          <el-icon><ArrowLeft /></el-icon>
          返回项目
        </el-button>
        <h2>索引管理</h2>
      </div>
    </div>
    
    <el-tabs v-model="activeTab" class="indices-tabs">
      <!-- 情节进展 -->
      <el-tab-pane label="情节进展" name="plot">
        <div class="tab-header">
          <span>记录每章的核心事件和情节状态</span>
          <el-button type="primary" size="small" @click="openPlotDialog">
            <el-icon><Plus /></el-icon>
            添加记录
          </el-button>
        </div>
        
        <el-table :data="plotProgressList" stripe>
          <el-table-column label="章节" width="100">
            <template #default="{ row }">
              {{ chapters.find(c => c.id === row.chapter_id)?.chapter_number || '-' }}章
            </template>
          </el-table-column>
          <el-table-column prop="core_event" label="核心事件" min-width="200" show-overflow-tooltip />
          <el-table-column prop="mood" label="情绪基调" width="120" />
          <el-table-column prop="plot_status" label="情节状态" min-width="150" show-overflow-tooltip />
          <el-table-column label="时间" width="180">
            <template #default="{ row }">
              {{ row.created_at ? new Date(row.created_at).toLocaleString() : '-' }}
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
      
      <!-- 伏笔追踪 -->
      <el-tab-pane label="伏笔追踪" name="foreshadowing">
        <div class="tab-header">
          <div class="filter-area">
            <el-select v-model="forshadowFilter.status" placeholder="状态筛选" clearable size="small" @change="loadForeshadowing">
              <el-option v-for="s in forshadowStatuses" :key="s.value" :label="s.label" :value="s.value" />
            </el-select>
            <el-select v-model="forshadowFilter.plot_line" placeholder="情节线" clearable size="small" @change="loadForeshadowing">
              <el-option v-for="l in plotLines" :key="l.value" :label="l.label" :value="l.value" />
            </el-select>
          </div>
          <el-button type="primary" size="small" @click="openForshadowDialog">
            <el-icon><Plus /></el-icon>
            添加伏笔
          </el-button>
        </div>
        
        <el-table :data="foreshadowingList" stripe>
          <el-table-column prop="code" label="编码" width="80" />
          <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
          <el-table-column prop="foreshadowing_type" label="类型" width="80" />
          <el-table-column prop="plot_line" label="情节线" width="100" />
          <el-table-column prop="expected_recycle" label="预计回收" width="120" show-overflow-tooltip />
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="getStatusType(row.status)" size="small">
                {{ getStatusLabel(row.status) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="100">
            <template #default="{ row }">
              <el-button type="danger" text size="small" @click="handleDeleteForshadow(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
      
      <!-- 卷级摘要 -->
      <el-tab-pane label="卷级摘要" name="volume">
        <div class="tab-header">
          <span>每卷结束后生成的摘要，用于跨卷衔接</span>
          <el-button type="primary" size="small" @click="openVolumeDialog">
            <el-icon><Plus /></el-icon>
            添加摘要
          </el-button>
        </div>
        
        <div class="volume-list">
          <el-card v-for="vol in volumeSummaryList" :key="vol.id" class="volume-card">
            <template #header>
              <div class="volume-header">
                <div>
                  <strong>第{{ vol.volume_number }}卷</strong>
                  <span v-if="vol.title" style="margin-left: 10px">{{ vol.title }}</span>
                </div>
                <div>
                  <el-tag size="small">{{ vol.chapter_range || '未设置' }}</el-tag>
                  <el-tag size="small" type="info" style="margin-left: 5px">{{ vol.total_word_count }}字</el-tag>
                  <el-button type="danger" text size="small" @click="handleDeleteVolume(vol)" style="margin-left: 10px">删除</el-button>
                </div>
              </div>
            </template>
            <div class="volume-summary">
              {{ vol.summary || '暂无摘要' }}
            </div>
          </el-card>
          
          <el-empty v-if="volumeSummaryList.length === 0" description="暂无卷级摘要" />
        </div>
      </el-tab-pane>
    </el-tabs>
    
    <!-- 情节进展对话框 -->
    <el-dialog v-model="showPlotDialog" title="添加情节进展" width="500px">
      <el-form :model="plotForm" label-width="80px">
        <el-form-item label="章节" required>
          <el-select v-model="plotForm.chapter_id" placeholder="选择章节" style="width: 100%">
            <el-option 
              v-for="ch in chapters" 
              :key="ch.id" 
              :label="`第${ch.chapter_number}章 ${ch.title || ''}`" 
              :value="ch.id" 
            />
          </el-select>
        </el-form-item>
        <el-form-item label="核心事件">
          <el-input v-model="plotForm.core_event" type="textarea" :rows="2" placeholder="本章的核心事件" />
        </el-form-item>
        <el-form-item label="情绪基调">
          <el-input v-model="plotForm.mood" placeholder="如：紧张、温馨、悬疑" />
        </el-form-item>
        <el-form-item label="情节状态">
          <el-input v-model="plotForm.plot_status" type="textarea" :rows="2" placeholder="各情节线的状态" />
        </el-form-item>
        <el-form-item label="角色变化">
          <el-input v-model="plotForm.character_changes" type="textarea" :rows="2" placeholder="角色状态变化" />
        </el-form-item>
        <el-form-item label="伏笔操作">
          <el-input v-model="plotForm.foreshadowing_ops" type="textarea" :rows="2" placeholder="伏笔的埋设/回收" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showPlotDialog = false">取消</el-button>
        <el-button type="primary" @click="handleSavePlot">保存</el-button>
      </template>
    </el-dialog>
    
    <!-- 伏笔对话框 -->
    <el-dialog v-model="showForshadowDialog" title="添加伏笔" width="500px">
      <el-form :model="forshadowForm" label-width="80px">
        <el-form-item label="编码" required>
          <el-input v-model="forshadowForm.code" placeholder="如：F01" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="forshadowForm.description" type="textarea" :rows="2" placeholder="伏笔描述" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="forshadowForm.foreshadowing_type" style="width: 100%">
            <el-option v-for="t in forshadowTypes" :key="t.value" :label="t.label" :value="t.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="情节线">
          <el-select v-model="forshadowForm.plot_line" style="width: 100%">
            <el-option v-for="l in plotLines" :key="l.value" :label="l.label" :value="l.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="预计回收">
          <el-input v-model="forshadowForm.expected_recycle" placeholder="如：Ch10-15 或 第二卷" />
        </el-form-item>
        <el-form-item label="关联角色">
          <el-input v-model="forshadowForm.related_characters" placeholder="关联的角色" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="forshadowForm.notes" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showForshadowDialog = false">取消</el-button>
        <el-button type="primary" @click="handleSaveForshadow">保存</el-button>
      </template>
    </el-dialog>
    
    <!-- 卷级摘要对话框 -->
    <el-dialog v-model="showVolumeDialog" title="添加卷级摘要" width="600px">
      <el-form :model="volumeForm" label-width="80px">
        <el-form-item label="卷号" required>
          <el-input-number v-model="volumeForm.volume_number" :min="1" />
        </el-form-item>
        <el-form-item label="卷标题">
          <el-input v-model="volumeForm.title" placeholder="如：启程" />
        </el-form-item>
        <el-form-item label="章节范围">
          <el-input v-model="volumeForm.chapter_range" placeholder="如：Ch01-Ch60" />
        </el-form-item>
        <el-form-item label="总字数">
          <el-input-number v-model="volumeForm.total_word_count" :min="0" :step="10000" />
        </el-form-item>
        <el-form-item label="摘要">
          <el-input v-model="volumeForm.summary" type="textarea" :rows="8" placeholder="本卷的主要情节、角色发展、伏笔状态等" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showVolumeDialog = false">取消</el-button>
        <el-button type="primary" @click="handleSaveVolume">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped lang="scss">
.indices-page {
  background: #fff;
  padding: 20px;
  border-radius: 8px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  
  .header-left {
    display: flex;
    align-items: center;
    gap: 15px;
    
    h2 {
      margin: 0;
      color: #303133;
    }
  }
}

.indices-tabs {
  :deep(.el-tabs__header) {
    margin-bottom: 20px;
  }
}

.tab-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
  
  span {
    color: #909399;
    font-size: 14px;
  }
  
  .filter-area {
    display: flex;
    gap: 10px;
  }
}

.volume-list {
  .volume-card {
    margin-bottom: 15px;
    
    .volume-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    
    .volume-summary {
      color: #606266;
      font-size: 14px;
      line-height: 1.6;
      white-space: pre-wrap;
    }
  }
}
</style>
