<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api/client'

const route = useRoute()
const router = useRouter()
const projectId = Number(route.params.id)

const project = ref<any>(null)
const characters = ref<any[]>([])
const loading = ref(false)
const showEditor = ref(false)
const editingCharacter = ref<any>(null)

// 表单
const form = ref({
  name: '',
  role_type: 'main',
  age: '',
  identity: '',
  profile: ''
})

const roleTypes = [
  { value: 'main', label: '主角', color: '#409eff' },
  { value: 'supporting', label: '配角', color: '#67c23a' },
  { value: 'minor', label: '龙套', color: '#909399' }
]

// 加载数据
const loadData = async () => {
  loading.value = true
  try {
    const [projectRes, charsRes] = await Promise.all([
      api.get(`/projects/${projectId}`),
      api.get(`/projects/${projectId}/characters`)
    ])
    project.value = projectRes
    characters.value = charsRes
  } catch (error) {
    ElMessage.error(error?.message || '加载数据失败')
  } finally {
    loading.value = false
  }
}

// 打开创建对话框
const openCreate = () => {
  editingCharacter.value = null
  form.value = { name: '', role_type: 'main', age: '', identity: '', profile: '' }
  showEditor.value = true
}

// 打开编辑对话框
const openEdit = (char: any) => {
  editingCharacter.value = char
  form.value = {
    name: char.name,
    role_type: char.role_type,
    age: char.age || '',
    identity: char.identity || '',
    profile: char.profile || ''
  }
  showEditor.value = true
}

// 保存
const handleSave = async () => {
  if (!form.value.name) {
    ElMessage.warning('请输入角色名称')
    return
  }
  
  try {
    if (editingCharacter.value) {
      await api.put(`/characters/${editingCharacter.value.id}`, form.value)
      ElMessage.success('更新成功')
    } else {
      await api.post(`/projects/${projectId}/characters`, form.value)
      ElMessage.success('创建成功')
    }
    showEditor.value = false
    loadData()
  } catch (error) {
    ElMessage.error(error?.message || '保存失败')
  }
}

// 删除
const handleDelete = async (char: any) => {
  try {
    await ElMessageBox.confirm(`确定要删除角色「${char.name}」吗？`, '提示', { type: 'warning' })
    await api.delete(`/characters/${char.id}`)
    ElMessage.success('删除成功')
    loadData()
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error?.message || '删除失败')
  }
}

// 获取角色类型标签
const getRoleTypeLabel = (type: string) => {
  return roleTypes.find(r => r.value === type)?.label || type
}

// 获取角色类型颜色
const getRoleTypeColor = (type: string) => {
  return roleTypes.find(r => r.value === type)?.color || '#909399'
}

// 按类型分组
const groupedCharacters = computed(() => {
  const groups: Record<string, any[]> = {
    main: [],
    supporting: [],
    minor: []
  }
  for (const char of characters.value) {
    if (groups[char.role_type]) {
      groups[char.role_type].push(char)
    }
  }
  return groups
})

onMounted(loadData)
</script>

