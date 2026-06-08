# AI 小说写作系统 — 测试报告与状态文档

> 最后更新：2026-06-08

## 📊 当前系统状态

### 数据统计

| 项目 | 章节 | 字数 | 角色 | 世界观 | 伏笔 |
|------|------|------|------|--------|------|
| 灭世程序 (id=1) | 2章 | 7,519字 | 6个 | 6项 | 3个 |
| 灭世程序2 (id=2) | 0章 | 0字 | - | - | - |

### 功能模块状态

| 模块 | 前端页面 | 后端API | 状态 |
|------|----------|---------|------|
| 项目管理 | ProjectList / ProjectWizard / ProjectDashboard / ProjectSettings | `/projects` CRUD | ✅ 正常 |
| 章节管理 | ChapterList / ChapterEditor | `/chapters` CRUD + 批量删除 | ✅ 正常 |
| 角色管理 | CharacterList | `/characters` CRUD | ✅ 正常 |
| 世界观管理 | WorldBuilding | `/worldbuilding` CRUD | ✅ 正常 |
| 索引管理 | IndexManagement | `/plot-progress` `/foreshadowing` `/volume-summaries` | ✅ 正常 |
| AI 生成 | ChapterEditor (PromptEditor + StreamOutput) | `/ai/generate` `/ai/stream` `/ai/suggest` | ✅ 正常 |
| 一致性检查 | ConsistencyCheck | `/consistency-check` | ✅ 正常 |
| 导出功能 | ExportProject | `/export` | ✅ 已修复 |
| 模板管理 | TemplateList | `/templates` | ✅ 正常 |
| 数据管理 | - | `/reset` `/full` `/stats` | ✅ 正常 |
| 工作流 | WorkflowDashboard / WorkflowPanel | `/workflow` | ✅ 正常 |

---

## 🐛 已修复 Bug

### 1. 情节进展弹窗章节无法选择 (2026-06-08)

**现象**：索引管理 → 情节进展 → 添加记录 → 弹窗中章节下拉框灰色不可选

**根因**：`@click="openPlotDialog"` 未加括号，Vue 将点击事件对象 PointerEvent 作为第一个参数传入，`editingPlot` 被赋值为事件对象（truthy），导致 `:disabled="!!editingPlot"` 为 true

**修复**：
- `@click="openPlotDialog"` → `@click="openPlotDialog()"`
- `:disabled="!!editingPlot"` → `:disabled="editingPlot !== null"`
- 移除弹窗 `destroy-on-close`，避免 el-select 生命周期异常

**文件**：`frontend/src/views/IndexManagement.vue`

---

### 2. AI 生成内容 JSON 解析失败 (2026-06-08)

**现象**：AI 生成情节进展/伏笔后，点击"插入内容"提示"AI返回格式异常"

**根因**：`handleStreamComplete` 的 JSON 提取正则 `[\s\S]*?` 非贪婪模式在嵌套 JSON 场景下截断内容

**修复**：改为先提取代码块内容，再用 `indexOf('{')` / `lastIndexOf('}')` 定位完整 JSON

**文件**：`frontend/src/views/IndexManagement.vue`

---

### 3. 项目列表统计数据为 0 (2026-06-08)

**现象**：项目列表卡片显示 0章、0万字

**根因**：`ProjectResponse` schema 不含 `chapter_count` 和 `current_word_count` 字段，前端引用了但后端不返回

**修复**：
- schema 新增 `chapter_count: int = 0` 和 `current_word_count: int = 0`
- `list_projects` 接口通过 `func.count` + `func.sum` 批量查询章节统计

**文件**：`backend/app/schemas/__init__.py`、`backend/app/api/endpoints/projects.py`

---

### 4. 导出功能 500 错误 (2026-06-07)

**现象**：点击导出返回 Internal Server Error

**修复**：已修复（老板确认）

---

### 5. 章节编辑器空值访问 (早期)

**现象**：`ChapterEditor.vue` 中 `chapter` 为 null 时白屏

**修复**：添加空值判断

---

## 📐 架构概览

### 技术栈

| 层级 | 技术 | 版本 |
|------|------|------|
| 前端框架 | Vue 3 + TypeScript | ^3.4.0 |
| 构建工具 | Vite | ^5.0.0 |
| UI 组件 | Element Plus | ^2.14.1 |
| 路由 | Vue Router | ^4.2.0 |
| 后端框架 | FastAPI | - |
| ORM | SQLAlchemy (async) | - |
| 数据库 | SQLite | - |
| AI 接口 | OpenAI 兼容 API | - |
| 当前模型 | MiMo v2.5 Pro | - |

### 项目结构

