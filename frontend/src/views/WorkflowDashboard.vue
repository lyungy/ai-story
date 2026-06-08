<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '@/api/client'

const router = useRouter()
const route = useRoute()
const projectId = route.params.id

const workflow = ref<any>(null)
const loading = ref(false)

// 加载工作流状态
const loadWorkflow = async () => {
  loading.value = true
  try {
    workflow.value = await api.get(`/projects/${projectId}/workflow`)
  } catch (error) {
    ElMessage.error(error?.message || '加载工作流失败')
  } finally {
    loading.value = false
  }
}

// 获取步骤状态图标
const getStepStatus = (step: any) => {
  if (step.status === 'completed') return '✅'
  if (step.status === 'in_progress') return '🔄'
  return '⏳'
}

// 获取步骤状态类
const getStepClass = (step: any) => {
  if (step.status === 'completed') return 'completed'
  if (step.status === 'in_progress') return 'current'
  return 'pending'
}

// 跳转到步骤
const goToStep = (step: any) => {
  router.push(step.route)
}

// 计算进度百分比
const progressPercent = computed(() => {
  return workflow.value?.progress || 0
})

// 格式化字数
const formatWords = (count: number) => {
  if (count >= 10000) return `${(count / 10000).toFixed(1)}万字`
  return `${count}字`
}

onMounted(loadWorkflow)
</script>

<template>
  <div class="workflow-page" v-loading="loading">
    <div class="workflow-header">
      <div class="header-left">
        <el-button @click="router.push('/')" text>
          <el-icon><ArrowLeft /></el-icon>
          返回
        </el-button>
        <h1>{{ workflow?.project_name || '小说工作台' }}</h1>
      </div>
      <div class="header-right">
        <el-button @click="router.push(`/projects/${projectId}/export`)">
          <el-icon><Download /></el-icon>
          导出
        </el-button>
        <el-button @click="router.push(`/projects/${projectId}/settings`)">
          <el-icon><Setting /></el-icon>
          设置
        </el-button>
      </div>
    </div>
    
    <!-- 进度概览 -->
    <div class="progress-section">
      <div class="progress-card">
        <div class="progress-header">
          <span class="progress-title">写作进度</span>
          <span class="progress-value">{{ progressPercent }}%</span>
        </div>
        <el-progress 
          :percentage="progressPercent" 
          :stroke-width="20"
          :format="(p) => ''"
        />
        <div class="progress-stats">
          <div class="stat-item">
            <span class="stat-label">已完成</span>
            <span class="stat-value">{{ workflow?.stats?.completed_chapters || 0 }}章</span>
          </div>
          <div class="stat-item">
            <span class="stat-label">总字数</span>
            <span class="stat-value">{{ formatWords(workflow?.stats?.total_words || 0) }}</span>
          </div>
          <div class="stat-item">
            <span class="stat-label">目标</span>
            <span class="stat-value">{{ formatWords(workflow?.stats?.target_words || 50000) }}</span>
          </div>
        </div>
      </div>
    </div>
    
    <!-- 工作流步骤 -->
    <div class="steps-section">
      <h2>写作流程</h2>
      <div class="steps-container">
        <div 
          v-for="(step, index) in workflow?.steps" 
          :key="step.id"
          :class="['step-card', getStepClass(step)]"
          @click="goToStep(step)"
        >
          <div class="step-connector" v-if="index > 0">
            <el-icon><ArrowRight /></el-icon>
          </div>
          
          <div class="step-content">
            <div class="step-icon">{{ step.icon }}</div>
            <div class="step-info">
              <div class="step-header">
                <span class="step-number">步骤{{ step.id }}</span>
                <span class="step-status">{{ getStepStatus(step) }}</span>
              </div>
              <h3>{{ step.name }}</h3>
              <p>{{ step.description }}</p>
              <div class="step-meta">
                <span class="items-count">
                  {{ step.items_count }}项
                  <template v-if="step.status !== 'completed'">
                    / 最少{{ step.min_required }}项
                  </template>
                </span>
              </div>
            </div>
            <el-icon class="step-arrow"><ArrowRight /></el-icon>
          </div>
        </div>
      </div>
    </div>
    
    <!-- 快速操作 -->
    <div class="quick-actions">
      <h2>快速操作</h2>
      <div class="actions-grid">
        <el-card 
          class="action-card" 
          shadow="hover"
          @click="router.push(`/projects/${projectId}/worldbuilding`)"
        >
          <el-icon :size="32"><MapLocation /></el-icon>
          <span>编辑世界观</span>
        </el-card>
        
        <el-card 
          class="action-card" 
          shadow="hover"
          @click="router.push(`/projects/${projectId}/characters`)"
        >
          <el-icon :size="32"><User /></el-icon>
          <span>管理角色</span>
        </el-card>
        
        <el-card 
          class="action-card" 
          shadow="hover"
          @click="router.push(`/projects/${projectId}/indices`)"
        >
          <el-icon :size="32"><List /></el-icon>
          <span>伏笔追踪</span>
        </el-card>
        
        <el-card 
          class="action-card" 
          shadow="hover"
          @click="router.push(`/projects/${projectId}/consistency`)"
        >
          <el-icon :size="32"><CircleCheck /></el-icon>
          <span>一致性检查</span>
        </el-card>
      </div>
    </div>
  </div>
