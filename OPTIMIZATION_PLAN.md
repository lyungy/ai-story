# AI-Story 优化技术方案

> 范围：P0-1/2/3/5 + P1-8/10/11，共 7 项

---

## P0-1: ChapterEditor.vue 拆分（2311 行 → ~300 行主文件）

### 现状分析

ChapterEditor.vue 一个文件包含 30+ 个 ref、20+ 个函数，混合了：
- 数据加载（项目/章节/角色/伏笔/世界观/情节进展）
- 保存逻辑（手动保存/自动保存/静默保存）
- AI 生成（完整生成/续写/重写/简单模式/流式输出）
- 选中文本工具栏（改写/扩写/缩写/对话化 + 预览确认）
- 情节进展管理（表单/AI 辅助/保存）
- UI 状态管理（全屏/预览/侧边栏/抽屉/弹窗）

### 拆分方案

#### 1. Composables（`src/composables/`）

| 文件 | 职责 | 提取的 ref / 函数 |
|------|------|-------------------|
| `useChapterData.ts` | 章节/项目/角色/伏笔等数据加载与缓存 | `project`, `chapter`, `characters`, `foreshadowing`, `worldbuilding`, `plotProgress`, `prevChapter`, `templates`, `loading`, `loadData()`, `filteredForeshadowing` |
| `useAutoSave.ts` | 自动保存 + 手动保存 + 脏检测 | `saving`, `saveStatus`, `lastSavedContent`, `isDirty`, `autoSaveTimer`, `handleSave()`, `silentSave()`, `autoSaveIfCreate()`, `startAutoSave()`, `stopAutoSave()` |
| `useAIStream.ts` | AI 流式生成（所有模式） | `generating`, `showStreamOutput`, `streamRef`, `streamController`, `pendingStreamType`, `handleAIGenerate()`, `handlePromptConfirm()`, `handleStreamComplete()`, `handleStreamStop()`, `handlePreviewPrompt()`, `handleSimpleGenerate()` |
| `useSelectionToolbar.ts` | 选中文本 AI 操作 + 改写预览 | `selectionToolbar`, `showRewritePreview`, `rewritePreviewData`, `rewritePreviewEditable`, `aiRewrite()`, `confirmRewrite()`, `cancelRewrite()`, `onMouseUp()`, `checkSelection()` |
| `usePlotProgress.ts` | 情节进展管理 | `showProgressDialog`, `progressForm`, `progressAIHint`, `progressAILoading`, `handleProgressAIGenerate()`, `handleSaveProgress()`, `handleRecordProgress()`, `handlePromptConfirmPlotProgress()`, `handleStreamCompletePlotProgress()` |

#### 2. 子组件（`src/components/editor/`）

| 文件 | 职责 |
|------|------|
| `EditorHeader.vue` | 顶部导航栏（返回/面包屑/标题输入/字数统计/保存状态） |
| `EditorToolbar.vue` | 工具栏（AI 生成/续写/更多/素材/预览/全屏） |
| `EditorSidebar.vue` | 左侧素材面板（大纲/角色卡片/情节进展/伏笔/创作笔记） |
| `RefPanel.vue` | 参考面板（上一章结尾 + 本章规划） |
| `SelectionToolbar.vue` | 选中文本浮层工具栏 |
| `CharacterDrawer.vue` | 角色详情抽屉 |
| `PlotProgressDialog.vue` | 情节进展对话框 |
| `RewritePreviewDialog.vue` | 改写预览确认弹窗 |

#### 3. 拆分后 ChapterEditor.vue（~300 行）

```typescript
// ChapterEditor.vue 拆分后结构
<script setup lang="ts">
// 1. 引入 composables
const { project, chapter, characters, ... } = useChapterData(projectId, chapterId)
const { saving, saveStatus, handleSave, ... } = useAutoSave(chapter, isCreateMode)
const { generating, handleAIGenerate, ... } = useAIStream(projectId, chapter, characters, ...)
const { selectionToolbar, aiRewrite, ... } = useSelectionToolbar(chapter)
const { showProgressDialog, progressForm, ... } = usePlotProgress(projectId, chapter)

// 2. 仅保留 UI 状态
const showPreview = ref(false)
const showContextPanel = ref(false)
const isFullscreen = ref(false)

// 3. 快捷键
const handleKeydown = (e: KeyboardEvent) => { ... }
</script>

<template>
  <EditorHeader ... />
  <EditorToolbar ... />
  <div class="editor-body">
    <EditorSidebar ... />
    <main>
      <RefPanel ... />
      <textarea v-model="chapter.content" ... />
      <SelectionToolbar ... />
    </main>
  </div>
  <!-- Dialogs -->
  <CharacterDrawer ... />
  <PlotProgressDialog ... />
  <RewritePreviewDialog ... />
  <PromptEditor ... />
  <StreamOutput ... />
</template>
```

---

