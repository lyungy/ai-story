<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { consistencyApi, aiApi } from '@/api'
import api from '@/api/client'
import { marked } from 'marked'
import type { AIProvider } from '@/api'

const route = useRoute()
const router = useRouter()
const projectId = Number(route.params.id)

const aiProviders = ref<AIProvider[]>([])
const selectedProvider = ref('')
const selectedModel = ref('')
const checkTypes = ref(['character', 'plot', 'world', 'foreshadowing'])
const checking = ref(false)
const reportContent = ref('')
const thinkingContent = ref('')
const showThinking = ref(true)
const progressMsg = ref('')

// 章节范围
const chapters = ref<any[]>([])
const chapterRange = ref<'all' | 'recent' | 'custom'>('all')
const recentN = ref(10)
const selectedChapterIds = ref<number[]>([])

let streamController: AbortController | null = null

const checkTypeOptions = [
  { value: 'character', label: '角色一致性' },
  { value: 'plot', label: '情节逻辑' },
  { value: 'world', label: '世界观遵守' },
  { value: 'foreshadowing', label: '伏笔管理' },
]

// 计算实际要检查的章节 ID
const effectiveChapterIds = computed(() => {
  if (chapterRange.value === 'all') return undefined // undefined = 全部
  if (chapterRange.value === 'recent') {
    const sorted = [...chapters.value].sort((a, b) => b.chapter_number - a.chapter_number)
    return sorted.slice(0, recentN.value).map(c => c.id)
  }
  return selectedChapterIds.value.length > 0 ? selectedChapterIds.value : undefined
})

const chapterRangeLabel = computed(() => {
  if (chapterRange.value === 'all') return `全部 ${chapters.value.length} 章`
  if (chapterRange.value === 'recent') return `最近 ${Math.min(recentN.value, chapters.value.length)} 章`
  return `已选 ${selectedChapterIds.value.length} 章`
})

// 渲染 Markdown 报告
const renderedReport = computed(() => {
  if (!reportContent.value) return ''
  try {
    return marked.parse(reportContent.value, { breaks: true })
  } catch {
    return reportContent.value.replace(/\n/g, '<br>')
  }
})

// 加载 Provider 列表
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

// 加载章节列表
const loadChapters = async () => {
  try {
    chapters.value = await api.get(`/projects/${projectId}/chapters`)
  } catch { /* */ }
}

// 执行检查
const handleCheck = async () => {
  checking.value = true
  reportContent.value = ''
  thinkingContent.value = ''
  progressMsg.value = '正在准备...'

  streamController = consistencyApi.checkStream(
    projectId,
    {
      provider: selectedProvider.value || undefined,
      model: selectedModel.value || undefined,
      check_types: checkTypes.value,
      chapter_ids: effectiveChapterIds.value,
    },
    {
      onProgress: (msg) => { progressMsg.value = msg },
      onThinking: (text) => { thinkingContent.value += text },
      onContent: (text) => { reportContent.value += text },
      onDone: () => {
        checking.value = false
        ElMessage.success('检查完成')
      },
      onError: (msg) => {
        checking.value = false
        ElMessage.error(msg || '检查失败')
      },
    }
  )
}

// 停止检查
const handleStop = () => {
  streamController?.abort()
  checking.value = false
  ElMessage.info('已停止检查')
}

// 返回小说
const goBack = () => {
  router.push(`/projects/${projectId}`)
}

onMounted(() => {
  loadProviders()
  loadChapters()
})
</script>

