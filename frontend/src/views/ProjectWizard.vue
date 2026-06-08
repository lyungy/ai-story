<script setup lang="ts">
import { ref, reactive, markRaw } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Edit, User, Check, Notebook } from '@element-plus/icons-vue'
import api from '@/api/client'

const router = useRouter()
const currentStep = ref(0)

// 项目基础信息
const form = reactive({
  name: '',
  description: '',
  author: '',
  genre: '都市',
  target_word_count: 100000,
  
  // 世界观
  world_type: '',
  core_rules: '',
  power_system: '',
  
  // 主角
  protagonist_name: '',
  protagonist_identity: '',
  protagonist_goal: '',
  
  // 女主
  heroine_name: '',
  heroine_identity: '',
  heroine_goal: '',
  
  // 反派
  villain_name: '',
  villain_identity: '',
  villain_goal: '',
})

const genres = ['都市', '玄幻', '科幻', '仙侠', '历史', '悬疑', '言情', '武侠', '游戏', '奇幻']
const wordCounts = [
  { label: '5万字', value: 50000 },
  { label: '10万字', value: 100000 },
  { label: '30万字', value: 300000 },
  { label: '50万字', value: 500000 },
  { label: '100万字', value: 1000000 },
]

const steps = [
  { title: '基础信息', icon: markRaw(Edit) },
  { title: '世界观设定', icon: markRaw(Notebook) },
  { title: '核心角色', icon: markRaw(User) },
  { title: '确认创建', icon: markRaw(Check) }
]

const nextStep = () => {
  if (currentStep.value < 3) {
    currentStep.value++
  }
}

const prevStep = () => {
  if (currentStep.value > 0) {
    currentStep.value--
  }
}

const handleCreate = async () => {
  try {
    // 1. 创建项目
    const project = await api.post('/projects', {
      name: form.name,
      description: form.description,
      author: form.author,
      genre: form.genre,
      target_word_count: form.target_word_count
    })
    
    // 2. 创建世界观
    if (form.world_type) {
      await api.post(`/projects/${project.id}/worldbuilding`, {
        category: 'basics',
        title: '基础设定',
        content: `作品类型：${form.genre || '未设置'}\n世界类型：${form.world_type}`,
        is_core: true
      })
    }
    if (form.core_rules) {
      await api.post(`/projects/${project.id}/worldbuilding`, {
        category: 'rules',
        title: '核心规则',
        content: `核心规则：\n${form.core_rules}${form.power_system ? '\n\n力量体系：\n' + form.power_system : ''}`,
        is_core: true
      })
    }
    
    // 3. 创建主角
    if (form.protagonist_name) {
      await api.post(`/projects/${project.id}/characters`, {
        name: form.protagonist_name,
        role_type: 'main',
        identity: form.protagonist_identity,
        profile: form.protagonist_goal
      })
    }
    
    // 4. 创建女主
    if (form.heroine_name) {
      await api.post(`/projects/${project.id}/characters`, {
        name: form.heroine_name,
        role_type: 'main',
        identity: form.heroine_identity,
        profile: form.heroine_goal
      })
    }
    
    // 5. 创建反派
    if (form.villain_name) {
      await api.post(`/projects/${project.id}/characters`, {
        name: form.villain_name,
        role_type: 'main',
        identity: form.villain_identity,
        profile: form.villain_goal
      })
    }
    
    ElMessage.success('项目创建成功！')
    router.push(`/projects/${project.id}`)
  } catch (error) {
    ElMessage.error(error?.message || '创建失败，请重试')
    console.error(error)
  }
}
</script>

