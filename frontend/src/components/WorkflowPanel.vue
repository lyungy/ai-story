<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/api/client'

const router = useRouter()
const workflow = ref<any>(null)
const loading = ref(false)
const showQuickStart = ref(false)

// 快速开始表单
const quickStartForm = ref({
  name: '',
  genre: '玄幻',
  description: '',
  target_word_count: 10000,
  use_template: true
})

const genreOptions = [
  '玄幻', '仙侠', '都市', '科幻', '悬疑', '历史', '言情', '武侠', '奇幻', '其他'
]

const props = defineProps<{
  projectId: number
}>()

// 加载工作流状态
const loadWorkflow = async () => {
  loading.value = true
  try {
    workflow.value = await api.get(`/projects/${props.projectId}/workflow`)
  } catch (error) {
    console.error('加载工作流失败:', error)
  } finally {
    loading.value = false
  }
}

// 获取步骤状态图标
const getStepIcon = (status: string) => {
  switch (status) {
    case 'completed': return '✅'
    case 'in_progress': return '🔵'
    case 'pending': return '⚪'
    default: return '⚪'
  }
}

// 获取步骤状态类型
const getStepStatus = (status: string) => {
  switch (status) {
    case 'completed': return 'success'
    case 'in_progress': return 'primary'
    case 'pending': return 'info'
    default: return 'info'
  }
}

// 跳转到对应页面
const goToStep = (step: any) => {
  const routes: Record<number, string> = {
    1: `/projects/${props.projectId}`,
    2: `/projects/${props.projectId}/worldbuilding`,
    3: `/projects/${props.projectId}/characters`,
    4: `/projects/${props.projectId}/outline`,
    5: `/projects/${props.projectId}/chapters`,
    6: `/projects/${props.projectId}/consistency`,
    7: `/projects/${props.projectId}/export`
  }
  
  const route = routes[step.step]
  if (route) {
    router.push(route)
  }
}

// 快速开始
const handleQuickStart = async () => {
  if (!quickStartForm.value.name) {
    ElMessage.warning('请输入项目名称')
    return
  }
  
  try {
    const result = await api.post('/workflow/quick-start', quickStartForm.value)
    ElMessage.success(result.message)
    showQuickStart.value = false
    
    // 跳转到新项目
    router.push(`/projects/${result.project_id}`)
  } catch (error) {
    ElMessage.error(error?.message || '创建失败')
  }
}

// 计算进度条颜色
const progressColor = computed(() => {
  const percent = workflow.value?.progress_percent || 0
  if (percent >= 100) return '#67c23a'
  if (percent >= 60) return '#409eff'
  if (percent >= 30) return '#e6a23c'
  return '#909399'
})

onMounted(loadWorkflow)
</script>

