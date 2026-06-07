<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/client'

const route = useRoute()
const router = useRouter()
const projectId = Number(route.params.id)

const project = ref(null)
const loading = ref(false)
const saving = ref(false)

// 加载项目数据
const loadProject = async () => {
  loading.value = true
  try {
    project.value = await api.get(`/projects/${projectId}`)
  } catch (error) {
    ElMessage.error(error?.message || '加载项目失败')
  } finally {
    loading.value = false
  }
}

// 保存设置
const handleSave = async () => {
  saving.value = true
  try {
    await api.put(`/projects/${projectId}`, {
      name: project.value.name,
      description: project.value.description,
      author: project.value.author,
      genre: project.value.genre,
      target_word_count: project.value.target_word_count
    })
    ElMessage.success('保存成功')
  } catch (error) {
    ElMessage.error(error?.message || '保存失败')
  } finally {
    saving.value = false
  }
}

// 删除项目
const handleDelete = async () => {
  try {
    await ElMessageBox.confirm(
      '删除后无法恢复，确定要删除这个项目吗？',
      '危险操作',
      {
        confirmButtonText: '确定删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await api.delete(`/projects/${projectId}`)
    ElMessage.success('项目已删除')
    router.push('/projects')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error(error?.message || '删除失败')
    }
  }
}

onMounted(loadProject)
</script>

<template>
  <div class="settings-page" v-loading="loading">
    <!-- 顶部导航 -->
    <div class="page-nav">
      <el-breadcrumb>
        <el-breadcrumb-item :to="{ path: '/projects' }">项目管理</el-breadcrumb-item>
        <el-breadcrumb-item :to="{ path: `/projects/${projectId}` }">{{ project?.name }}</el-breadcrumb-item>
        <el-breadcrumb-item>项目设置</el-breadcrumb-item>
      </el-breadcrumb>
    </div>
    
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <el-button @click="router.push(`/projects/${projectId}`)">
          <el-icon><ArrowLeft /></el-icon>
          返回项目
        </el-button>
        <h1>⚙️ 项目设置</h1>
      </div>
    </div>
    
    <!-- 设置表单 -->
    <div class="settings-content" v-if="project">
      <el-card class="settings-card">
        <template #header>
          <span>基本信息</span>
        </template>
        
        <el-form :model="project" label-width="120px" label-position="left">
          <el-form-item label="项目名称">
            <el-input v-model="project.name" placeholder="输入项目名称" />
          </el-form-item>
          
          <el-form-item label="项目描述">
            <el-input 
              v-model="project.description" 
              type="textarea" 
              :rows="4"
              placeholder="描述你的故事..."
            />
          </el-form-item>
          
          <el-form-item label="作者">
            <el-input v-model="project.author" placeholder="作者名称" />
          </el-form-item>
          
          <el-form-item label="类型/题材">
            <el-select v-model="project.genre" placeholder="选择题材" style="width: 100%">
              <el-option label="玄幻" value="玄幻" />
              <el-option label="仙侠" value="仙侠" />
              <el-option label="都市" value="都市" />
              <el-option label="历史" value="历史" />
              <el-option label="科幻" value="科幻" />
              <el-option label="悬疑" value="悬疑" />
              <el-option label="言情" value="言情" />
              <el-option label="武侠" value="武侠" />
              <el-option label="奇幻" value="奇幻" />
              <el-option label="其他" value="其他" />
            </el-select>
          </el-form-item>
          
          <el-form-item label="目标字数">
            <el-input-number 
              v-model="project.target_word_count" 
              :min="10000" 
              :step="100000"
              style="width: 200px"
            />
            <span class="form-tip">万字</span>
          </el-form-item>
        </el-form>
        
        <div class="form-actions">
          <el-button type="primary" @click="handleSave" :loading="saving">
            保存设置
          </el-button>
        </div>
      </el-card>
      
      <el-card class="settings-card danger-zone">
        <template #header>
          <span>危险区域</span>
        </template>
        
        <div class="danger-item">
          <div class="danger-info">
            <h4>删除项目</h4>
            <p>删除后所有数据将无法恢复，包括章节、角色、世界观等所有内容。</p>
          </div>
          <el-button type="danger" @click="handleDelete">
            删除项目
          </el-button>
        </div>
      </el-card>
    </div>
  </div>
</template>

<style scoped lang="scss">
.settings-page {
  max-width: 800px;
  margin: 0 auto;
}

.page-nav {
  margin-bottom: 20px;
}

.page-header {
  margin-bottom: 32px;
  
  .header-left {
    display: flex;
    align-items: center;
    gap: 16px;
    
    h1 {
      margin: 0;
      font-size: 28px;
    }
  }
}

.settings-content {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.settings-card {
  :deep(.el-card__header) {
    font-weight: 600;
    font-size: 16px;
  }
}

.form-tip {
  margin-left: 12px;
  color: #909399;
  font-size: 14px;
}

.form-actions {
  margin-top: 24px;
  padding-top: 24px;
  border-top: 1px solid #ebeef5;
  text-align: right;
}

.danger-zone {
  border-color: #f56c6c;
  
  :deep(.el-card__header) {
    color: #f56c6c;
  }
}

.danger-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  
  .danger-info {
    h4 {
      margin: 0 0 8px 0;
      font-size: 16px;
    }
    
    p {
      margin: 0;
      color: #909399;
      font-size: 14px;
    }
  }
}
</style>