</template>

<style scoped lang="scss">
.workflow-page {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
}

.workflow-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
  
  .header-left {
    display: flex;
    align-items: center;
    gap: 15px;
    
    h1 {
      margin: 0;
      font-size: 24px;
    }
  }
  
  .header-right {
    display: flex;
    gap: 10px;
  }
}

.progress-section {
  margin-bottom: 40px;
  
  .progress-card {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    border-radius: 12px;
    padding: 24px;
    color: white;
    
    .progress-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 15px;
      
      .progress-title {
        font-size: 16px;
        opacity: 0.9;
      }
      
      .progress-value {
        font-size: 28px;
        font-weight: bold;
      }
    }
    
    :deep(.el-progress-bar__outer) {
      background-color: rgba(255, 255, 255, 0.3);
    }
    
    :deep(.el-progress-bar__inner) {
      background-color: #fff;
    }
    
    .progress-stats {
      display: flex;
      justify-content: space-around;
      margin-top: 20px;
      
      .stat-item {
        text-align: center;
        
        .stat-label {
          display: block;
          font-size: 12px;
          opacity: 0.8;
          margin-bottom: 5px;
        }
        
        .stat-value {
          font-size: 18px;
          font-weight: 600;
        }
      }
    }
  }
}

.steps-section {
  margin-bottom: 40px;
  
  h2 {
    margin-bottom: 20px;
    font-size: 20px;
  }
  
  .steps-container {
    display: flex;
    gap: 0;
    position: relative;
    
    .step-card {
      flex: 1;
      cursor: pointer;
      transition: all 0.3s;
      position: relative;
      
      .step-connector {
        position: absolute;
        left: -10px;
        top: 50%;
        transform: translateY(-50%);
        color: #dcdfe6;
        z-index: 1;
      }
      
      .step-content {
        background: white;
        border-radius: 12px;
        padding: 20px;
        border: 2px solid #ebeef5;
        transition: all 0.3s;
        height: 100%;
        display: flex;
        flex-direction: column;
        
        &:hover {
          border-color: #409eff;
          box-shadow: 0 4px 12px rgba(64, 158, 255, 0.2);
        }
        
        .step-icon {
          font-size: 36px;
          margin-bottom: 15px;
        }
        
        .step-info {
          flex: 1;
          
          .step-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
            
            .step-number {
              font-size: 12px;
              color: #909399;
            }
            
            .step-status {
              font-size: 16px;
            }
          }
          
          h3 {
            margin: 0 0 8px 0;
            font-size: 16px;
          }
          
          p {
            margin: 0;
            font-size: 13px;
            color: #606266;
            line-height: 1.5;
          }
          
          .step-meta {
            margin-top: 15px;
            
            .items-count {
              font-size: 12px;
              color: #909399;
            }
          }
        }
        
        .step-arrow {
          position: absolute;
          right: 10px;
          top: 50%;
          transform: translateY(-50%);
          color: #c0c4cc;
        }
      }
      
      &.completed .step-content {
        border-color: #67c23a;
        background: linear-gradient(to bottom, #f0f9eb, white);
      }
      
      &.current .step-content {
        border-color: #409eff;
        background: linear-gradient(to bottom, #ecf5ff, white);
        box-shadow: 0 4px 12px rgba(64, 158, 255, 0.2);
      }
      
      &.pending .step-content {
        opacity: 0.7;
      }
    }
  }
}

.quick-actions {
  h2 {
    margin-bottom: 20px;
    font-size: 20px;
  }
  
  .actions-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 20px;
    
    .action-card {
      cursor: pointer;
      text-align: center;
      padding: 20px;
      transition: all 0.3s;
      
      &:hover {
        transform: translateY(-5px);
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.1);
      }
      
      .el-icon {
        color: #409eff;
        margin-bottom: 10px;
      }
      
      span {
        display: block;
        font-size: 14px;
        color: #606266;
      }
    }
  }
}

@media (max-width: 768px) {
  .steps-container {
    flex-direction: column;
    gap: 15px;
    
    .step-connector {
      display: none;
    }
  }
  
  .actions-grid {
    grid-template-columns: repeat(2, 1fr) !important;
  }
}
</style>
