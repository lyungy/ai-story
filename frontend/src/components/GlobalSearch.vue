<script setup lang="ts">
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api/client'

const props = defineProps<{ visible: boolean }>()
const emit = defineEmits(['update:visible'])
const router = useRouter()

const query = ref('')
const results = ref<any[]>([])
const loading = ref(false)
let timer: any = null

const search = () => {
  if (timer) clearTimeout(timer)
  if (!query.value.trim()) { results.value = []; return }
  timer = setTimeout(async () => {
    loading.value = true
    try {
      const data = await api.get('/search', { params: { q: query.value } })
      results.value = data.results || []
    } catch { results.value = [] }
    finally { loading.value = false }
  }, 300)
}

watch(query, search)

const navigate = (item: any) => {
  emit('update:visible', false)
  const pid = item.project_id
  if (item.type === 'chapter') router.push(`/projects/${pid}/chapters/${item.id}`)
  else if (item.type === 'character') router.push(`/projects/${pid}/characters`)
  else if (item.type === 'worldbuilding') router.push(`/projects/${pid}/worldbuilding`)
  else if (item.type === 'foreshadowing') router.push(`/projects/${pid}/indices`)
}

const typeLabel: Record<string, string> = {
  chapter: '📖 章节', character: '👤 角色', worldbuilding: '🌍 世界观', foreshadowing: '🔮 伏笔',
}

const typeTag: Record<string, string> = {
  chapter: '', character: 'success', worldbuilding: 'warning', foreshadowing: 'info',
}
</script>

<template>
  <el-dialog :model-value="visible" @update:model-value="emit('update:visible', $event)" title="🔍 全局搜索" width="650px" top="10vh" :close-on-click-modal="true">
    <el-input v-model="query" placeholder="搜索章节内容、角色名、世界观、伏笔...（Ctrl+K）" clearable size="large" autofocus>
      <template #prefix><el-icon><Search /></el-icon></template>
    </el-input>

    <div class="search-results" v-loading="loading">
      <div v-if="results.length === 0 && query.trim() && !loading" class="empty">没有找到匹配内容</div>
      <div v-for="(item, i) in results" :key="i" class="result-item" @click="navigate(item)">
        <div class="result-header">
          <el-tag size="small" :type="typeTag[item.type] as any">
            {{ typeLabel[item.type] }}
          </el-tag>
          <span class="result-title">{{ item.title || item.name || item.code }}</span>
          <span v-if="item.chapter_number" class="result-ch">第{{ item.chapter_number }}章</span>
          <el-tag v-if="item.project_name" size="small" type="info" effect="plain" class="project-tag">
            {{ item.project_name }}
          </el-tag>
        </div>
        <div class="result-snippet" v-if="item.snippet">{{ item.snippet }}</div>
      </div>
    </div>
  </el-dialog>
</template>

<style scoped>
.search-results { margin-top: 16px; max-height: 400px; overflow-y: auto; }
.empty { text-align: center; color: #999; padding: 40px; }
.result-item { padding: 12px; border-radius: 8px; cursor: pointer; transition: background 0.15s; }
.result-item:hover { background: #f5f7fa; }
.result-header { display: flex; align-items: center; gap: 8px; margin-bottom: 4px; }
.result-title { font-weight: 600; font-size: 14px; color: #333; }
.result-ch { font-size: 12px; color: #999; }
.project-tag { margin-left: auto; }
.result-snippet { font-size: 13px; color: #666; line-height: 1.5; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
</style>
