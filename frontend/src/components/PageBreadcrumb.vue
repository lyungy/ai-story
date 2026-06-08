<script setup lang="ts">
import { computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useProjectStore } from '@/stores/project'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()

interface BreadcrumbItem {
  label: string
  path?: string
}

// 当路由变化时，如果有 :id 或 :projectId 参数，自动加载项目名
watch(
  () => route.params,
  (params) => {
    const id = params.id || params.projectId
    if (id) projectStore.ensureProject(Number(id))
  },
  { immediate: true }
)

const breadcrumbs = computed<BreadcrumbItem[]>(() => {
  const meta = route.meta.breadcrumb as BreadcrumbItem[] | undefined
  if (!meta) return []

  return meta.map(item => {
    let label = item.label
    let path = item.path

    // 替换动态参数
    if (path) {
      path = path.replace(/:(\w+)/g, (_, key) => {
        const val = route.params[key]
        return val ? String(val) : key
      })
    }

    // 解析 :name → 项目名
    if (label === ':name') {
      label = projectStore.projectName || '...'
    }

    return { label, path }
  })
})

const handleClick = (item: BreadcrumbItem) => {
  if (item.path) router.push(item.path)
}
</script>

<template>
  <el-breadcrumb v-if="breadcrumbs.length > 0" separator="/" class="page-breadcrumb">
    <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
    <el-breadcrumb-item
      v-for="(item, i) in breadcrumbs"
      :key="i"
      :to="item.path && i < breadcrumbs.length - 1 ? { path: item.path } : undefined"
    >
      {{ item.label }}
    </el-breadcrumb-item>
  </el-breadcrumb>
</template>

<style scoped>
.page-breadcrumb {
  margin-bottom: 20px;
  font-size: 14px;
}
</style>