<template>
  <div class="wizard-page">
    <div class="wizard-container">
      <h1>📚 创建新小说项目</h1>
      <p class="subtitle">让我们一步步构建你的小说世界</p>
      
      <!-- 步骤指示器 -->
      <el-steps :active="currentStep" finish-status="success" class="steps">
        <el-step 
          v-for="(step, index) in steps" 
          :key="index"
          :title="step.title"
          :icon="step.icon"
        />
      </el-steps>
      
      <!-- 步骤内容 -->
      <div class="step-content">
        <!-- 步骤1: 基础信息 -->
        <div v-if="currentStep === 0" class="step-panel">
          <h2>📝 基础信息</h2>
          
          <el-form label-position="top">
            <el-form-item label="小说名称" required>
              <el-input 
                v-model="form.name" 
                placeholder="例如：灭世程序员"
                size="large"
              />
            </el-form-item>
            
            <el-form-item label="小说简介">
              <el-input 
                v-model="form.description" 
                type="textarea" 
                :rows="3"
                placeholder="简单描述你的小说故事..."
              />
            </el-form-item>
            
            <el-row :gutter="20">
              <el-col :span="12">
                <el-form-item label="作者">
                  <el-input v-model="form.author" placeholder="你的笔名" />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item label="小说类型">
                  <el-select v-model="form.genre" style="width: 100%">
                    <el-option 
                      v-for="g in genres" 
                      :key="g" 
                      :label="g" 
                      :value="g" 
                    />
                  </el-select>
                </el-form-item>
              </el-col>
            </el-row>
            
            <el-form-item label="目标字数">
              <el-radio-group v-model="form.target_word_count">
                <el-radio-button 
                  v-for="wc in wordCounts" 
                  :key="wc.value" 
                  :value="wc.value"
                >
                  {{ wc.label }}
                </el-radio-button>
              </el-radio-group>
            </el-form-item>
          </el-form>
        </div>
        
        <!-- 步骤2: 世界观设定 -->
        <div v-if="currentStep === 1" class="step-panel">
          <h2>🌍 世界观设定</h2>
          <p class="hint">这些设定将帮助AI更好地理解你的故事背景</p>
          
          <el-form label-position="top">
            <el-form-item label="世界类型">
              <el-input 
                v-model="form.world_type" 
                placeholder="例如：现代都市、异世界大陆、未来科幻..."
              />
            </el-form-item>
            
            <el-form-item label="核心规则">
              <el-input 
                v-model="form.core_rules" 
                type="textarea" 
                :rows="4"
                placeholder="这个世界的核心规则是什么？例如：&#10;- 人类可以通过特殊接口编写影响现实的代码&#10;- 代码能力分为五个等级"
              />
            </el-form-item>
            
            <el-form-item label="力量体系">
              <el-input 
                v-model="form.power_system" 
                type="textarea" 
                :rows="3"
                placeholder="如果有特殊的力量体系，请描述..."
              />
            </el-form-item>
          </el-form>
        </div>
        
        <!-- 步骤3: 核心角色 -->
        <div v-if="currentStep === 2" class="step-panel">
          <h2>👥 核心角色</h2>
          <p class="hint">设定主要角色，后续可以随时添加更多角色</p>
          
          <!-- 主角 -->
          <div class="character-section">
            <h3>🌟 主角</h3>
            <el-form label-position="top">
              <el-row :gutter="20">
                <el-col :span="8">
                  <el-form-item label="姓名">
                    <el-input v-model="form.protagonist_name" placeholder="主角姓名" />
                  </el-form-item>
                </el-col>
                <el-col :span="8">
                  <el-form-item label="身份">
                    <el-input v-model="form.protagonist_identity" placeholder="例如：天才程序员" />
                  </el-form-item>
                </el-col>
                <el-col :span="8">
                  <el-form-item label="核心目标">
                    <el-input v-model="form.protagonist_goal" placeholder="他/她想要什么？" />
                  </el-form-item>
                </el-col>
              </el-row>
            </el-form>
          </div>
          
          <!-- 女主 -->
          <div class="character-section">
            <h3>💖 女主</h3>
            <el-form label-position="top">
              <el-row :gutter="20">
                <el-col :span="8">
                  <el-form-item label="姓名">
                    <el-input v-model="form.heroine_name" placeholder="女主姓名" />
                  </el-form-item>
                </el-col>
                <el-col :span="8">
                  <el-form-item label="身份">
                    <el-input v-model="form.heroine_identity" placeholder="例如：守护者特工" />
                  </el-form-item>
                </el-col>
                <el-col :span="8">
                  <el-form-item label="核心目标">
                    <el-input v-model="form.heroine_goal" placeholder="她想要什么？" />
                  </el-form-item>
                </el-col>
              </el-row>
            </el-form>
          </div>
          
          <!-- 反派 -->
          <div class="character-section">
            <h3>👹 反派</h3>
            <el-form label-position="top">
              <el-row :gutter="20">
                <el-col :span="8">
                  <el-form-item label="姓名">
                    <el-input v-model="form.villain_name" placeholder="反派姓名" />
                  </el-form-item>
                </el-col>
                <el-col :span="8">
                  <el-form-item label="身份">
                    <el-input v-model="form.villain_identity" placeholder="例如：前首席科学家" />
                  </el-form-item>
                </el-col>
                <el-col :span="8">
                  <el-form-item label="核心目标">
                    <el-input v-model="form.villain_goal" placeholder="他/她想要什么？" />
                  </el-form-item>
                </el-col>
              </el-row>
            </el-form>
          </div>
        </div>
        
        <!-- 步骤4: 确认创建 -->
        <div v-if="currentStep === 3" class="step-panel">
          <h2>✅ 确认创建</h2>
          
          <div class="summary">
            <div class="summary-item">
              <span class="label">小说名称：</span>
              <span class="value">{{ form.name || '未设置' }}</span>
            </div>
            <div class="summary-item">
              <span class="label">类型：</span>
              <span class="value">{{ form.genre }}</span>
            </div>
            <div class="summary-item">
              <span class="label">目标字数：</span>
              <span class="value">{{ form.target_word_count / 10000 }}万字</span>
            </div>
            <div class="summary-item">
              <span class="label">作者：</span>
              <span class="value">{{ form.author || '未设置' }}</span>
            </div>
            
            <el-divider />
            
            <div class="summary-item" v-if="form.world_type">
              <span class="label">世界类型：</span>
              <span class="value">{{ form.world_type }}</span>
            </div>
            
            <div class="summary-item" v-if="form.protagonist_name">
              <span class="label">主角：</span>
              <span class="value">{{ form.protagonist_name }} - {{ form.protagonist_identity }}</span>
            </div>
            
            <div class="summary-item" v-if="form.heroine_name">
              <span class="label">女主：</span>
              <span class="value">{{ form.heroine_name }} - {{ form.heroine_identity }}</span>
            </div>
            
            <div class="summary-item" v-if="form.villain_name">
              <span class="label">反派：</span>
              <span class="value">{{ form.villain_name }} - {{ form.villain_identity }}</span>
            </div>
          </div>
          
          <el-alert 
            type="info" 
            show-icon 
            :closable="false"
            title="创建后可以随时修改这些设定"
          />
        </div>
      </div>
      
      <!-- 操作按钮 -->
      <div class="wizard-actions">
        <el-button v-if="currentStep > 0" @click="prevStep">
          ← 上一步
        </el-button>
        <div class="spacer" />
        <el-button @click="router.push('/')">
          取消
        </el-button>
        <el-button 
          v-if="currentStep < 3" 
          type="primary" 
          @click="nextStep"
          :disabled="currentStep === 0 && !form.name"
        >
          下一步 →
        </el-button>
        <el-button 
          v-if="currentStep === 3" 
          type="success" 
          size="large"
          @click="handleCreate"
        >
          🚀 创建项目
        </el-button>
      </div>
    </div>
  </div>
