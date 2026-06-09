<script setup lang="ts">
defineProps<{
  error?: Error | null
  title?: string
}>()

const emit = defineEmits<{
  retry: []
}>()
</script>

<template>
  <div class="error-fallback">
    <el-result
      icon="error"
      :title="title || '页面出错了'"
      :sub-title="error?.message || '渲染过程中发生异常，请尝试刷新或重试'"
    >
      <template #extra>
        <el-button type="primary" @click="emit('retry')">🔄 重试</el-button>
        <el-button @click="$router.push('/')">🏠 返回首页</el-button>
      </template>
    </el-result>
  </div>
</template>

<style scoped>
.error-fallback {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 400px;
  padding: 40px;
}
</style>
