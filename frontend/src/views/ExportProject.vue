<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { exportApi, chapterApi } from '@/api'
import type { Chapter } from '@/api'

const route = useRoute()
const router = useRouter()
const projectId = Number(route.params.id)

const chapters = ref<Chapter[]>([])
const exporting = ref(false)

const exportForm = ref({
  format: 'markdown' as 'markdown' | 'json' | 'txt',
  include_chapters: true,
  include_characters: true,
  include_worldbuilding: true,
  include_foreshadowing: true,
  chapter_ids: [] as number[]
})

// 格式选项
const formatOptions = [
  { value: 'markdown', label: '📝 Markdown', desc: '适合阅读和编辑，保留格式标记' },
  { value: 'txt', label: '📄 纯文本', desc: '仅章节标题和正文，无格式' },
  { value: 'txt_platform', label: '📕 起点/番茄格式', desc: '章节标题+空行分隔，适合网文平台发布' },
  { value: 'json', label: '💾 JSON 备份', desc: '完整数据备份，可重新导入' },
]

// 加载章节列表
const loadChapters = async () => {
  try {
    chapters.value = await chapterApi.list(projectId)
  } catch (error) {
    console.error('加载章节失败:', error)
  }
}

// 执行导出
const handleExport = async () => {
  exporting.value = true
  
  try {
    // blob 响应，拦截器返回完整 axios response（含 headers）
    const response = await exportApi.export(projectId, exportForm.value)
    const blob = new Blob([response.data])
    
    // 从 Content-Disposition 提取服务端返回的文件名
    const contentDisposition = response.headers?.['content-disposition']
    let filename = 'export'
    if (contentDisposition) {
      // 支持 filename*=UTF-8''xxx 和 filename=xxx 两种格式
      const utf8Match = contentDisposition.match(/filename\*=UTF-8''(.+?)(?:;|$)/i)
      if (utf8Match) {
        filename = decodeURIComponent(utf8Match[1])
      } else {
        const plainMatch = contentDisposition.match(/filename=['"]?([^;'"]+)/i)
        if (plainMatch) filename = plainMatch[1]
      }
    }
    
    // 创建下载链接
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
    
    ElMessage.success(`导出成功：${filename}`)
  } catch (error) {
    ElMessage.error(error?.message || '导出失败')
  } finally {
    exporting.value = false
  }
}

// 全选/取消全选章节
const toggleAllChapters = () => {
  if (exportForm.value.chapter_ids.length === chapters.value.length) {
    exportForm.value.chapter_ids = []
  } else {
    exportForm.value.chapter_ids = chapters.value.map(ch => ch.id)
  }
}

// 返回项目
const goBack = () => {
  router.push(`/projects/${projectId}`)
}

onMounted(loadChapters)
</script>

<template>
  <div class="export-page">
    <div class="page-header">
      <div class="header-left">
        <el-button @click="goBack">
          <el-icon><ArrowLeft /></el-icon>
          返回项目
        </el-button>
        <h2>导出项目</h2>
      </div>
    </div>
    
    <div class="export-container">
      <el-card class="export-card">
        <template #header>
          <span>导出配置</span>
        </template>
        
        <el-form label-width="120px">
          <!-- 导出格式 -->
          <el-form-item label="导出格式">
            <el-radio-group v-model="exportForm.format">
              <el-radio-button
                v-for="option in formatOptions"
                :key="option.value"
                :value="option.value"
              >
                {{ option.label }}
              </el-radio-button>
            </el-radio-group>
            <div class="format-desc">
              {{ formatOptions.find(o => o.value === exportForm.format)?.desc }}
            </div>
          </el-form-item>
          
          <!-- 导出内容 -->
          <el-form-item label="导出内容">
            <el-checkbox v-model="exportForm.include_chapters">章节内容</el-checkbox>
            <el-checkbox v-model="exportForm.include_characters">角色设定</el-checkbox>
            <el-checkbox v-model="exportForm.include_worldbuilding">世界观设定</el-checkbox>
            <el-checkbox v-model="exportForm.include_foreshadowing">伏笔追踪</el-checkbox>
          </el-form-item>
          
          <!-- 章节选择 -->
          <el-form-item label="选择章节" v-if="exportForm.include_chapters">
            <div class="chapter-select">
              <el-button size="small" @click="toggleAllChapters">
                {{ exportForm.chapter_ids.length === chapters.length ? '取消全选' : '全选' }}
              </el-button>
              <el-checkbox-group v-model="exportForm.chapter_ids" class="chapter-list">
                <el-checkbox
                  v-for="ch in chapters"
                  :key="ch.id"
                  :value="ch.id"
                >
                  第{{ ch.chapter_number }}章 {{ ch.title || '未命名' }}
                </el-checkbox>
              </el-checkbox-group>
            </div>
          </el-form-item>
          
          <!-- 导出按钮 -->
          <el-form-item>
            <el-button
              type="primary"
              :loading="exporting"
              @click="handleExport"
              style="width: 100%"
            >
              <el-icon><Download /></el-icon>
              导出
            </el-button>
          </el-form-item>
        </el-form>
      </el-card>
    </div>
  </div>
</template>

<style scoped lang="scss">
.export-page {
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

.export-container {
  max-width: 600px;
}

.export-card {
  .format-desc {
    margin-top: 8px;
    color: #909399;
    font-size: 13px;
  }
  
  .chapter-select {
    width: 100%;
    
    .chapter-list {
      margin-top: 10px;
      max-height: 300px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
  }
}
</style>
