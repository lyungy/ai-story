<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { aiApi } from '@/api'
import type { AIProvider } from '@/api'

const providers = ref<AIProvider[]>([])
const defaultProvider = ref('')
const defaultModel = ref('')

// 加载AI配置
const loadConfig = async () => {
  try {
    const result = await aiApi.getProviders()
    providers.value = result.providers
    defaultProvider.value = result.default_provider
    defaultModel.value = result.default_model
  } catch (error) {
    console.error('加载配置失败:', error)
  }
}

onMounted(loadConfig)
</script>

<template>
  <div class="settings">
    <h2>系统设置</h2>
    
    <!-- AI配置 -->
    <el-card class="setting-card">
      <template #header>
        <span>AI配置</span>
      </template>
      
      <el-descriptions :column="1" border>
        <el-descriptions-item label="默认提供商">{{ defaultProvider }}</el-descriptions-item>
        <el-descriptions-item label="默认模型">{{ defaultModel }}</el-descriptions-item>
      </el-descriptions>
      
      <h4 style="margin-top: 20px;">可用提供商</h4>
      
      <div v-for="provider in providers" :key="provider.name" class="provider-item">
        <h5>{{ provider.name }}</h5>
        <el-table :data="provider.models" size="small">
          <el-table-column prop="id" label="模型ID" />
          <el-table-column prop="name" label="名称" />
          <el-table-column label="推理能力">
            <template #default="{ row }">
              <el-tag :type="row.reasoning ? 'success' : 'info'" size="small">
                {{ row.reasoning ? '支持' : '不支持' }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-card>
    
    <!-- 配置说明 -->
    <el-card class="setting-card">
      <template #header>
        <span>配置说明</span>
      </template>
      
      <p>AI配置通过项目根目录的 <code>config.yaml</code> 文件管理。</p>
      <p>修改配置后需要重启后端服务。</p>
      
      <el-divider />
      
      <h4>配置文件示例</h4>
      <pre class="config-example">
llm:
  providers:
    - name: MiMo
      provider: openai
      api_key: your-api-key
      base_url: https://api.example.com/v1
      models:
        - id: model-id
          name: Model Name</pre>
    </el-card>
  </div>
</template>

<style scoped lang="scss">
.settings {
  max-width: 800px;
  margin: 0 auto;
  
  h2 {
    margin-bottom: 20px;
    color: #303133;
  }
}

.setting-card {
  margin-bottom: 20px;
}

.provider-item {
  margin-top: 15px;
  
  h5 {
    margin-bottom: 10px;
    color: #606266;
  }
}

.config-example {
  background: #f5f7fa;
  padding: 15px;
  border-radius: 4px;
  font-family: monospace;
  font-size: 14px;
  line-height: 1.6;
  overflow-x: auto;
}

code {
  background: #f5f7fa;
  padding: 2px 6px;
  border-radius: 3px;
  font-family: monospace;
}
</style>
