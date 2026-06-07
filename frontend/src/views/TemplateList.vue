<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/client'

interface Template {
  id: number
  name: string
  category: string
  description: string
  content: string
  is_system: boolean
  sort_order: number
}

const templates = ref<Template[]>([])
const loading = ref(false)
const selectedCategory = ref('')
const showEditor = ref(false)
const editingTemplate = ref<Template | null>(null)
const previewTemplate = ref<Template | null>(null)

const categories = [
  { value: '', label: '全部' },
  { value: 'worldbuilding', label: '世界观模板' },
  { value: 'character', label: '角色模板' },
  { value: 'outline', label: '大纲模板' },
  { value: 'style', label: '风格指南' },
  { value: 'workflow', label: '工作流模板' },
  { value: 'prompt', label: 'Prompt模板' }
]

// 表单
const form = ref({
  name: '',
  category: 'worldbuilding',
  description: '',
  content: '',
  sort_order: 0
})

// 过滤后的模板
const filteredTemplates = computed(() => {
  if (!selectedCategory.value) return templates.value
  return templates.value.filter(t => t.category === selectedCategory.value)
})

// 加载模板列表
const loadTemplates = async () => {
  loading.value = true
  try {
    const params = selectedCategory.value ? { category: selectedCategory.value } : {}
    templates.value = await api.get('/templates', { params })
  } catch (error) {
    ElMessage.error(error?.message || '加载模板失败')
  } finally {
    loading.value = false
  }
}

// 打开创建对话框
const openCreate = () => {
  editingTemplate.value = null
  form.value = {
    name: '',
    category: selectedCategory.value || 'worldbuilding',
    description: '',
    content: '',
    sort_order: 0
  }
  showEditor.value = true
}

// 打开编辑对话框（系统模板自动复制为新模板）
const openEdit = (template: Template) => {
  if (template.is_system) {
    editingTemplate.value = null
    form.value = {
      name: `${template.name} (副本)`,
      category: template.category,
      description: template.description || '',
      content: template.content,
      sort_order: template.sort_order
    }
    showEditor.value = true
    return
  }
  editingTemplate.value = template
  form.value = {
    name: template.name,
    category: template.category,
    description: template.description || '',
    content: template.content,
    sort_order: template.sort_order
  }
  showEditor.value = true
}

// 保存模板
const handleSave = async () => {
  if (!form.value.name || !form.value.content) {
    ElMessage.warning('请填写模板名称和内容')
    return
  }
  
  try {
    if (editingTemplate.value) {
      await api.put(`/templates/${editingTemplate.value.id}`, form.value)
      ElMessage.success('模板更新成功')
    } else {
      await api.post('/templates', form.value)
      ElMessage.success('模板创建成功')
    }
    showEditor.value = false
    loadTemplates()
  } catch (error) {
    ElMessage.error(error?.message || '保存失败')
  }
}

// 删除模板
const handleDelete = async (template: Template) => {
  if (template.is_system) {
    ElMessage.warning('系统模板不可删除')
    return
  }
  
  try {
    await ElMessageBox.confirm('确定要删除此模板吗？', '提示', { type: 'warning' })
    await api.delete(`/templates/${template.id}`)
    ElMessage.success('删除成功')
    loadTemplates()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error?.message || '删除失败')
  }
}

// 预览模板
const handlePreview = (template: Template) => {
  previewTemplate.value = template
}

// 复制模板（基于系统模板创建副本）
const handleCopy = async (template: Template) => {
  try {
    await api.post('/templates', {
      name: `${template.name} (副本)`,
      category: template.category,
      description: template.description,
      content: template.content,
      is_system: false,
      sort_order: template.sort_order
    })
    ElMessage.success('模板复制成功')
    loadTemplates()
  } catch (error) {
    ElMessage.error(error?.message || '复制失败')
  }
}

const getCategoryLabel = (value: string) => {
  return categories.find(c => c.value === value)?.label || value
}

onMounted(loadTemplates)
</script>

