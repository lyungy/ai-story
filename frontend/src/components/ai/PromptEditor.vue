<script setup lang="ts">
import { ref, watch } from 'vue'

const props = defineProps<{
  visible: boolean
  systemPrompt: string
  userPrompt: string
  loading?: boolean
  title?: string
}>()

const emit = defineEmits<{
  (e: 'update:visible', val: boolean): void
  (e: 'confirm', data: { system: string; user: string }): void
  (e: 'cancel'): void
}>()

const editingSystem = ref('')
const editingUser = ref('')

// 弹窗打开时同步 prompt
watch(() => props.visible, (val) => {
  if (val) {
    editingSystem.value = props.systemPrompt
    editingUser.value = props.userPrompt
  }
})

const handleConfirm = () => {
  emit('confirm', { system: editingSystem.value, user: editingUser.value })
}

const handleReset = () => {
  editingSystem.value = props.systemPrompt
  editingUser.value = props.userPrompt
}

const handleClose = () => {
  emit('update:visible', false)
  emit('cancel')
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    @update:model-value="emit('update:visible', $event)"
    :title="title || '📝 Prompt 编辑'"
    width="80%"
    top="3vh"
    :close-on-click-modal="false"
    @close="handleClose"
  >
    <div class="prompt-editor">
      <div class="prompt-section">
        <div class="section-header">
          <span class="section-label">🔧 System Prompt</span>
          <el-tag size="small" type="info">{{ editingSystem.length }} 字符</el-tag>
        </div>
        <el-input
          v-model="editingSystem"
          type="textarea"
          :rows="8"
          placeholder="系统提示词..."
          class="prompt-textarea"
        />
      </div>

      <div class="prompt-section">
        <div class="section-header">
          <span class="section-label">💬 User Prompt</span>
          <el-tag size="small" type="info">{{ editingUser.length }} 字符</el-tag>
        </div>
        <el-input
          v-model="editingUser"
          type="textarea"
          :rows="12"
          placeholder="用户提示词..."
          class="prompt-textarea"
        />
      </div>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleReset" :disabled="loading">
          🔄 还原
        </el-button>
        <el-button @click="handleClose" :disabled="loading">
          取消
        </el-button>
        <el-button type="primary" @click="handleConfirm" :loading="loading">
          🚀 发送生成
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<style scoped lang="scss">
.prompt-editor {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.prompt-section {
  .section-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 8px;

    .section-label {
      font-weight: 600;
      font-size: 14px;
      color: #303133;
    }
  }
}

.prompt-textarea {
  :deep(textarea) {
    font-family: 'SF Mono', 'Fira Code', 'Consolas', monospace;
    font-size: 13px;
    line-height: 1.6;
    background: #fafafa;
  }
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
</style>
