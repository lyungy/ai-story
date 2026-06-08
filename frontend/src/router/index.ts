import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'Home',
      component: () => import('@/views/Home.vue'),
      meta: { title: '首页' }
    },
    {
      path: '/projects/new',
      name: 'ProjectWizard',
      component: () => import('@/views/ProjectWizard.vue'),
      meta: { title: '创建小说' }
    },
    {
      path: '/projects',
      name: 'ProjectList',
      component: () => import('@/views/ProjectList.vue'),
      meta: { title: '小说管理' }
    },
    {
      path: '/projects/:id',
      name: 'ProjectDashboard',
      component: () => import('@/views/ProjectDashboard.vue'),
      meta: {
        title: '小说工作台',
        breadcrumb: [{ label: '小说管理', path: '/projects' }, { label: ':name' }]
      }
    },
    {
      path: '/projects/:id/chapters',
      name: 'ChapterList',
      component: () => import('@/views/ChapterList.vue'),
      meta: {
        title: '章节管理',
        breadcrumb: [{ label: '小说管理', path: '/projects' }, { label: ':name', path: '/projects/:id' }, { label: '章节管理' }]
      }
    },
    {
      path: '/projects/:projectId/chapters/new',
      name: 'ChapterCreate',
      component: () => import('@/views/ChapterEditor.vue'),
      meta: {
        title: '新建章节',
        breadcrumb: [{ label: '小说管理', path: '/projects' }, { label: ':name', path: '/projects/:projectId' }, { label: '新建章节' }]
      }
    },
    {
      path: '/projects/:projectId/chapters/:chapterId',
      name: 'ChapterEditor',
      component: () => import('@/views/ChapterEditor.vue'),
      meta: {
        title: '章节编辑',
        breadcrumb: [{ label: '小说管理', path: '/projects' }, { label: ':name', path: '/projects/:projectId' }, { label: '章节编辑' }]
      }
    },
    {
      path: '/projects/:id/characters',
      name: 'CharacterList',
      component: () => import('@/views/CharacterList.vue'),
      meta: {
        title: '角色管理',
        breadcrumb: [{ label: '小说管理', path: '/projects' }, { label: ':name', path: '/projects/:id' }, { label: '角色管理' }]
      }
    },
    {
      path: '/projects/:id/worldbuilding',
      name: 'WorldBuilding',
      component: () => import('@/views/WorldBuilding.vue'),
      meta: {
        title: '世界观管理',
        breadcrumb: [{ label: '小说管理', path: '/projects' }, { label: ':name', path: '/projects/:id' }, { label: '世界观管理' }]
      }
    },
    {
      path: '/projects/:id/indices',
      name: 'IndexManagement',
      component: () => import('@/views/IndexManagement.vue'),
      meta: {
        title: '索引管理',
        breadcrumb: [{ label: '小说管理', path: '/projects' }, { label: ':name', path: '/projects/:id' }, { label: '索引管理' }]
      }
    },
    {
      path: '/projects/:id/consistency',
      name: 'ConsistencyCheck',
      component: () => import('@/views/ConsistencyCheck.vue'),
      meta: {
        title: '一致性检查',
        breadcrumb: [{ label: '小说管理', path: '/projects' }, { label: ':name', path: '/projects/:id' }, { label: '一致性检查' }]
      }
    },
    {
      path: '/projects/:id/settings',
      name: 'ProjectSettings',
      component: () => import('@/views/ProjectSettings.vue'),
      meta: {
        title: '小说设置',
        breadcrumb: [{ label: '小说管理', path: '/projects' }, { label: ':name', path: '/projects/:id' }, { label: '小说设置' }]
      }
    },
    {
      path: '/projects/:id/stats',
      name: 'WritingStats',
      component: () => import('@/views/WritingStats.vue'),
      meta: {
        title: '写作统计',
        breadcrumb: [{ label: '小说管理', path: '/projects' }, { label: ':name', path: '/projects/:id' }, { label: '写作统计' }]
      }
    },
    {
      path: '/projects/:id/novel-map',
      name: 'NovelMap',
      component: () => import('@/views/NovelMap.vue'),
      meta: {
        title: '小说地图',
        breadcrumb: [{ label: '小说管理', path: '/projects' }, { label: ':name', path: '/projects/:id' }, { label: '小说地图' }]
      }
    },
    {
      path: '/projects/:id/export',
      name: 'ExportProject',
      component: () => import('@/views/ExportProject.vue'),
      meta: {
        title: '导出小说',
        breadcrumb: [{ label: '小说管理', path: '/projects' }, { label: ':name', path: '/projects/:id' }, { label: '导出小说' }]
      }
    },
    {
      path: '/templates',
      name: 'TemplateList',
      component: () => import('@/views/TemplateList.vue'),
      meta: { title: '模板管理' }
    },
    {
      path: '/settings',
      name: 'Settings',
      component: () => import('@/views/Settings.vue'),
      meta: { title: '系统设置' }
    }
  ]
})

export default router