## P0-2: ai.py 拆分（946 行 → ~200 行路由文件）

### 现状分析

ai.py 混合了：
- 路由定义（10+ 个 endpoint）
- Prompt 模板字符串（6 个大模板，共 ~300 行）
- SSE 流式处理逻辑
- JSON 提取工具函数
- 数据库查询逻辑

### 拆分方案

```
backend/app/
├── api/endpoints/
│   ├── ai.py              # 路由层，~200 行（仅路由 + 参数校验）
│   ├── ai_stream.py       # SSE 流式端点，~100 行
├── services/
│   ├── ai_service.py      # 不变（httpx 调用）
│   ├── ai_suggest.py      # AI 建议业务逻辑，~250 行
│   ├── prompt_assembler.py # 不变
│   ├── prompt_templates.py # 所有 Prompt 模板，~300 行
```

#### `prompt_templates.py` — 提取所有 Prompt 模板

```python
# 提取的常量：
CHARACTER_PROMPT, WORLDBUILDING_PROMPT, FORESHADOWING_PROMPT,
PLOT_PROGRESS_PROMPT, VOLUME_SUMMARY_PROMPT,
WIZARD_WORLD_PROMPT, WIZARD_CHARACTER_PROMPT, WIZARD_OUTLINE_PROMPT
```

#### `ai_suggest.py` — 提取建议业务逻辑

```python
class AISuggestService:
    """AI 建议服务"""
    
    async def suggest(self, request: AISuggestRequest, db: AsyncSession) -> dict:
        """统一入口，根据 suggest_type 分发"""
        ...
    
    async def _suggest_character(self, project, hint, db) -> dict: ...
    async def _suggest_worldbuilding(self, project, hint, db) -> dict: ...
    async def _suggest_foreshadowing(self, project, hint, db) -> dict: ...
    async def _suggest_plot_progress(self, project, chapter_id, hint, db) -> dict: ...
    async def _suggest_volume_summary(self, project, chapter_ids, hint, db) -> dict: ...
    
    @staticmethod
    def extract_json(text: str) -> dict: ...
```

#### `ai.py` — 精简后的路由层

```python
router = APIRouter()

@router.get("/providers")
async def list_providers(): ...

@router.post("/generate")
async def generate(request: AIGenerateRequest): ...

@router.post("/suggest")
async def ai_suggest(request: AISuggestRequest, db=Depends(get_db)):
    return await ai_suggest_service.suggest(request, db)

@router.post("/preview-prompt")
async def preview_prompt(request: AIChapterGenerateRequest): ...

@router.post("/stream")
async def ai_stream(request: AIStreamRequest): ...  # 委托给 ai_stream 模块

@router.post("/init-suggest")
async def ai_init_suggest(request: AIInitSuggestRequest): ...  # SSE，委托
```

---

## P0-3: 补 requirements.txt

### 方案

从当前 venv 导出精确版本：

```txt
# requirements.txt
fastapi==0.136.3
uvicorn==0.49.0
sqlalchemy==2.0.50
aiosqlite==0.22.1
httpx==0.28.1
pydantic==2.13.4
pyyaml==6.0.3
loguru==0.7.3
python-multipart==0.0.32
aiofiles==25.1.0
python-dotenv==1.2.2
python-slugify==8.0.4
```

同时补一个 `backend/requirements.txt`，根目录 `start.sh` 安装依赖时引用。

---

## P0-5: httpx 连接池复用

### 现状

```python
# ai_service.py 每次请求都新建 client
async with httpx.AsyncClient(timeout=300.0) as client:
    response = await client.post(...)
```

### 方案

```python
# ai_service.py
class AIService:
    def __init__(self):
        self._client: Optional[httpx.AsyncClient] = None
    
    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(300.0, connect=30.0),
                limits=httpx.Limits(
                    max_connections=20,          # 总连接数上限
                    max_keepalive_connections=5,  # 保活连接数
                    keepalive_expiry=60.0         # 保活超时
                )
            )
        return self._client
    
    async def generate(self, ...) -> str:
        client = self._get_client()
        response = await client.post(...)
        ...
    
    async def stream(self, ...) -> AsyncGenerator:
        client = self._get_client()
        async with client.stream(...) as response:
            ...
    
    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

# main.py shutdown hook
@app.on_event("shutdown")
async def shutdown_event():
    await ai_service.close()
```

---

## P1-8: 前端错误边界

### 方案

#### 1. 全局错误处理（`src/composables/useErrorBoundary.ts`）

```typescript
import { ref, onErrorCaptured } from 'vue'
import { ElMessage } from 'element-plus'

export function useErrorBoundary() {
  const error = ref<Error | null>(null)
  
  onErrorCaptured((err, instance, info) => {
    error.value = err
    console.error('[ErrorBoundary]', err, info)
    ElMessage.error('组件渲染异常，请刷新页面')
    return false // 阻止向上传播
  })
  
  const reset = () => { error.value = null }
  
  return { error, reset }
}
```