</template>

<style scoped lang="scss">
.wizard-page {
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 40px 20px;
}

.wizard-container {
  max-width: 800px;
  margin: 0 auto;
  background: #fff;
  border-radius: 16px;
  padding: 40px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  
  h1 {
    text-align: center;
    margin: 0 0 8px 0;
    font-size: 28px;
    color: #303133;
  }
  
  .subtitle {
    text-align: center;
    color: #909399;
    margin: 0 0 30px 0;
  }
}

.steps {
  margin-bottom: 40px;
}

.step-content {
  min-height: 400px;
}

.step-panel {
  h2 {
    margin: 0 0 10px 0;
    color: #303133;
  }
  
  .hint {
    color: #909399;
    margin-bottom: 20px;
  }
}

.character-section {
  margin-bottom: 30px;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 8px;
  
  h3 {
    margin: 0 0 15px 0;
    color: #409eff;
  }
}

.summary {
  background: #f5f7fa;
  padding: 20px;
  border-radius: 8px;
  margin-bottom: 20px;
  
  .summary-item {
    margin-bottom: 12px;
    
    .label {
      color: #909399;
      margin-right: 10px;
    }
    
    .value {
      color: #303133;
      font-weight: 500;
    }
  }
}

.wizard-actions {
  display: flex;
  align-items: center;
  margin-top: 30px;
  padding-top: 20px;
  border-top: 1px solid #ebeef5;
  
  .spacer {
    flex: 1;
  }
}
</style>
