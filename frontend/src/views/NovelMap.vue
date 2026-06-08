<script setup lang="ts">
import { ref, onMounted, nextTick, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api/client'
import mermaid from 'mermaid'

const route = useRoute()
const router = useRouter()
const projectId = Number(route.params.id)
const loading = ref(true)
const activeTab = ref('structure')

const project = ref<any>(null)
const chapters = ref<any[]>([])
const characters = ref<any[]>([])
const foreshadowing = ref<any[]>([])
const worldItems = ref<any[]>([])

// 缩放状态
const scale = ref(1)
const MIN_SCALE = 0.3
const MAX_SCALE = 3
const SCALE_STEP = 0.2

const zoomIn = () => { scale.value = Math.min(scale.value + SCALE_STEP, MAX_SCALE) }
const zoomOut = () => { scale.value = Math.max(scale.value - SCALE_STEP, MIN_SCALE) }
const zoomReset = () => { scale.value = 1 }

// 鼠标滚轮缩放
const handleWheel = (e: WheelEvent) => {
  if (e.ctrlKey || e.metaKey) {
    e.preventDefault()
    if (e.deltaY < 0) zoomIn()
    else zoomOut()
  }
}

// 初始化 mermaid
mermaid.initialize({
  startOnLoad: false,
  theme: 'base',
  themeVariables: {
    primaryColor: '#e8f4fd',
    primaryTextColor: '#1a1a2e',
    primaryBorderColor: '#667eea',
    lineColor: '#667eea',
    fontSize: '14px',
  },
  flowchart: { curve: 'basis', padding: 16 },
})

const tabs = [
  { key: 'structure', label: '📖 卷章结构', desc: '章节分布与完成状态' },
  { key: 'characters', label: '👥 角色图谱', desc: '角色体系与关系' },
  { key: 'foreshadowing', label: '🔮 伏笔线索', desc: '伏笔埋设与回收' },
  { key: 'worldbuilding', label: '🌍 世界观', desc: '设定要素总览' },
]

// 加载数据
const loadData = async () => {
  loading.value = true
  try {
    const [p, ch, char, fs, wb] = await Promise.all([
      api.get(`/projects/${projectId}`),
      api.get(`/projects/${projectId}/chapters`),
      api.get(`/projects/${projectId}/characters`),
      api.get(`/projects/${projectId}/foreshadowing`),
      api.get(`/projects/${projectId}/worldbuilding`),
    ])
    project.value = p
    chapters.value = ch
    characters.value = char
    foreshadowing.value = fs
    worldItems.value = wb
  } catch { /* */ } finally { loading.value = false }
}

// ============ 图表生成 ============

// ① 卷章结构图
const buildStructureChart = (): string => {
  if (!chapters.value.length) return ''

  const volumes = new Map<number, any[]>()
  chapters.value.forEach(ch => {
    const vol = ch.volume_number || 1
    if (!volumes.has(vol)) volumes.set(vol, [])
    volumes.get(vol)!.push(ch)
  })

  const statusStyle: Record<string, string> = {
    draft: 'fill:#f0f0f0,stroke:#d9d9d9,color:#999',
    writing: 'fill:#e8f4fd,stroke:#667eea,color:#333',
    completed: 'fill:#d4edda,stroke:#52c41a,color:#333',
  }

  let lines: string[] = ['flowchart TB']
  const name = project.value?.name || '小说'
  lines.push(`  root["📕 ${name}"]`)

  for (const [vol, chs] of volumes) {
    const volId = `vol${vol}`
    lines.push(`  root --> ${volId}["📚 第${vol}卷"]`)

    chs.forEach(ch => {
      const chId = `ch${ch.id}`
      const title = ch.title || '未命名'
      const words = ch.word_count ? `(${(ch.word_count / 1000).toFixed(1)}k)` : ''
      const status = ch.status || 'draft'
      lines.push(`  ${volId} --> ${chId}["第${ch.chapter_number}章 ${title} ${words}"]`)
      lines.push(`  style ${chId} ${statusStyle[status] || statusStyle.draft}`)
    })
  }

  lines.push('')
  lines.push('  legend["⬜ 草稿　　🔵 写作中　　✅ 已完成"]')
  lines.push('  style legend fill:#fff,stroke:#eee,color:#999')

  return lines.join('\n')
}

// ② 角色图谱
const buildCharactersChart = (): string => {
  if (!characters.value.length) return ''

  const roleColors: Record<string, string> = {
    main: 'fill:#fff0f0,stroke:#ff4d4f,color:#333',
    supporting: 'fill:#e8f4fd,stroke:#667eea,color:#333',
    minor: 'fill:#f5f5f5,stroke:#d9d9d9,color:#666',
  }
  const roleLabel: Record<string, string> = {
    main: '主角',
    supporting: '配角',
    minor: '次要',
  }

  let lines: string[] = ['flowchart LR']
  lines.push(`  root["👥 角色图谱"]`)

  const sorted = [...characters.value].sort((a, b) => {
    const order = { main: 0, supporting: 1, minor: 2 }
    return (order[a.role_type] ?? 3) - (order[b.role_type] ?? 3)
  })

  const groups = new Map<string, any[]>()
  sorted.forEach(c => {
    const rt = c.role_type || 'supporting'
    if (!groups.has(rt)) groups.set(rt, [])
    groups.get(rt)!.push(c)
  })

  for (const [rt, chars] of groups) {
    const groupId = `group_${rt}`
    lines.push(`  root --> ${groupId}["${roleLabel[rt] || rt}"]`)

    chars.forEach(c => {
      const cId = `char${c.id}`
      const identity = c.identity ? `\\n${c.identity}` : ''
      lines.push(`  ${groupId} --> ${cId}["${c.name}${identity}"]`)
      lines.push(`  style ${cId} ${roleColors[rt] || roleColors.minor}`)
    })
  }

  return lines.join('\n')
}

// ③ 伏笔线索图
const buildForeshadowingChart = (): string => {
  if (!foreshadowing.value.length) return ''

  const statusColors: Record<string, string> = {
    active: 'fill:#fff7e6,stroke:#faad14,color:#333',
    resolved: 'fill:#d4edda,stroke:#52c41a,color:#333',
    abandoned: 'fill:#f5f5f5,stroke:#d9d9d9,color:#999',
  }
  const statusLabel: Record<string, string> = {
    active: '🟡 待回收',
    resolved: '🟢 已回收',
    abandoned: '⬜ 已放弃',
  }

  let lines: string[] = ['flowchart LR']
  lines.push(`  root["🔮 伏笔线索"]`)

  const groups = new Map<string, any[]>()
  foreshadowing.value.forEach(f => {
    const st = f.status || 'active'
    if (!groups.has(st)) groups.set(st, [])
    groups.get(st)!.push(f)
  })

  for (const [st, items] of groups) {
    const groupId = `fs_group_${st}`
    lines.push(`  root --> ${groupId}["${statusLabel[st] || st}"]`)

    items.forEach(f => {
      const fId = `fs${f.id}`
      const code = f.code || `F${f.id}`
      const desc = (f.description || '').substring(0, 20)
      lines.push(`  ${groupId} --> ${fId}["${code}: ${desc}"]`)
      lines.push(`  style ${fId} ${statusColors[st] || statusColors.active}`)
    })
  }

  return lines.join('\n')
}

// ④ 世界观要素图（mindmap）
// mermaid mindmap 用缩进表示层级，不支持 --> 和 :::
const buildWorldChart = (): string => {
  if (!worldItems.value.length) return ''

  const name = project.value?.name || '小说'
  let lines: string[] = ['mindmap']
  lines.push(`  root(("${name}世界观"))`)

  const groups = new Map<string, any[]>()
  worldItems.value.forEach(w => {
    const cat = w.category || '其他'
    if (!groups.has(cat)) groups.set(cat, [])
    groups.get(cat)!.push(w)
  })

  for (const [cat, items] of groups) {
    // 二级节点：分类
    lines.push(`    ${cat}`)

    items.forEach(w => {
      const title = w.title || ''
      const marker = w.is_core ? '⭐' : ''
      // 三级节点：具体要素，用缩进
      lines.push(`      ${marker} ${title}`)
    })
  }

  return lines.join('\n')
}

// ============ 渲染 ============
const chartMap: Record<string, () => string> = {
  structure: buildStructureChart,
  characters: buildCharactersChart,
  foreshadowing: buildForeshadowingChart,
  worldbuilding: buildWorldChart,
}

const renderChart = async () => {
  await nextTick()
  const container = document.getElementById('mermaid-container')
  if (!container) return

  const generator = chartMap[activeTab.value]
  if (!generator) return

  const code = generator()
  if (!code) {
    container.innerHTML = '<div class="empty-hint">暂无数据，请先添加内容</div>'
    return
  }

  try {
    container.innerHTML = ''
    const { svg } = await mermaid.render(`mermaid-${activeTab.value}-${Date.now()}`, code)
    container.innerHTML = svg
    // 点击章节节点跳转
    container.querySelectorAll('[id^="ch"]').forEach(el => {
      const id = el.id.replace('ch', '')
      if (id && !isNaN(Number(id))) {
        (el as HTMLElement).style.cursor = 'pointer'
        el.addEventListener('click', () => router.push(`/projects/${projectId}/chapters/${id}`))
      }
    })
  } catch (e: any) {
    container.innerHTML = `<div class="empty-hint">图表渲染失败: ${e.message || '未知错误'}</div>`
  }
}

watch(activeTab, () => {
  scale.value = 1
  renderChart()
})

onMounted(async () => {
  await loadData()
  renderChart()
})
</script>

<template>
  <div class="novel-map-page" v-loading="loading">
    <!-- 顶部 -->
    <div class="page-header">
      <el-button @click="router.push(`/projects/${projectId}`)">← 返回项目</el-button>
      <h1>🗺️ 小说地图 · {{ project?.name }}</h1>
    </div>

    <!-- Tab 切换 -->
    <div class="map-tabs">
      <div
        v-for="tab in tabs"
        :key="tab.key"
        class="map-tab"
        :class="{ active: activeTab === tab.key }"
        @click="activeTab = tab.key"
      >
        <span class="tab-label">{{ tab.label }}</span>
        <span class="tab-desc">{{ tab.desc }}</span>
      </div>
    </div>

    <!-- 缩放控件 -->
    <div class="zoom-controls">
      <el-button-group>
        <el-button size="small" @click="zoomOut" :disabled="scale <= MIN_SCALE">
          <el-icon><ZoomOut /></el-icon>
        </el-button>
        <el-button size="small" disabled class="zoom-value">{{ Math.round(scale * 100) }}%</el-button>
        <el-button size="small" @click="zoomIn" :disabled="scale >= MAX_SCALE">
          <el-icon><ZoomIn /></el-icon>
        </el-button>
        <el-button size="small" @click="zoomReset">
          <el-icon><FullScreen /></el-icon> 重置
        </el-button>
      </el-button-group>
      <span class="zoom-hint">Ctrl+滚轮缩放</span>
    </div>

    <!-- 图表区域 -->
    <div class="chart-area" @wheel="handleWheel">
      <div class="chart-scroll" :style="{ transform: `scale(${scale})`, transformOrigin: 'top center' }">
        <div id="mermaid-container" class="mermaid-box"></div>
      </div>
    </div>
  </div>
</template>

<style scoped lang="scss">
.novel-map-page {
  max-width: 1200px;
  margin: 0 auto;
  padding-bottom: 40px;
}

.page-header {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 24px;
  h1 { margin: 0; font-size: 24px; }
}

.map-tabs {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}

.map-tab {
  flex: 1;
  min-width: 160px;
  padding: 16px 20px;
  background: #fff;
  border-radius: 12px;
  cursor: pointer;
  border: 2px solid transparent;
  transition: all 0.2s;
  box-shadow: 0 1px 3px rgba(0,0,0,0.04);

  &:hover {
    border-color: #c4b5fd;
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(102,126,234,0.15);
  }

  &.active {
    border-color: #667eea;
    background: linear-gradient(135deg, #f0f0ff 0%, #e8f4fd 100%);
  }

  .tab-label {
    display: block;
    font-size: 15px;
    font-weight: 600;
    color: #1a1a2e;
    margin-bottom: 4px;
  }

  .tab-desc {
    display: block;
    font-size: 12px;
    color: #999;
  }
}

.zoom-controls {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;

  .zoom-value {
    min-width: 60px;
    text-align: center;
    font-size: 13px;
    color: #666;
  }

  .zoom-hint {
    font-size: 12px;
    color: #bbb;
  }
}

.chart-area {
  background: #fff;
  border-radius: 16px;
  padding: 32px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.04);
  min-height: 400px;
  overflow: auto;
  max-height: 75vh;
}

.chart-scroll {
  transition: transform 0.15s ease;
  min-width: fit-content;
}

.mermaid-box {
  display: flex;
  justify-content: center;
  min-height: 300px;

  :deep(svg) {
    max-width: none;
    height: auto;
  }
}

.empty-hint {
  text-align: center;
  color: #ccc;
  font-size: 16px;
  padding: 80px 0;
}
</style>
