<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import PageBreadcrumb from '@/components/PageBreadcrumb.vue'
import GlobalSearch from '@/components/GlobalSearch.vue'

const router = useRouter()
const isCollapse = ref(false)
const showSearch = ref(false)

// Ctrl+K / Cmd+K 全局快捷键
const handleKeydown = (e: KeyboardEvent) => {
  if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
    e.preventDefault()
    showSearch.value = !showSearch.value
  }
  if (e.key === 'Escape') showSearch.value = false
}
onMounted(() => document.addEventListener('keydown', handleKeydown))
onUnmounted(() => document.removeEventListener('keydown', handleKeydown))

const handleSelect = (key: string) => {
  router.push(key)
}
</script>

<template>
  <el-container class="layout-container">
    <!-- 侧边栏 -->
    <el-aside :width="isCollapse ? '64px' : '200px'" class="aside">
      <div class="logo" @click="router.push('/')">
        <el-icon :size="24"><Edit /></el-icon>
        <span v-show="!isCollapse">小说写作</span>
      </div>
      
      <el-menu
        :default-active="$route.path"
        :collapse="isCollapse"
        @select="handleSelect"
        class="side-menu"
      >
        <el-menu-item index="/">
          <el-icon><HomeFilled /></el-icon>
          <template #title>首页</template>
        </el-menu-item>

        <el-menu-item @click="showSearch = true">
          <el-icon><Search /></el-icon>
          <template #title>搜索 <el-tag size="small" type="info" style="margin-left:4px">⌘K</el-tag></template>
        </el-menu-item>
        
        <el-menu-item index="/projects">
          <el-icon><Folder /></el-icon>
          <template #title>小说管理</template>
        </el-menu-item>
        
        <el-menu-item index="/templates">
          <el-icon><Document /></el-icon>
          <template #title>模板管理</template>
        </el-menu-item>
        
        <el-menu-item index="/settings">
          <el-icon><Setting /></el-icon>
          <template #title>系统设置</template>
        </el-menu-item>
      </el-menu>
      
      <div class="collapse-btn" @click="isCollapse = !isCollapse">
        <el-icon>
          <Fold v-if="!isCollapse" />
          <Expand v-else />
        </el-icon>
      </div>
    </el-aside>
    
    <!-- 主内容区 -->
    <el-main class="main">
      <PageBreadcrumb />
      <slot />
    </el-main>

    <!-- 全局搜索 -->
    <GlobalSearch v-model:visible="showSearch" />
  </el-container>
</template>

<style scoped lang="scss">
.layout-container {
  height: 100vh;
}

.aside {
  background-color: #304156;
  transition: width 0.3s;
  display: flex;
  flex-direction: column;
}

.logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: #fff;
  font-size: 16px;
  font-weight: bold;
  cursor: pointer;
  border-bottom: 1px solid #3d4f65;
}

.side-menu {
  flex: 1;
  border-right: none;
  background-color: transparent;
}

.side-menu:not(.el-menu--collapse) {
  width: 200px;
}

:deep(.el-menu-item) {
  color: #bfcbd9;
  
  &:hover {
    background-color: #263445;
  }
  
  &.is-active {
    background-color: #1890ff;
    color: #fff;
  }
}

.collapse-btn {
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #bfcbd9;
  cursor: pointer;
  border-top: 1px solid #3d4f65;
  
  &:hover {
    background-color: #263445;
  }
}

.main {
  background-color: #f0f2f5;
  padding: 20px;
  overflow-y: auto;
}
</style>