<template>
  <div class="consistency-page">
    <div class="page-header">
      <div class="header-left">
        <el-button @click="goBack">
          <el-icon><ArrowLeft /></el-icon>
          返回小说
        </el-button>
        <h2>🔍 一致性检查</h2>
      </div>
    </div>

    <div class="check-container">
      <!-- 检查配置 -->
      <el-card class="config-card">
        <template #header>
          <span>⚙️ 检查配置</span>
        </template>

        <el-form label-width="100px">
          <!-- 章节范围 -->
          <el-form-item label="检查范围">
            <el-radio-group v-model="chapterRange" style="margin-bottom: 8px">
              <el-radio value="all">全部章节</el-radio>
              <el-radio value="recent">最近 N 章</el-radio>
              <el-radio value="custom">自定义选择</el-radio>
            </el-radio-group>

            <el-input-number
              v-if="chapterRange === 'recent'"
              v-model="recentN"
              :min="1"
              :max="chapters.length"
              size="small"
              style="width: 140px"
            />

            <el-select
              v-if="chapterRange === 'custom'"
              v-model="selectedChapterIds"
              multiple
              collapse-tags
              collapse-tags-tooltip
              placeholder="选择要检查的章节"
              style="width: 100%"
            >
              <el-option
                v-for="ch in chapters"
                :key="ch.id"
                :label="`第${ch.chapter_number}章 ${ch.title || '未命名'}`"
                :value="ch.id"
              />
            </el-select>

            <div class="range-hint">{{ chapterRangeLabel }}</div>
          </el-form-item>

          <!-- 检查类型 -->
          <el-form-item label="检查维度">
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

          <!-- AI 模型 -->
          <el-form-item label="AI 模型">
            <el-select v-model="selectedProvider" style="width: 48%; margin-right: 4%">
              <el-option
                v-for="p in aiProviders"
                :key="p.name"
                :label="p.name"
                :value="p.name"
              />
            </el-select>
            <el-select v-model="selectedModel" style="width: 48%">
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

          <!-- 操作按钮 -->
          <el-form-item>
            <el-button
              v-if="!checking"
              type="primary"
              @click="handleCheck"
              style="width: 100%"
            >
              🔍 开始检查
            </el-button>
            <el-button
              v-else
              type="danger"
              @click="handleStop"
              style="width: 100%"
            >
              ⏹ 停止检查
            </el-button>
          </el-form-item>
        </el-form>
      </el-card>

      <!-- 检查结果 -->
      <el-card class="report-card">
        <template #header>
          <div class="report-header">
            <span>📋 检查报告</span>
            <el-tag v-if="reportContent && !checking" type="success" size="small">已完成</el-tag>
          </div>
        </template>

        <!-- 进度提示 -->
        <div v-if="checking && !reportContent" class="progress-state">
          <el-icon class="is-loading" :size="28"><Loading /></el-icon>
          <p>{{ progressMsg }}</p>
        </div>

        <!-- 思考过程 -->
        <div v-if="thinkingContent" class="thinking-section">
          <div class="thinking-header" @click="showThinking = !showThinking">
            <span>💭 AI 思考过程</span>
            <el-icon><component :is="showThinking ? 'ArrowUp' : 'ArrowDown'" /></el-icon>
          </div>
          <div v-show="showThinking" class="thinking-content">
            {{ thinkingContent }}
          </div>
        </div>

        <!-- 流式报告 -->
        <div v-if="reportContent" class="report-content">
          <div class="report-markdown" v-html="renderedReport"></div>
          <div v-if="checking" class="streaming-indicator">
            <span class="dot"></span> {{ progressMsg || 'AI 生成中...' }}
          </div>
        </div>

        <!-- 空状态 -->
        <el-empty v-if="!checking && !reportContent" description="配置检查参数后点击「开始检查」" />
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
  width: 420px;
  flex-shrink: 0;
}

.range-hint {
  margin-top: 6px;
  font-size: 12px;
  color: #909399;
}

.report-card {
  flex: 1;
  min-height: 500px;

  .report-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
}

.progress-state {
  text-align: center;
  padding: 60px 0;
  color: #909399;

  p {
    margin-top: 12px;
    font-size: 14px;
  }
}

.thinking-section {
  margin-bottom: 16px;
  border: 1px solid #e8e8e8;
  border-radius: 8px;
  overflow: hidden;

  .thinking-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 14px;
    background: #fafafa;
    cursor: pointer;
    font-size: 13px;
    font-weight: 600;
    color: #666;
    user-select: none;

    &:hover { background: #f0f0f0; }
  }

  .thinking-content {
    padding: 12px 14px;
    font-size: 13px;
    line-height: 1.7;
    color: #888;
    white-space: pre-wrap;
    word-break: break-word;
    max-height: 300px;
    overflow-y: auto;
    background: #fcfcfc;
  }
}

.report-content {
  .report-markdown {
    font-size: 14px;
    line-height: 1.8;
    color: #303133;

    :deep(h1) {
      font-size: 20px;
      font-weight: 700;
      margin: 24px 0 12px;
      padding-bottom: 8px;
      border-bottom: 2px solid #eee;
    }

    :deep(h2) {
      font-size: 17px;
      font-weight: 600;
      margin: 20px 0 8px;
      color: #1a1a2e;
    }

    :deep(h3) {
      font-size: 15px;
      font-weight: 600;
      margin: 16px 0 6px;
    }

    :deep(p) {
      margin: 8px 0;
    }

    :deep(ul), :deep(ol) {
      padding-left: 1.5em;
      margin: 6px 0;
    }

    :deep(li) {
      margin: 4px 0;
    }

    :deep(strong) {
      font-weight: 600;
      color: #1a1a2e;
    }

    :deep(blockquote) {
      border-left: 3px solid #667eea;
      padding: 6px 12px;
      margin: 8px 0;
      background: #f8f9ff;
      color: #555;
    }

    :deep(code) {
      background: #f5f5f5;
      padding: 1px 4px;
      border-radius: 3px;
      font-size: 13px;
    }

    :deep(hr) {
      border: none;
      border-top: 1px solid #eee;
      margin: 16px 0;
    }
  }

  .streaming-indicator {
    margin-top: 16px;
    padding: 8px 12px;
    background: #f0f5ff;
    border-radius: 6px;
    font-size: 13px;
    color: #667eea;
    display: flex;
    align-items: center;
    gap: 8px;

    .dot {
      width: 8px;
      height: 8px;
      background: #667eea;
      border-radius: 50%;
      animation: pulse 1.2s infinite;
    }
  }
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.3; }
}
</style>