#### 2. App.vue 全局错误捕获

```typescript
// App.vue
import { onErrorCaptured, ref } from 'vue'

const globalError = ref<Error | null>(null)
onErrorCaptured((err) => {
  globalError.value = err
  return false
})
```

#### 3. ErrorFallback 组件（`src/components/ErrorFallback.vue`）

```vue
<template>
  <div class="error-fallback">
    <el-result icon="error" title="页面出错了" :sub-title="error?.message">
      <template #extra>
        <el-button type="primary" @click="$emit('retry')">重试</el-button>
        <el-button @click="router.push('/')">返回首页</el-button>
      </template>
    </el-result>
  </div>
</template>
```

#### 4. 关键页面包装

在 ChapterEditor、ProjectWizard 等重型页面使用 `useErrorBoundary`。

---

## P1-10: Vite 构建优化

### 现状

所有代码默认打包，没有 chunk 分割。

### 方案（`frontend/vite.config.ts`）

```typescript
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          // 框架核心
          'vendor-vue': ['vue', 'vue-router', 'pinia'],
          // Element Plus（按需导入则跳过）
          'vendor-element': ['element-plus'],
          // 编辑器相关
          'vendor-editor': ['vditor', 'marked'],
          // 图表
          'vendor-chart': ['mermaid'],
        }
      }
    },
    // chunk 大小警告阈值
    chunkSizeWarningLimit: 500,
  }
})
```

---

## P1-11: Pinia Store 重构

### 现状

只有一个 `useProjectStore`（20 行），章节/角色/世界观数据全在组件内用 ref 管理，导致：
- 同一项目下切换页面重复请求
- 组件间无法共享数据
- 没有加载状态管理

### 方案

#### 1. `src/stores/project.ts` — 增强

```typescript
export const useProjectStore = defineStore('project', () => {
  // 现有
  const projectName = ref('')
  const projectId = ref<number | null>(null)
  
  // 新增：当前项目的角色/世界观缓存
  const characters = ref<any[]>([])
  const worldbuilding = ref<any[]>([])
  const foreshadowing = ref<any[]>([])
  const charactersLoaded = ref(false)
  
  async function ensureProject(id: number) { ... }
  
  async function loadCharacters(id: number) {
    if (charactersLoaded.value && projectId.value === id) return characters.value
    characters.value = await characterApi.list(id)
    charactersLoaded.value = true
    return characters.value
  }
  
  async function loadWorldbuilding(id: number) { ... }
  async function loadForeshadowing(id: number) { ... }
  
  function clear() {
    projectName.value = ''
    projectId.value = null
    characters.value = []
    worldbuilding.value = []
    foreshadowing.value = []
    charactersLoaded.value = false
  }
})
```

#### 2. `src/stores/editor.ts` — 新建（编辑器状态）

```typescript
export const useEditorStore = defineStore('editor', () => {
  // AI Provider/Model 选择（全局记忆）
  const selectedProvider = ref(localStorage.getItem('ai_provider') || '')
  const selectedModel = ref(localStorage.getItem('ai_model') || '')
  
  // 编辑器偏好
  const showPreview = ref(false)
  const showSidebar = ref(false)
  const autoSaveEnabled = ref(true)
  const autoSaveInterval = ref(30) // 秒
  
  function setProvider(p: string) {
    selectedProvider.value = p
    localStorage.setItem('ai_provider', p)
  }
  
  function setModel(m: string) {
    selectedModel.value = m
    localStorage.setItem('ai_model', m)
  }
})
```

#### 3. 使用方式

```typescript
// ChapterEditor.vue
const projectStore = useProjectStore()
const editorStore = useEditorStore()

// 加载数据（带缓存）
await projectStore.loadCharacters(projectId)
const characters = computed(() => projectStore.characters)
```

---

## 执行计划

| 步骤 | 任务 | 预计耗时 |
|------|------|----------|
| 1 | P0-3: requirements.txt | 5 min |
| 2 | P0-5: httpx 连接池 | 15 min |
| 3 | P0-2: ai.py 拆分 | 30 min |
| 4 | P1-11: Pinia Store 重构 | 20 min |
| 5 | P1-10: Vite 构建优化 | 10 min |
| 6 | P1-8: 前端错误边界 | 15 min |
| 7 | P0-1: ChapterEditor 拆分 | 60 min |
| 8 | 验证：启动前后端，功能回归测试 | 15 min |

**总计约 2.5 小时**

---

## 风险评估

| 风险 | 等级 | 应对 |
|------|------|------|
| ChapterEditor 拆分后功能回归 | 中 | 逐个 composable 提取，每步验证 |
| httpx 连接池超时不匹配 | 低 | 保留 300s 超时，与现状一致 |
| Store 重构导致数据不一致 | 低 | 保留 fallback，加载失败时降级为组件内请求 |