```
ai-story/
├── config.yaml                    # LLM / 服务 / 端口配置
├── start.sh                       # 一键启动脚本（前后端）
├── backend/
│   ├── main.py                    # FastAPI 入口
│   └── app/
│       ├── api/endpoints/         # 11 个 API 模块
│       │   ├── projects.py        # 项目 CRUD（含统计）
│       │   ├── chapters.py        # 章节 CRUD + 批量删除
│       │   ├── characters.py      # 角色 CRUD
│       │   ├── worldbuilding.py   # 世界观 CRUD
│       │   ├── indices.py         # 伏笔 / 情节进展 / 卷级摘要
│       │   ├── ai.py              # AI 生成 / 流式 / 建议 / Prompt 组装
│       │   ├── consistency.py     # 一致性检查
│       │   ├── export.py          # 导出
│       │   ├── templates.py       # 模板管理
│       │   ├── data_manage.py     # 数据清理 / 统计
│       │   └── workflow.py        # 工作流
│       ├── models/                # 5 个数据模型
│       │   ├── project.py
│       │   ├── chapter.py
│       │   ├── character.py
│       │   ├── index.py           # WorldBuilding / PlotProgress / Foreshadowing / VolumeSummary
│       │   └── template.py
│       ├── schemas/__init__.py    # Pydantic 请求/响应 Schema
│       ├── services/
│       │   ├── ai_service.py      # AI 调用（generate / stream）
│       │   └── prompt_assembler.py # Prompt 模板组装
│       └── core/
│           ├── config.py          # YAML 配置加载
│           ├── database.py        # SQLite async 连接
│           └── logger.py          # 日志
├── frontend/
│   └── src/
│       ├── views/                 # 15 个页面
│       ├── components/            # PromptEditor / StreamOutput / VditorEditor / WorkflowPanel
│       ├── api/                   # API 封装 + 类型定义
│       └── router/index.ts        # 15 条路由
├── data/                          # SQLite + 项目数据 + 日志
└── templates/                     # 写作模板
```

### API 端点汇总

| 模块 | 方法 | 路径 | 说明 |
|------|------|------|------|
| 项目 | GET | `/api/projects` | 项目列表（含统计） |
| 项目 | POST | `/api/projects` | 创建项目 |
| 项目 | GET | `/api/projects/{id}` | 项目详情 |
| 项目 | PUT | `/api/projects/{id}` | 更新项目 |
| 项目 | DELETE | `/api/projects/{id}` | 删除项目 |
| 章节 | GET | `/api/projects/{id}/chapters` | 章节列表 |
| 章节 | POST | `/api/projects/{id}/chapters` | 创建章节 |
| 章节 | GET | `/api/chapters/{id}` | 章节详情（含 content） |
| 章节 | PUT | `/api/chapters/{id}` | 更新章节 |
| 章节 | DELETE | `/api/chapters/{id}` | 删除章节 |
| 章节 | POST | `/api/chapters/batch-delete` | 批量删除 |
| 角色 | GET/POST/PUT/DELETE | `/api/projects/{id}/characters` 等 | 角色 CRUD |
| 世界观 | GET/POST/PUT/DELETE | `/api/projects/{id}/worldbuilding` 等 | 世界观 CRUD |
| 伏笔 | GET/POST/PUT/DELETE | `/api/projects/{id}/foreshadowing` 等 | 伏笔 CRUD |
| 情节进展 | GET/POST/PUT/DELETE | `/api/projects/{id}/plot-progress` 等 | 情节进展 CRUD |
| 卷级摘要 | GET/POST/PUT/DELETE | `/api/projects/{id}/volume-summaries` 等 | 卷级摘要 CRUD |
| AI | GET | `/api/ai/providers` | AI 提供商列表 |
| AI | POST | `/api/ai/generate` | AI 生成（非流式） |
| AI | POST | `/api/ai/chat` | AI 对话 |
| AI | POST | `/api/ai/stream` | SSE 流式生成 |
| AI | POST | `/api/ai/stop/{task_id}` | 停止流式生成 |
| AI | POST | `/api/ai/suggest` | AI 智能建议（角色/世界观/伏笔/情节进展/卷级摘要） |
| AI | POST | `/api/ai/generate-chapter` | 章节生成（完整 Prompt 组装） |
| AI | POST | `/api/ai/preview-prompt` | 预览 Prompt |
| 数据 | DELETE | `/api/projects/{id}/reset` | 清空项目数据 |
| 数据 | DELETE | `/api/projects/{id}/full` | 彻底删除项目 |
| 数据 | GET | `/api/projects/{id}/stats` | 项目统计 |
| 其他 | GET | `/api/health` | 健康检查 |

---

## 📝 待优化项

### P1 — 建议优化

| # | 项目 | 说明 |
|---|------|------|
| 1 | 情节进展 API | 支持 chapter_number 参数，避免先查 chapter_id |
| 2 | 章节列表摘要 | ChapterResponse 加 `content_preview`（前100字） |
| 3 | 批量生成 | 批量生成章节 + 进度追踪 |
| 4 | 错误响应标准化 | 统一 `{ error, code, message, details }` 格式 |

### P2 — 锦上添花

| # | 项目 | 说明 |
|---|------|------|
| 1 | 导出增强 | 支持 PDF / EPUB 格式 |
| 2 | WebSocket 进度 | AI 生成实时进度推送 |
| 3 | 断点续写 | 章节中断后继续生成 |
| 4 | 内容缓存 | 避免重复生成相同内容 |

---

## ✅ 成功经验

1. **AI 生成质量好**：MiMo v2.5 Pro 生成的小说内容连贯、有文采，单章 3000-4000 字
2. **Prompt 组装系统完善**：支持角色/世界观/伏笔/情节进展/卷级摘要 5 种类型，自动注入上下文
3. **流式输出体验好**：SSE 流式 + 思考过程展示 + 实时字数统计
4. **数据模型合理**：支持项目→卷→章节→情节进展→伏笔的完整创作链路

---

*报告生成时间: 2026-06-08*
*测试环境: macOS, Python 3.14, MiMo-v2.5-pro*
