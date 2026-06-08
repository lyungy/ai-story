<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api/client'

const router = useRouter()
const projects = ref([])
const loading = ref(true)

// 加载项目列表
const loadProjects = async () => {
  loading.value = true
  try {
    projects.value = await api.get('/projects')
  } catch (error) {
    console.error('加载项目失败:', error)
  } finally {
    loading.value = false
  }
}

// 跳转到小说工作台
const goToProject = (id) => {
  router.push(`/projects/${id}`)
}

// 继续写作（跳转到最后编辑的章节）
const resumeWriting = (project, event) => {
  event.stopPropagation()
  if (project.last_chapter) {
    router.push(`/projects/${project.id}/chapters/${project.last_chapter.id}`)
  } else {
    router.push(`/projects/${project.id}/chapters/new`)
  }
}

// 创建新小说
const createProject = () => {
  router.push('/projects/new')
}

onMounted(loadProjects)
</script>

<template>
  <div class="home-page">
    <!-- Hero区域 -->
    <div class="hero-section">
      <div class="hero-content">
        <h1>📚 AI小说写作系统</h1>
        <p class="subtitle">让AI成为你的创作助手，轻松写出精彩小说</p>
        
        <div class="hero-actions">
          <el-button type="primary" size="large" @click="createProject">
            <el-icon><Plus /></el-icon>
            开始创作新小说
          </el-button>
          <el-button size="large" @click="router.push('/templates')">
            <el-icon><Document /></el-icon>
            浏览写作模板
          </el-button>
        </div>
      </div>
      
      <!-- 特性介绍 -->
      <div class="features">
        <div class="feature-card">
          <div class="feature-icon">🤖</div>
          <h3>AI智能生成</h3>
          <p>基于你的设定，AI自动生成章节内容</p>
        </div>
        <div class="feature-card">
          <div class="feature-icon">📝</div>
          <h3>引导式创作</h3>
          <p>从世界观到章节，一步步完成创作</p>
        </div>
        <div class="feature-card">
          <div class="feature-icon">🔍</div>
          <h3>一致性检查</h3>
          <p>自动检查角色、剧情的一致性</p>
        </div>
        <div class="feature-card">
          <div class="feature-icon">📊</div>
          <h3>进度追踪</h3>
          <p>实时查看创作进度和统计数据</p>
        </div>
      </div>
    </div>
    
    <!-- 最近项目 -->
    <div class="recent-section" v-if="projects.length > 0">
      <div class="section-header">
        <h2>📖 最近的小说</h2>
        <el-button text @click="router.push('/projects')">
          查看全部 →
        </el-button>
      </div>
      
      <div class="project-grid" v-loading="loading">
        <el-card 
          v-for="project in projects.slice(0, 6)" 
          :key="project.id"
          class="project-card"
          shadow="hover"
          @click="goToProject(project.id)"
        >
          <div class="project-header">
            <h3>{{ project.name }}</h3>
            <el-tag size="small">{{ project.genre || '未分类' }}</el-tag>
          </div>
          
          <p class="project-desc">{{ project.description || '暂无简介' }}</p>
          
          <div class="project-meta">
            <span>🎯 {{ (project.target_word_count / 10000).toFixed(0) }}万字</span>
            <span>📅 {{ new Date(project.updated_at).toLocaleDateString() }}</span>
          </div>
          <div class="project-resume">
            <el-button v-if="project.last_chapter" type="primary" size="small" @click="resumeWriting(project, $event)">
              ✍️ 继续写 第{{ project.last_chapter.chapter_number }}章 {{ project.last_chapter.title }}
            </el-button>
            <el-button v-else type="primary" size="small" plain @click="resumeWriting(project, $event)">
              ✍️ 开始写第一章
            </el-button>
          </div>
        </el-card>
        
        <!-- 创建新小说卡片 -->
        <el-card 
          class="project-card create-card"
          shadow="hover"
          @click="createProject"
        >
          <div class="create-content">
            <el-icon :size="48"><Plus /></el-icon>
            <span>创建新小说</span>
          </div>
        </el-card>
      </div>
    </div>
    
    <!-- 空状态 -->
    <div class="empty-section" v-else-if="!loading">
      <el-empty description="还没有项目，开始你的第一部小说吧！">
        <el-button type="primary" size="large" @click="createProject">
          <el-icon><Plus /></el-icon>
          创建第一个小说
        </el-button>
      </el-empty>
    </div>
    
    <!-- 快速开始指南 -->
    <div class="guide-section">
      <h2>🚀 快速开始</h2>
      
      <div class="steps">
        <div class="step">
          <div class="step-num">1</div>
          <div class="step-content">
            <h4>创建小说</h4>
            <p>设置小说名称、类型、目标字数</p>
          </div>
        </div>
        
        <div class="step-arrow">→</div>
        
        <div class="step">
          <div class="step-num">2</div>
          <div class="step-content">
            <h4>基础设定</h4>
            <p>创建世界观、角色、核心规则</p>
          </div>
        </div>
        
        <div class="step-arrow">→</div>
        
        <div class="step">
          <div class="step-num">3</div>
          <div class="step-content">
            <h4>规划大纲</h4>
            <p>设计故事结构和章节规划</p>
          </div>
        </div>
        
        <div class="step-arrow">→</div>
        
        <div class="step">
          <div class="step-num">4</div>
          <div class="step-content">
            <h4>开始创作</h4>
            <p>AI辅助生成，人工润色完善</p>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped lang="scss">