<template>
  <div class="workflow-panel">
    <!-- 头部 -->
    <div class="workflow-header">
      <div class="header-left">
        <h3>📝 创作工作流</h3>
        <el-tag v-if="workflow" :type="workflow.progress_percent >= 100 ? 'success' : 'primary'">
          {{ workflow.progress_percent >= 100 ? '已完成' : '进行中' }}
        </el-tag>
      </div>
      
      <el-button type="primary" size="small" @click="showQuickStart = true">
        <el-icon><Plus /></el-icon>
        快速开始
      </el-button>
    </div>
    
    <!-- 进度条 -->
    <div v-if="workflow" class="progress-section">
      <el-progress
        :percentage="workflow.progress_percent"
        :color="progressColor"
        :stroke-width="10"
      />
      <span class="progress-text">
        {{ workflow.current_step }}/{{ workflow.total_steps }} 步骤
      </span>
    </div>
    
    <!-- 步骤列表 -->
    <div v-if="workflow" class="steps-list">
      <div
        v-for="step in workflow.steps"
        :key="step.step"
        class="step-item"
        :class="{ 'step-active': step.status === 'in_progress', 'step-completed': step.status === 'completed' }"
        @click="goToStep(step)"
      >
        <div class="step-icon">{{ getStepIcon(step.status) }}</div>
        
        <div class="step-content">
          <div class="step-header">
            <span class="step-number">步骤{{ step.step }}</span>
            <span class="step-name">{{ step.name }}</span>
            <el-tag :type="getStepStatus(step.status)" size="small">
              {{ step.status === 'completed' ? '已完成' : step.status === 'in_progress' ? '进行中' : '待开始' }}
            </el-tag>
          </div>
          
          <div class="step-desc">{{ step.description }}</div>
          
          <!-- 步骤详情 -->
          <div v-if="step.data && Object.keys(step.data).length > 0" class="step-details">
            <template v-if="step.step === 1">
              <span v-if="step.data.name">📖 {{ step.data.name }}</span>
              <span v-if="step.data.genre">📚 {{ step.data.genre }}</span>
            </template>
            
            <template v-else-if="step.step === 2">
              <span>🌍 {{ step.data.items_count || 0 }}项设定</span>
            </template>
            
            <template v-else-if="step.step === 3">
              <span>👤 {{ step.data.characters_count || 0 }}个角色</span>
              <span v-if="step.data.main_count">(主角{{ step.data.main_count }}个)</span>
            </template>
            
            <template v-else-if="step.step === 4">
              <span>📌 {{ step.data.foreshadowing_count || 0 }}条伏笔</span>
            </template>
            
            <template v-else-if="step.step === 5">
              <span>✍️ {{ step.data.chapters_count || 0 }}章</span>
              <span>{{ step.data.total_words || 0 }}字</span>
              <el-progress
                v-if="step.data.progress_percent"
                :percentage="step.data.progress_percent"
                :show-text="false"
                :stroke-width="4"
                style="width: 100px;"
              />
            </template>
          </div>
        </div>
        
        <el-icon class="step-arrow"><ArrowRight /></el-icon>
      </div>
    </div>
    
    <!-- 加载状态 -->
    <div v-if="loading" class="loading-state">
      <el-icon class="is-loading"><Loading /></el-icon>
      <span>加载中...</span>
    </div>
    
    <!-- 快速开始对话框 -->
    <el-dialog
      v-model="showQuickStart"
      title="快速开始创作"
      width="500px"
    >
      <el-form :model="quickStartForm" label-width="100px">
        <el-form-item label="项目名称" required>
          <el-input v-model="quickStartForm.name" placeholder="输入你的小说名称" />
        </el-form-item>
        
        <el-form-item label="小说类型">
          <el-select v-model="quickStartForm.genre" style="width: 100%">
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
            v-model="quickStartForm.description"
            type="textarea"
            :rows="3"
            placeholder="简单描述你的故事..."
          />
        </el-form-item>
        
        <el-form-item label="目标字数">
          <el-input-number
            v-model="quickStartForm.target_word_count"
            :min="5000"
            :max="1000000"
            :step="5000"
          />
          <span style="margin-left: 10px">字</span>
        </el-form-item>
        
        <el-form-item label="使用模板">
          <el-switch v-model="quickStartForm.use_template" />
          <span class="form-tip">使用模板可以快速开始</span>
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showQuickStart = false">取消</el-button>
        <el-button type="primary" @click="handleQuickStart">开始创作</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped lang="scss">
.workflow-panel {
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
}

.workflow-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  
  .header-left {
    display: flex;
    align-items: center;
    gap: 12px;
    
    h3 {
      margin: 0;
      font-size: 18px;
    }
  }
}

.progress-section {
  margin-bottom: 24px;
  display: flex;
  align-items: center;
  gap: 16px;
  
  .el-progress {
    flex: 1;
  }
  
  .progress-text {
    font-size: 14px;
    color: #606266;
    white-space: nowrap;
  }
}

.steps-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.step-item {
  display: flex;
  align-items: flex-start;
  gap: 16px;
  padding: 16px;
  background: #f8f9fa;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  border: 2px solid transparent;
  
  &:hover {
    background: #f0f2f5;
    transform: translateX(4px);
  }
  
  &.step-active {
    background: #ecf5ff;
    border-color: #409eff;
  }
  
  &.step-completed {
    background: #f0f9eb;
    
    .step-icon {
      opacity: 1;
    }
  }
}

.step-icon {
  font-size: 24px;
  min-width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.step-content {
  flex: 1;
}

.step-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 6px;
  
  .step-number {
    font-size: 12px;
    color: #909399;
  }
  
  .step-name {
    font-weight: 600;
    font-size: 15px;
  }
}

.step-desc {
  font-size: 13px;
  color: #606266;
  margin-bottom: 8px;
}

.step-details {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  font-size: 12px;
  color: #909399;
  
  span {
    display: flex;
    align-items: center;
    gap: 4px;
  }
}

.step-arrow {
  color: #c0c4cc;
  margin-top: 8px;
}

.loading-state {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 40px;
  color: #909399;
}

.form-tip {
  margin-left: 10px;
  font-size: 12px;
  color: #909399;
}
</style>
