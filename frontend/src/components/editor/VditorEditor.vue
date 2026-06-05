<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, nextTick } from 'vue'
import Vditor from 'vditor'
import 'vditor/dist/index.css'

interface Props {
  modelValue?: string
  height?: number | string
  placeholder?: string
  disabled?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  modelValue: '',
  height: 500,
  placeholder: '开始写作...',
  disabled: false
})

const emit = defineEmits<{
  (e: 'update:modelValue', value: string): void
  (e: 'change', value: string): void
  (e: 'save', value: string): void
}>()

const editorRef = ref<HTMLElement>()
let vditor: Vditor | null = null

// 初始化编辑器
const initEditor = () => {
  if (!editorRef.value) return

  vditor = new Vditor(editorRef.value, {
    value: props.modelValue,
    height: props.height,
    placeholder: props.placeholder,
    mode: 'sv', // 分屏预览模式
    theme: 'classic',
    lang: 'zh_CN',
    toolbar: [
      'emoji',
      'headings',
      'bold',
      'italic',
      'strike',
      'link',
      '|',
      'list',
      'ordered-list',
      'check',
      'outdent',
      'indent',
      '|',
      'quote',
      'line',
      'code',
      'inline-code',
      'insert-before',
      'insert-after',
      '|',
      'undo',
      'redo',
      '|',
      'fullscreen',
      'edit-mode',
      'outline',
      '|',
      {
        name: 'save',
        tipPosition: 's',
        tip: '保存',
        className: 'save-btn',
        icon: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="16" height="16"><path fill="currentColor" d="M17 3H5c-1.11 0-2 .9-2 2v14c0 1.1.89 2 2 2h14c1.1 0 2-.9 2-2V7l-4-4zm-5 16c-1.66 0-3-1.34-3-3s1.34-3 3-3 3 1.34 3 3-1.34 3-3 3zm3-10H5V5h10v4z"/></svg>',
        click: () => {
          emit('save', vditor?.getValue() || '')
        }
      }
    ],
    toolbarConfig: {
      hide: false,
      pin: true
    },
    outline: {
      enable: true,
      position: 'right'
    },
    cache: {
      enable: false
    },
    input: (value: string) => {
      emit('update:modelValue', value)
      emit('change', value)
    },
    after: () => {
      // 编辑器初始化完成
      if (props.disabled && vditor) {
        vditor.disabled()
      }
    }
  })
}

// 监听值变化
watch(() => props.modelValue, (newVal) => {
  if (vditor && newVal !== vditor.getValue()) {
    vditor.setValue(newVal)
  }
})

// 监听禁用状态
watch(() => props.disabled, (newVal) => {
  if (vditor) {
    if (newVal) {
      vditor.disabled()
    } else {
      vditor.enable()
    }
  }
})

// 获取编辑器内容
const getValue = (): string => {
  return vditor?.getValue() || ''
}

// 设置编辑器内容
const setValue = (value: string) => {
  vditor?.setValue(value)
}

// 获取HTML
const getHTML = (): string => {
  return vditor?.getHTML() || ''
}

// 暴露方法
defineExpose({
  getValue,
  setValue,
  getHTML,
  vditor: () => vditor
})

onMounted(() => {
  nextTick(() => {
    initEditor()
  })
})

onUnmounted(() => {
  vditor?.destroy()
  vditor = null
})
</script>

<template>
  <div class="vditor-wrapper">
    <div ref="editorRef"></div>
  </div>
</template>

<style scoped lang="scss">
.vditor-wrapper {
  width: 100%;
  
  :deep(.vditor) {
    border: 1px solid #dcdfe6;
    border-radius: 4px;
    
    &:hover {
      border-color: #c0c4cc;
    }
  }
  
  :deep(.vditor-toolbar) {
    border-bottom: 1px solid #dcdfe6;
    padding: 4px 8px;
  }
  
  :deep(.save-btn) {
    color: #409eff;
    
    &:hover {
      color: #66b1ff;
    }
  }
}
</style>