<template>
  <div class="template-page">
    <div class="page-header">
      <div class="header-left">
        <h2>模板管理</h2>
        <el-tag type="info">{{ filteredTemplates.length }} 个模板</el-tag>
      </div>
      <el-button type="primary" @click="openCreate">
        <el-icon><Plus /></el-icon>
        创建模板
      </el-button>
    </div>
    
    <!-- 分类筛选 -->
    <div class="category-filter">
      <el-radio-group v-model="selectedCategory" @change="loadTemplates">
        <el-radio-button
          v-for="cat in categories"
          :key="cat.value"
          :value="cat.value"
        >
          {{ cat.label }}
        </el-radio-button>
      </el-radio-group>
    </div>
    
    <!-- 模板列表 -->
    <div class="template-grid" v-loading="loading">
      <el-card
        v-for="template in filteredTemplates"
        :key="template.id"
        class="template-card"
        shadow="hover"
      >
        <div class="card-header">
          <el-tag :type="template.is_system ? 'primary' : 'success'" size="small">
            {{ template.is_system ? '系统' : '自定义' }}
          </el-tag>
          <span class="category-tag">{{ getCategoryLabel(template.category) }}</span>
        </div>
        
        <h3>{{ template.name }}</h3>
        <p class="description">{{ template.description || '暂无描述' }}</p>
        <div class="content-preview" v-if="template.content">
          <pre>{{ template.content.slice(0, 150) }}{{ template.content.length > 150 ? '...' : '' }}</pre>
        </div>
        
        <div class="card-actions">
          <el-button size="small" @click="handlePreview(template)">
            <el-icon><View /></el-icon>
            预览
          </el-button>
          <el-button size="small" @click="handleCopy(template)">
            <el-icon><CopyDocument /></el-icon>
            复制
          </el-button>
          <el-button
            size="small"
            type="primary"
            @click="openEdit(template)"
          >
            <el-icon><Edit /></el-icon>
            {{ template.is_system ? '基于此创建' : '编辑' }}
          </el-button>
          <el-button
            v-if="!template.is_system"
            size="small"
            type="danger"
            @click="handleDelete(template)"
          >
            <el-icon><Delete /></el-icon>
          </el-button>
        </div>
      </el-card>
    </div>
    
    <!-- 编辑对话框 -->
    <el-dialog
      v-model="showEditor"
      :title="editingTemplate ? '编辑模板' : '创建模板'"
      width="80%"
      top="5vh"
    >
      <el-form :model="form" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="模板名称" required>
              <el-input v-model="form.name" placeholder="输入模板名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="分类" required>
              <el-select v-model="form.category" style="width: 100%">
                <el-option
                  v-for="cat in categories.slice(1)"
                  :key="cat.value"
                  :label="cat.label"
                  :value="cat.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-form-item label="描述">
          <el-input v-model="form.description" placeholder="简要描述模板用途" />
        </el-form-item>
        
        <el-form-item label="排序">
          <el-input-number v-model="form.sort_order" :min="0" />
        </el-form-item>
        
        <el-form-item label="模板内容" required>
          <el-input
            v-model="form.content"
            type="textarea"
            :rows="20"
            placeholder="输入Markdown格式的模板内容"
          />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showEditor = false">取消</el-button>
        <el-button type="primary" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
    
    <!-- 预览对话框 -->
    <el-dialog
      v-model="previewTemplate"
      :title="previewTemplate?.name"
      width="70%"
      @close="previewTemplate = null"
    >
      <div class="preview-content">
        <pre>{{ previewTemplate?.content }}</pre>
      </div>
    </el-dialog>
  </div>
</template>

<style scoped lang="scss">
.template-page {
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
    }
  }
}

.category-filter {
  margin-bottom: 20px;
}

.template-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 20px;
}

.template-card {
  .card-header {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 10px;
    
    .category-tag {
      color: #909399;
      font-size: 12px;
    }
  }
  
  h3 {
    margin: 0 0 10px 0;
    font-size: 16px;
  }
  
  .description {
    color: #606266;
    font-size: 14px;
    margin-bottom: 10px;
    min-height: 20px;
  }
  
  .content-preview {
    background: #f5f7fa;
    border-radius: 4px;
    padding: 10px;
    margin-bottom: 15px;
    
    pre {
      margin: 0;
      font-size: 12px;
      color: #909399;
      white-space: pre-wrap;
      word-wrap: break-word;
      line-height: 1.6;
      max-height: 80px;
      overflow: hidden;
    }
  }
  
  .card-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }
}

.preview-content {
  pre {
    white-space: pre-wrap;
    word-wrap: break-word;
    font-family: 'PingFang SC', 'Microsoft YaHei', sans-serif;
    font-size: 14px;
    line-height: 1.8;
    background: #f5f7fa;
    padding: 20px;
    border-radius: 4px;
    max-height: 500px;
    overflow-y: auto;
  }
}
</style>
