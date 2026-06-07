import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus, { ElMessage } from 'element-plus'
import 'element-plus/dist/index.css'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'

import App from './App.vue'
import router from './router'
import './assets/styles/main.scss'

const app = createApp(App)

// 注册Element Plus图标
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

// 全局 Vue 错误处理 - 防止白屏
app.config.errorHandler = (err, instance, info) => {
  console.error('[Vue Error]', err, info)
  const message = (err as any)?.message || '页面渲染出错'
  ElMessage.error(message)
}

// 捕获未处理的 Promise 异常
window.addEventListener('unhandledrejection', (event) => {
  console.error('[Unhandled Rejection]', event.reason)
  const message = event.reason?.message || '操作失败'
  ElMessage.error(message)
})

app.use(createPinia())
app.use(router)
app.use(ElementPlus)

app.mount('#app')
