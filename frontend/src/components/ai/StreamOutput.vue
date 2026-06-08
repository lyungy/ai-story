<script setup lang="ts">
import { ref, watch, nextTick, computed } from 'vue'

const props = defineProps<{
  visible: boolean
  title?: string
}>()

const emit = defineEmits<{
  (e: 'update:visible', val: boolean): void
  (e: 'complete', content: string): void
  (e: 'stop'): void
}>()

// 状态
const streaming = ref(false)
const thinkingContent = ref('')
const mainContent = ref('')
const showThinking = ref(true)
const error = ref('')
const startTime = ref(0)
const charCount = ref(0)
const tokensPerSec = ref(0)

// 滚动容器引用
const thinkingRef = ref<HTMLElement | null>(null)
const contentRef = ref<HTMLElement | null>(null)

// 计算属性
const elapsed = computed(() => {
  if (!startTime.value) return '0.0'
  return ((Date.now() - startTime.value) / 1000).toFixed(1)
})

const wordCount = computed(() => mainContent.value.length)

// 自动滚动
const scrollToBottom = async (el: HTMLElement | null) => {
  if (el) {
    await nextTick()
    el.scrollTop = el.scrollHeight
  }
}

// 重置状态
const reset = () => {
  thinkingContent.value = ''
  mainContent.value = ''
  error.value = ''
  startTime.value = 0
  charCount.value = 0
  tokensPerSec.value = 0
  streaming.value = false
}

// 暴露给父组件的方法
const appendThinking = (text: string) => {
  thinkingContent.value += text
  scrollToBottom(thinkingRef.value)
}

const appendContent = (text: string) => {
  if (!startTime.value) startTime.value = Date.now()
  mainContent.value += text
  charCount.value++
  // 粗略计算 tokens/s（中文约 1.5 token/字）
  const elapsedSec = (Date.now() - startTime.value) / 1000
  if (elapsedSec > 1) {
    tokensPerSec.value = Math.round((mainContent.value.length * 1.5) / elapsedSec * 10) / 10
  }
  scrollToBottom(contentRef.value)
}

const setError = (msg: string) => {
  error.value = msg
  streaming.value = false
}

const setDone = () => {
  streaming.value = false
}

const startStreaming = () => {
  reset()
  streaming.value = true
  startTime.value = Date.now()
}

const handleStop = () => {
  emit('stop')
  streaming.value = false
}

const handleConfirm = () => {
  emit('complete', mainContent.value)
  emit('update:visible', false)
  reset()
}

const handleClose = () => {
  if (streaming.value) {
    handleStop()
  }
  emit('update:visible', false)
  reset()
}

// 暴露方法给父组件
defineExpose({
  appendThinking,
  appendContent,
  setError,
  setDone,
  startStreaming,
  reset,
})

watch(() => props.visible, (val) => {
  if (!val) reset()
})
</script>

<template>
  <el-dialog
    :model-value="visible"
    @update:model-value="emit('update:visible', $event)"
    :title="title || '🤖 AI 生成中'"
    width="85%"
    top="2vh"
    :close-on-click-modal="false"
    :close-on-press-escape="!streaming"
    @close="handleClose"
  >
    <div class="stream-output">
      <!-- 状态栏 -->
      <div class="status-bar">
        <div class="status-left">
          <span v-if="streaming" class="status-dot streaming">●</span>
          <span v-else-if="error" class="status-dot error">●</span>
          <span v-else-if="mainContent" class="status-dot done">●</span>
          <span v-else class="status-dot idle">●</span>
          <span class="status-text">
            {{ streaming ? '生成中...' : error ? '出错' : mainContent ? '已完成' : '就绪' }}
          </span>
        </div>
        <div class="status-right">
          <span class="stat">⏱ {{ elapsed }}s</span>
          <span class="stat">📝 {{ wordCount }} 字</span>
          <span v-if="streaming && tokensPerSec > 0" class="stat">⚡ {{ tokensPerSec }} tok/s</span>
        </div>
      </div>

      <!-- 思考过程 -->
      <div v-if="thinkingContent" class="section thinking-section">
        <div class="section-header" @click="showThinking = !showThinking">
          <span>🧠 思考过程</span>
          <span class="toggle">{{ showThinking ? '▼' : '▶' }}</span>
        </div>
        <div v-show="showThinking" ref="thinkingRef" class="section-body thinking-body">
          {{ thinkingContent }}
        </div>
      </div>

      <!-- 正文内容 -->
      <div class="section content-section">
        <div class="section-header">
          <span>✍️ 正文内容</span>
        </div>
        <div ref="contentRef" class="section-body content-body">
          <span v-if="!mainContent && !streaming && !error" class="placeholder">等待生成...</span>
          <pre v-else class="content-text">{{ mainContent }}<span v-if="streaming" class="cursor">▌</span></pre>
        </div>
      </div>

      <!-- 错误信息 -->
      <div v-if="error" class="error-bar">
        ❌ {{ error }}
      </div>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button v-if="streaming" type="danger" @click="handleStop">
          ⏹ 停止生成
        </el-button>
        <el-button v-else @click="handleClose">
          {{ mainContent ? '取消' : '关闭' }}
        </el-button>
        <el-button
          v-if="mainContent && !streaming"
          type="primary"
          @click="handleConfirm"
        >
          ✅ 插入内容
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<style scoped lang="scss">
.stream-output {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 70vh;
}

.status-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 16px;
  background: #f5f7fa;
  border-radius: 8px;
  font-size: 13px;

  .status-left {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .status-dot {
    font-size: 10px;
    &.streaming { color: #409eff; animation: blink 1s infinite; }
    &.done { color: #67c23a; }
    &.error { color: #f56c6c; }
    &.idle { color: #909399; }
  }

  .status-right {
    display: flex;
    gap: 16px;
    .stat { color: #606266; }
  }
}

@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.3; }
}

.section {
  border: 1px solid #ebeef5;
  border-radius: 8px;
  overflow: hidden;

  .section-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 16px;
    background: #fafafa;
    font-size: 14px;
    font-weight: 600;
    color: #303133;
    cursor: pointer;
    user-select: none;

    .toggle {
      font-size: 12px;
      color: #909399;
    }
  }

  .section-body {
    padding: 16px;
    max-height: 250px;
    overflow-y: auto;
    font-size: 14px;
    line-height: 1.8;
  }
}

.thinking-section {
  border-color: #e4e7ed;
  .thinking-body {
    color: #909399;
    font-style: italic;
    background: #fafbfc;
    white-space: pre-wrap;
    word-break: break-all;
  }
}

.content-section {
  border-color: #d4edff;
  .content-body {
    min-height: 120px;
    background: #fff;
    .placeholder { color: #c0c4cc; }
    .content-text {
      margin: 0;
      white-space: pre-wrap;
      word-break: break-all;
      font-family: inherit;
    }
    .cursor {
      color: #409eff;
      animation: blink 0.8s infinite;
    }
  }
}

.error-bar {
  padding: 12px 16px;
  background: #fef0f0;
  border: 1px solid #fde2e2;
  border-radius: 8px;
  color: #f56c6c;
  font-size: 14px;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
</style>
