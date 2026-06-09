import { ref, onErrorCaptured } from 'vue'
import { ElMessage } from 'element-plus'

/**
 * 组件级错误边界
 *
 * 用法：
 * ```vue
 * <script setup>
 * const { error, reset } = useErrorBoundary()
 * </script>
 * <template>
 *   <ErrorFallback v-if="error" :error="error" @retry="reset" />
 *   <template v-else><!-- 正常内容 --></template>
 * </template>
 * ```
 */
export function useErrorBoundary() {
  const error = ref<Error | null>(null)

  onErrorCaptured((err: Error, instance, info: string) => {
    error.value = err
    console.error('[ErrorBoundary]', err, info)
    ElMessage.error(`组件渲染异常: ${err.message || '未知错误'}`)
    return false // 阻止向上传播
  })

  const reset = () => {
    error.value = null
  }

  return { error, reset }
}
