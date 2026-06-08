<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api/client'

const route = useRoute()
const router = useRouter()
const projectId = Number(route.params.id)
const loading = ref(true)
const stats = ref<any>(null)
const project = ref<any>(null)

const loadData = async () => {
  loading.value = true
  try {
    const [s, p] = await Promise.all([
      api.get(`/projects/${projectId}/writing-stats`),
      api.get(`/projects/${projectId}`)
    ])
    stats.value = s
    project.value = p
  } catch { /* */ } finally { loading.value = false }
}

onMounted(loadData)

const maxDailyWords = () => {
  if (!stats.value?.daily_stats?.length) return 1
  return Math.max(...stats.value.daily_stats.map((d: any) => d.words_added), 1)
}
</script>

<template>
  <div class="stats-page" v-loading="loading">
    <!-- 头部 -->
    <div class="page-header">
      <el-button @click="router.push(`/projects/${projectId}`)">← 返回项目</el-button>
      <h1>📊 写作统计 · {{ project?.name }}</h1>
    </div>

    <template v-if="stats">
      <!-- 概览卡片 -->
      <div class="stat-cards">
        <div class="stat-card">
          <div class="stat-icon">📝</div>
          <div class="stat-body">
            <div class="stat-value">{{ stats.total_words.toLocaleString() }}</div>
            <div class="stat-label">总字数</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon">📖</div>
          <div class="stat-body">
            <div class="stat-value">{{ stats.total_chapters }}</div>
            <div class="stat-label">总章节</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon">✅</div>
          <div class="stat-body">
            <div class="stat-value">{{ stats.completed_chapters }}</div>
            <div class="stat-label">已完成</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon">🔥</div>
          <div class="stat-body">
            <div class="stat-value">{{ stats.writing_streak }} 天</div>
            <div class="stat-label">连续写作</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon">📅</div>
          <div class="stat-body">
            <div class="stat-value">{{ stats.today_words.toLocaleString() }}</div>
            <div class="stat-label">今日字数</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon">📊</div>
          <div class="stat-body">
            <div class="stat-value">{{ stats.completion_rate }}%</div>
            <div class="stat-label">目标完成度</div>
          </div>
        </div>
      </div>

      <!-- 进度条 -->
      <div class="progress-section">
        <div class="progress-header">
          <span>写作进度</span>
          <span>{{ stats.total_words.toLocaleString() }} / {{ (stats.target_word_count || 0).toLocaleString() }} 字</span>
        </div>
        <el-progress :percentage="Math.min(stats.completion_rate, 100)" :stroke-width="16" :format="(p: number) => p + '%'" />
      </div>

      <!-- 每日字数趋势 -->
      <div class="chart-section">
        <h3>📈 近 30 天字数趋势</h3>
        <div class="bar-chart">
          <div v-for="day in stats.daily_stats" :key="day.date" class="bar-item" :title="`${day.date}: ${day.words_added} 字`">
            <div class="bar-fill" :style="{ height: (day.words_added / maxDailyWords() * 100) + '%' }"></div>
            <div class="bar-label">{{ day.date.slice(5) }}</div>
          </div>
        </div>
      </div>

      <!-- 章节字数分布 -->
      <div class="chart-section">
        <h3>📊 章节字数分布</h3>
        <div class="chapter-bars">
          <div v-for="i in stats.total_chapters" :key="i" class="chapter-bar-item">
            <div class="ch-bar-fill" :style="{ height: '60%' }"></div>
            <div class="ch-bar-label">{{ i }}</div>
          </div>
        </div>
        <p class="chart-note">每章平均 {{ stats.avg_words_per_chapter.toLocaleString() }} 字</p>
      </div>
    </template>
  </div>
</template>

<style scoped lang="scss">
.stats-page {
  max-width: 1000px;
  margin: 0 auto;
}

.page-header {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 28px;

  h1 { margin: 0; font-size: 24px; }
}

.stat-cards {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 14px;
  margin-bottom: 24px;
}

.stat-card {
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 14px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.04);

  .stat-icon { font-size: 28px; }
  .stat-value { font-size: 22px; font-weight: 700; color: #1a1a2e; }
  .stat-label { font-size: 12px; color: #aaa; margin-top: 2px; }
}

.progress-section {
  background: #fff;
  border-radius: 12px;
  padding: 24px;
  margin-bottom: 24px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.04);

  .progress-header {
    display: flex;
    justify-content: space-between;
    margin-bottom: 12px;
    font-size: 14px;
    color: #666;
  }
}

.chart-section {
  background: #fff;
  border-radius: 12px;
  padding: 24px;
  margin-bottom: 24px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.04);

  h3 { margin: 0 0 20px; font-size: 16px; }
}

.bar-chart {
  display: flex;
  align-items: flex-end;
  gap: 4px;
  height: 200px;
  padding-bottom: 28px;
  position: relative;

  .bar-item {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    height: 100%;
    justify-content: flex-end;
    position: relative;

    .bar-fill {
      width: 100%;
      min-height: 2px;
      background: linear-gradient(180deg, #667eea, #764ba2);
      border-radius: 3px 3px 0 0;
      transition: height 0.3s;
    }

    .bar-label {
      position: absolute;
      bottom: -24px;
      font-size: 10px;
      color: #bbb;
      white-space: nowrap;
      transform: rotate(-45deg);
    }
  }
}

.chapter-bars {
  display: flex;
  align-items: flex-end;
  gap: 6px;
  height: 120px;
  margin-bottom: 12px;

  .chapter-bar-item {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    height: 100%;
    justify-content: flex-end;

    .ch-bar-fill {
      width: 100%;
      background: linear-gradient(180deg, #52c41a, #389e0d);
      border-radius: 3px 3px 0 0;
    }

    .ch-bar-label {
      margin-top: 6px;
      font-size: 11px;
      color: #aaa;
    }
  }
}

.chart-note {
  text-align: center;
  color: #aaa;
  font-size: 13px;
  margin: 0;
}
</style>