<template>
  <div class="characters-page" v-loading="loading">
    <!-- 顶部导航 -->
    <div class="page-nav">
      <el-breadcrumb>
        <el-breadcrumb-item :to="{ path: '/projects' }">项目管理</el-breadcrumb-item>
        <el-breadcrumb-item :to="{ path: `/projects/${projectId}` }">{{ project?.name }}</el-breadcrumb-item>
        <el-breadcrumb-item>角色管理</el-breadcrumb-item>
      </el-breadcrumb>
    </div>
    
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <h1>👤 角色管理</h1>
        <el-tag>{{ characters.length }} 个角色</el-tag>
      </div>
      
      <div class="header-right">
        <el-button @click="router.push(`/projects/${projectId}`)">
          <el-icon><Back /></el-icon>
          返回项目
        </el-button>
        <el-button type="primary" @click="openCreate">
          <el-icon><Plus /></el-icon>
          添加角色
        </el-button>
      </div>
    </div>
    
    <!-- 空状态 -->
    <div v-if="characters.length === 0" class="empty-state">
      <div class="empty-icon">👥</div>
      <h2>开始创建你的角色</h2>
      <p>添加主角、配角，让你的故事人物鲜活起来</p>
      <el-button type="primary" size="large" @click="openCreate">
        创建第一个角色
      </el-button>
    </div>
    
    <!-- 角色列表（按类型） -->
    <div v-else class="characters-content">
      <!-- 主角 -->
      <div v-if="groupedCharacters.main.length > 0" class="role-section">
        <div class="section-header">
          <span class="section-icon">⭐</span>
          <h2>主角</h2>
          <el-tag type="primary">{{ groupedCharacters.main.length }}</el-tag>
        </div>
        
        <div class="characters-grid">
          <div
            v-for="char in groupedCharacters.main"
            :key="char.id"
            class="character-card main"
            @click="openEdit(char)"
          >
            <div class="char-avatar">👤</div>
            <div class="char-info">
              <h3>{{ char.name }}</h3>
              <p v-if="char.identity" class="char-identity">{{ char.identity }}</p>
              <p v-if="char.age" class="char-age">{{ char.age }}</p>
            </div>
            <div class="char-actions">
              <el-button link @click.stop="openEdit(char)">
                <el-icon><Edit /></el-icon>
              </el-button>
              <el-button link type="danger" @click.stop="handleDelete(char)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
        </div>
      </div>
      
      <!-- 配角 -->
      <div v-if="groupedCharacters.supporting.length > 0" class="role-section">
        <div class="section-header">
          <span class="section-icon">👥</span>
          <h2>配角</h2>
          <el-tag type="success">{{ groupedCharacters.supporting.length }}</el-tag>
        </div>
        
        <div class="characters-grid">
          <div
            v-for="char in groupedCharacters.supporting"
            :key="char.id"
            class="character-card"
            @click="openEdit(char)"
          >
            <div class="char-avatar">👤</div>
            <div class="char-info">
              <h3>{{ char.name }}</h3>
              <p v-if="char.identity" class="char-identity">{{ char.identity }}</p>
            </div>
            <div class="char-actions">
              <el-button link @click.stop="openEdit(char)">
                <el-icon><Edit /></el-icon>
              </el-button>
              <el-button link type="danger" @click.stop="handleDelete(char)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
        </div>
      </div>
      
      <!-- 龙套 -->
      <div v-if="groupedCharacters.minor.length > 0" class="role-section">
        <div class="section-header">
          <span class="section-icon">👤</span>
          <h2>龙套</h2>
          <el-tag>{{ groupedCharacters.minor.length }}</el-tag>
        </div>
        
        <div class="characters-grid">
          <div
            v-for="char in groupedCharacters.minor"
            :key="char.id"
            class="character-card minor"
            @click="openEdit(char)"
          >
            <div class="char-info">
              <h3>{{ char.name }}</h3>
              <p v-if="char.identity" class="char-identity">{{ char.identity }}</p>
            </div>
            <div class="char-actions">
              <el-button link @click.stop="openEdit(char)">
                <el-icon><Edit /></el-icon>
              </el-button>
              <el-button link type="danger" @click.stop="handleDelete(char)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
        </div>
      </div>
    </div>
    
    <!-- 编辑对话框 -->
    <el-dialog
      v-model="showEditor"
      :title="editingCharacter ? '编辑角色' : '创建角色'"
      width="70%"
      top="5vh"
    >
      <el-form :model="form" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="角色名称" required>
              <el-input v-model="form.name" placeholder="输入角色名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="角色类型" required>
              <el-select v-model="form.role_type" style="width: 100%">
                <el-option
                  v-for="type in roleTypes"
                  :key="type.value"
                  :label="type.label"
                  :value="type.value"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="年龄">
              <el-input v-model="form.age" placeholder="如：25岁" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="身份">
              <el-input v-model="form.identity" placeholder="如：天才程序员" />
            </el-form-item>
          </el-col>
        </el-row>
        
        <el-form-item label="角色简介">
          <el-input
            v-model="form.profile"
            type="textarea"
            :rows="8"
            placeholder="描述角色的外貌、性格、背景故事..."
          />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showEditor = false">取消</el-button>
        <el-button type="primary" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped lang="scss">
.characters-page {
  max-width: 1200px;
  margin: 0 auto;
}

.page-nav {
  margin-bottom: 20px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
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
  
  .header-right {
    display: flex;
    gap: 12px;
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

.characters-content {
  display: flex;
  flex-direction: column;
  gap: 32px;
}

.role-section {
  background: #fff;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
}

.section-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 1px solid #f0f0f0;
  
  .section-icon {
    font-size: 28px;
  }
  
  h2 {
    margin: 0;
    font-size: 20px;
  }
}

.characters-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
}

.character-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  background: #f8f9fa;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  
  &:hover {
    background: #ecf5ff;
    transform: translateY(-2px);
  }
  
  &.main {
    border-left: 4px solid #409eff;
  }
  
  &.minor {
    .char-avatar {
      font-size: 24px;
    }
  }
}

.char-avatar {
  font-size: 36px;
}

.char-info {
  flex: 1;
  
  h3 {
    margin: 0 0 4px 0;
    font-size: 16px;
  }
  
  .char-identity {
    margin: 0;
    color: #606266;
    font-size: 14px;
  }
  
  .char-age {
    margin: 4px 0 0 0;
    color: #909399;
    font-size: 12px;
  }
}

.char-actions {
  display: flex;
  gap: 4px;
}
</style>