.home-page {
  min-height: 100vh;
  background: #f0f2f5;
}

.hero-section {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 60px 40px;
  color: #fff;
}

.hero-content {
  max-width: 800px;
  margin: 0 auto;
  text-align: center;
  
  h1 {
    font-size: 42px;
    margin: 0 0 15px 0;
  }
  
  .subtitle {
    font-size: 18px;
    opacity: 0.9;
    margin: 0 0 30px 0;
  }
}

.hero-actions {
  display: flex;
  justify-content: center;
  gap: 15px;
}

.features {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
  max-width: 1000px;
  margin: 40px auto 0;
}

.feature-card {
  background: rgba(255, 255, 255, 0.1);
  backdrop-filter: blur(10px);
  border-radius: 12px;
  padding: 25px;
  text-align: center;
  transition: transform 0.2s;
  
  &:hover {
    transform: translateY(-5px);
  }
  
  .feature-icon {
    font-size: 40px;
    margin-bottom: 15px;
  }
  
  h3 {
    margin: 0 0 10px 0;
    font-size: 16px;
  }
  
  p {
    margin: 0;
    font-size: 14px;
    opacity: 0.8;
  }
}

.recent-section {
  max-width: 1200px;
  margin: 30px auto;
  padding: 0 20px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  
  h2 {
    margin: 0;
    font-size: 20px;
  }
}

.project-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 20px;
}

.project-card {
  cursor: pointer;
  transition: all 0.2s;
  
  &:hover {
    transform: translateY(-5px);
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.1);
  }
  
  .project-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 10px;
    
    h3 {
      margin: 0;
      font-size: 18px;
      color: #303133;
    }
  }
  
  .project-desc {
    color: #606266;
    font-size: 14px;
    margin: 0 0 15px 0;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  
  .project-meta {
    display: flex;
    justify-content: space-between;
    color: #909399;
    font-size: 13px;
    margin-bottom: 12px;
  }

  .project-resume {
    border-top: 1px solid #f0f0f0;
    padding-top: 12px;
    margin-top: 4px;
  }
}

.create-card {
  border: 2px dashed #dcdfe6;
  background: #fafafa;
  
  &:hover {
    border-color: #409eff;
    background: #ecf5ff;
  }
  
  .create-content {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    height: 150px;
    color: #909399;
    
    span {
      margin-top: 10px;
      font-size: 16px;
    }
  }
}

.guide-section {
  max-width: 1000px;
  margin: 40px auto;
  padding: 30px;
  background: #fff;
  border-radius: 12px;
  
  h2 {
    text-align: center;
    margin: 0 0 30px 0;
    font-size: 24px;
  }
}

.steps {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 15px;
}

.step {
  text-align: center;
  padding: 20px;
  
  .step-num {
    width: 40px;
    height: 40px;
    background: linear-gradient(135deg, #667eea, #764ba2);
    color: #fff;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: bold;
    margin: 0 auto 15px;
  }
  
  h4 {
    margin: 0 0 5px 0;
    color: #303133;
  }
  
  p {
    margin: 0;
    color: #909399;
    font-size: 13px;
  }
}

.step-arrow {
  font-size: 24px;
  color: #c0c4cc;
}

.empty-section {
  padding: 80px 20px;
  text-align: center;
}
</style>
