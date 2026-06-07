<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { consistencyApi, aiApi } from '@/api'
import type { AIProvider } from '@/api'

const route = useRoute()
const router = useRouter()
const projectId = Number(route.params.id)

const aiProviders = ref<AIProvider[]>([])
const selectedProvider = ref('')
const selectedModel = ref('')
const checkTypes = ref(['character', 'plot', 'world', 'foreshadowing'])
const checking = ref(false)
const report = ref('')

// 检查类型选项
const checkTypeOptions = [
  { value: 'character', label: '角色一致性' },
  { value: 'plot', label: '情节逻辑' },
  { value: 'world', label: '世界观遵守' },
  { value: 'foreshadowing', label: '伏笔管理' }
]

// 加载AI提供商
const loadProviders = async () => {
  try {
    const result = await aiApi.getProviders()
    aiProviders.value = result.providers
    selectedProvider.value = result.default_provider
    selectedModel.value = result.default_model
  } catch (error) {
    console.error('加载AI提供商失败:', error)
  }
}

// 执行检查
const handleCheck = async () => {
  if (!selectedProvider.value || !selectedModel.value) {
    ElMessage.warning('请选择AI模型')
    return
  }
  
  checking.value = true
  report.value = ''
  
  try {
    const result = await consistencyApi.check(projectId, {
      provider: selectedProvider.value,
      model: selectedModel.value,
      check_types: checkTypes.value
    })
    
    if (result.success) {
      report.value = result.report
      ElMessage.success('检查完成')
    }
  } catch (error) {
    ElMessage.error(error?.message || '检查失败')
  } finally {
    checking.value = false
  }
}

// 返回项目
const goBack = () => {
  router.push(`/projects/${projectId}`)
}

onMounted(loadProviders)
</script>

<template>
  <div class="consistency-page">
    <div class="page-header">
      <div class="header-left">
        <el-button @click="goBack">
          <el-icon><ArrowLeft /></el-icon>
          返回项目
        </el-button>
        <h2>一致性检查</h2>
      </div>
    </div>
    
    <div class="check-container">
      <!-- 检查配置 -->
      <el-card class="config-card">
        <template #header>
          <span>检查配置</span>
        </template>
        
        <el-form label-width="100px">
          <el-form-item label="AI提供商">
            <el-select v-model="selectedProvider" style="width: 100%">
              <el-option
                v-for="p in aiProviders"
                :key="p.name"
                :label="p.name"
                :value="p.name"
              />
            </el-select>
          </el-form-item>
          
          <el-form-item label="模型">
            <el-select v-model="selectedModel" style="width: 100%">
              <template v-for="p in aiProviders" :key="p.name">
                <el-option
                  v-if="p.name === selectedProvider"
                  v-for="m in p.models"
                  :key="m.id"
                  :label="m.name"
                  :value="m.id"
                />
              </template>
            </el-select>
          </el-form-item>
          
          <el-form-item label="检查类型">
            <el-checkbox-group v-model="checkTypes">
              <el-checkbox
                v-for="option in checkTypeOptions"
                :key="option.value"
                :value="option.value"
              >
                {{ option.label }}
              </el-checkbox>
            </el-checkbox-group>
          </el-form-item>
          
          <el-form-item>
            <el-button
              type="primary"
              :loading="checking"
              @click="handleCheck"
              style="width: 100%"
            >
              <el-icon><Search /></el-icon>
              开始检查
            </el-button>
          </el-form-item>
        </el-form>
      </el-card>
      
      <!-- 检查结果 -->
      <el-card class="report-card">
        <template #header>
          <span>检查报告</span>
        </template>
        
        <div v-if="checking" class="loading-state">
          <el-icon class="is-loading" :size="32"><Loading /></el-icon>
          <p>正在检查中，请稍候...</p>
        </div>
        
        <div v-else-if="report" class="report-content">
          <pre>{{ report }}</pre>
        </div>
        
        <el-empty v-else description="点击开始检查，AI将分析您的小说内容" />
      </el-card>
    </div>
  </div>
</template>

<style scoped lang="scss">
.consistency-page {
  background: #fff;
  padding: 20px;
  border-radius: 8px;
}

.page-header {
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

.check-container {
  display: flex;
  gap: 20px;
}

.config-card {
  width: 400px;
  flex-shrink: 0;
}

.report-card {
  flex: 1;
  
  .loading-state {
    text-align: center;
    padding: 60px 0;
    color: #909399;
    
    p {
      margin-top: 15px;
    }
  }
  
  .report-content {
    pre {
      white-space: pre-wrap;
      word-wrap: break-word;
      font-family: 'PingFang SC', 'Microsoft YaHei', sans-serif;
      font-size: 14px;
      line-height: 1.8;
      color: #303133;
      background: #f5f7fa;
      padding: 20px;
      border-radius: 4px;
      max-height: 600px;
      overflow-y: auto;
    }
  }
}
</style>
