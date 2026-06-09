import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5174,
    host: '127.0.0.1',
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8080',
        changeOrigin: true
      }
    }
  },
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src')
    }
  },
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          // 框架核心
          'vendor-vue': ['vue', 'vue-router', 'pinia'],
          // Element Plus
          'vendor-element': ['element-plus', '@element-plus/icons-vue'],
          // 编辑器（体积大，独立 chunk）
          'vendor-editor': ['vditor', 'marked'],
          // 图表（mermaid 很大，按需加载）
          'vendor-chart': ['mermaid'],
        }
      }
    },
    chunkSizeWarningLimit: 600,
  }
})
