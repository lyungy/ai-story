# 🖋️ AI 小说写作系统

> AI 辅助长篇小说创作管理平台，支持百万字级长篇小说创作

一个面向网文作者的智能写作工具，集成 AI 辅助生成、多小说管理、索引追踪、一致性检查等功能，帮助作者高效完成长篇小说创作。

## ✨ 功能特性

### 📁 小说管理
- 多小说并行管理，支持独立配置
- 5 步创建向导（基本信息 → 世界观 → 角色 → 章节大纲 → 完成）
- AI 辅助向导：世界观/角色/大纲一键 AI 生成
- 小说导入/导出（JSON 备份）
- **续写入口**：首页显示每部小说最后编辑的章节，一键跳转继续写作

### ✍️ 章节写作
- Vditor Markdown 编辑器（所见即所得 + 即时渲染 + 分屏预览）
- Markdown 预览正确渲染（标题/引用/代码块/列表/粗体/斜体/分隔线）
- 章节状态管理（草稿 → 写作中 → 已完成）
- 按卷分组管理
- **自动保存**（30s debounce）+ Ctrl+S 手动保存
- 离开页面提醒，防止内容丢失
- **本章大纲面板**：侧边栏常驻显示/编辑本章大纲（blueprint）
- **参考面板**：编辑时显示上一章结尾
- **选中文本 AI 操作**：选中文字后弹出工具栏，支持改写/扩写/缩写/对话化
  - SSE 流式生成，实时查看 AI 写作过程
  - 生成后弹出预览弹窗，可编辑结果再确认替换
- **角色详情抽屉**：侧边栏角色卡片点击展开完整档案（Markdown 渲染）
- **伏笔联动**：自动筛选与当前章相关的伏笔（本章应埋/应回收），支持「全部」切换
- **创作笔记**：AI 生成时自动分离正文和创作笔记，笔记存入专属字段，侧边栏可编辑

### 🤖 AI 辅助
- 流式生成（SSE），实时显示生成过程
- 上下文感知：自动携带世界观/角色/大纲/伏笔/上一章结尾等上下文
- 章节内容生成（基于大纲和前文）
- 世界观/角色/大纲 AI 生成
- 5 种智能建议：情节发展/角色对话/场景描写/伏笔回收/情节转折
- 选中文本局部 AI 操作（4 种模式，流式 + 预览确认）
- 支持多 Provider 切换（OpenAI 兼容 API）
- AI 生成的创作笔记自动与正文分离，存入笔记字段

### 📊 索引管理
- **角色管理**：主角/配角/次要角色分类，完整档案（年龄/身份/性格/背景）
- **世界观管理**：力量体系/规则/地点/物品/组织，核心要素标记
- **伏笔追踪**：埋设章节/计划回收章节/状态追踪
- **情节进展**：按章记录剧情推进和涉及角色
- **卷级摘要**：每卷故事线概要

### 🔍 一致性检查
- AI 辅助检查故事逻辑一致性
- 角色行为合理性验证
- 世界观规则遵守检查

### 📈 写作统计
- 总字数/总章节/已完成/连续写作天数
- 今日字数 + 每日目标进度条
- 30 天字数趋势图
- 写作成就系统（累计字数/章节数/连续天数）

### 🗺️ 小说地图
- **卷章结构图**：按卷分组，章节状态着色，点击跳转编辑
- **角色图谱**：按角色类型分组，直观展示角色体系
- **伏笔线索图**：按状态分组（待回收/已回收/已放弃）
- **世界观要素图**：思维导图展示设定体系
- 支持缩放（Ctrl+滚轮 / 工具栏按钮）

### 📤 导出
- TXT / Markdown / JSON 格式导出
- 网文平台格式导出（起点/番茄/晋江适配）

### 🔎 全局搜索
- 跨小说全文搜索（章节内容/角色/世界观/伏笔），SQL LIKE 查询
- Ctrl+K / Cmd+K 快捷键唤起
- 搜索结果带小说名，点击直达

### 🧩 其他
- 全局面包屑导航
- 写作模板管理
- 数据清理工具

## 🛠️ 技术栈

| 层级 | 技术 |
|------|------|
| **前端** | Vue 3 + TypeScript + Vite 5 + Element Plus + Pinia |
| **编辑器** | Vditor（Markdown 所见即所得编辑器）|
| **图表** | Mermaid.js（小说地图可视化）|
| **Markdown 渲染** | marked（预览/角色档案渲染）|
| **后端** | Python 3.10+ + FastAPI + SQLAlchemy 2.0（异步）|
| **数据库** | SQLite（aiosqlite）|
| **AI** | 兼容 OpenAI API（支持任意 Provider）|

## 🚀 快速开始

### 环境要求

- **Python** 3.10+
- **Node.js** 18+
- **npm** 8+

### 1. 克隆项目

```bash
git clone https://github.com/your-username/ai-story.git
cd ai-story
```

### 2. 配置

复制配置模板并填写 AI API Key：

```bash
cp config.yaml.example config.yaml
```

编辑 `config.yaml`，配置 AI 提供商：

```yaml
llm:
  default_provider: MiMo
  default_model: mimo-v2.5-pro
  providers:
    - name: MiMo
      provider: openai
      api_key: your-api-key-here    # 替换为你的 API Key
      base_url: https://api.example.com/v1
      models:
        - id: mimo-v2.5-pro
          name: MiMo v2.5 Pro
          reasoning: true
```

> **说明**：`provider` 和 `model` 参数在所有 AI 接口中均可选，为空时自动使用 `default_provider` 和 `default_model`。

### 3. 启动

```bash
chmod +x start.sh
./start.sh
```

启动脚本会自动：
- 创建 Python 虚拟环境
- 安装后端依赖
- 安装前端依赖
- 启动前后端服务

### 4. 访问

| 服务 | 地址 |
|------|------|
| **前端** | http://127.0.0.1:5174 |
| **后端 API** | http://127.0.0.1:8080 |
| **API 文档** | http://127.0.0.1:8080/docs |

### 5. 停止

按 `Ctrl+C` 停止所有服务。

## ⚙️ 配置说明

`config.yaml` 完整配置项：

```yaml
# LLM 配置
llm:
  thinking_level: medium    # 推理等级: off | minimal | low | medium | high | xhigh
  temperature: 0.7          # 生成温度
  default_provider: MiMo    # 默认 Provider 名称
  default_model: mimo-v2.5-pro  # 默认模型 ID
  providers:
    - name: MiMo            # Provider 名称
      provider: openai      # API 类型（openai 兼容）
      api_key: sk-xxx       # API Key
      base_url: https://api.example.com/v1
      models:
        - id: model-id
          name: Model Name
          reasoning: true           # 是否支持推理
          input: ["text"]           # 输入类型: text / image
          contextWindow: 128000     # 上下文窗口大小
          maxTokens: 4096           # 最大输出 token

# 存储配置
storage:
  data_dir: ./data    # 数据存储目录（小说/模板/日志）

# 服务器配置
server:
  host: 127.0.0.1     # 监听地址
  port: 8080          # 后端端口
  debug: true         # 调试模式（热重载）

# 客户端配置
client:
  port: 5174          # 前端端口

# 日志配置
logging:
  level: INFO         # 日志级别: DEBUG | INFO | WARNING | ERROR
```

## 📂 项目结构

```
ai-story/
├── config.yaml.example     # 配置模板
├── config.yaml             # 实际配置（git 忽略）
├── start.sh                # 一键启动脚本
├── README.md
│
├── backend/                # 后端服务
│   ├── main.py             # FastAPI 入口
│   ├── requirements.txt    # Python 依赖
│   ├── init_templates.py   # 模板初始化脚本
│   └── app/
│       ├── api/
│       │   ├── router.py           # 路由注册
│       │   └── endpoints/
│       │       ├── projects.py     # 小说 CRUD + 统计
│       │       ├── chapters.py     # 章节 CRUD
│       │       ├── characters.py   # 角色 CRUD
│       │       ├── worldbuilding.py # 世界观 CRUD
│       │       ├── indices.py      # 索引管理（伏笔/情节/卷摘要）
│       │       ├── ai.py           # AI 生成/建议/流式
│       │       ├── search.py       # 全局搜索（SQL LIKE）
│       │       ├── consistency.py  # 一致性检查
│       │       ├── export.py       # 导出（TXT/MD/JSON/网文平台）
│       │       ├── templates.py    # 模板管理
│       │       ├── workflow.py     # 工作流
│       │       └── data_manage.py  # 数据清理 + 项目统计
│       ├── core/
│       │   ├── config.py   # 配置加载
│       │   ├── database.py # 数据库初始化
│       │   └── logger.py   # 日志配置
│       ├── models/         # SQLAlchemy 模型
│       │   ├── project.py
│       │   ├── chapter.py
│       │   ├── character.py
│       │   ├── index.py    # 伏笔/情节/卷摘要
│       │   └── template.py
│       ├── schemas/        # Pydantic Schema
│       └── services/
│           ├── ai_service.py       # AI 调用封装
│           └── prompt_assembler.py # Prompt 组装（上下文感知）
│
├── frontend/               # 前端应用
│   ├── package.json
│   ├── vite.config.ts
│   └── src/
│       ├── api/            # API 调用封装
│       │   ├── client.ts   # Axios 实例
│       │   ├── index.ts    # API 方法 + SSE 流式
│       │   └── types.ts    # TypeScript 类型定义
│       ├── components/
│       │   ├── ai/
│       │   │   ├── PromptEditor.vue    # Prompt 编辑器
│       │   │   └── StreamOutput.vue    # 流式输出组件
│       │   ├── editor/
│       │   │   └── VditorEditor.vue    # Markdown 编辑器
│       │   ├── GlobalSearch.vue        # 全局搜索（Ctrl+K）
│       │   ├── PageBreadcrumb.vue      # 面包屑
│       │   └── WorkflowPanel.vue       # 工作流面板
│       ├── layouts/
│       │   └── DefaultLayout.vue       # 默认布局（侧边栏+面包屑）
│       ├── router/
│       │   └── index.ts                # 路由配置
│       ├── stores/
│       │   └── project.ts              # Pinia Store
│       └── views/
│           ├── Home.vue                # 首页（续写入口）
│           ├── ProjectList.vue         # 小说列表
│           ├── ProjectWizard.vue       # 创建向导（5步+AI辅助）
│           ├── ProjectDashboard.vue    # 小说工作台
│           ├── ChapterList.vue         # 章节列表（搜索/筛选/排序）
│           ├── ChapterEditor.vue       # 章节编辑器（核心）
│           ├── CharacterList.vue       # 角色管理
│           ├── WorldBuilding.vue       # 世界观管理
│           ├── IndexManagement.vue     # 索引管理（伏笔/情节/卷摘要）
│           ├── ConsistencyCheck.vue    # 一致性检查
│           ├── WritingStats.vue        # 写作统计 + 成就
│           ├── NovelMap.vue            # 小说地图（Mermaid）
│           ├── ExportProject.vue       # 导出
│           ├── TemplateList.vue        # 模板管理
│           ├── WorkflowDashboard.vue   # 工作流
│           ├── ProjectSettings.vue     # 小说设置
│           └── Settings.vue            # 系统设置
│
└── data/                   # 数据目录（git 忽略）
    ├── projects/           # 小说数据
    ├── templates/          # 写作模板
    └── logs/               # 日志
```

## 📡 API 接口

| 模块 | 端点 | 说明 |
|------|------|------|
| **小说** | `GET /api/projects` | 小说列表（含最后编辑章节） |
| | `POST /api/projects` | 创建小说 |
| | `GET/PUT/DELETE /api/projects/{id}` | 小说详情/更新/删除 |
| | `GET /api/projects/{id}/stats` | 小说统计 |
| | `GET /api/projects/{id}/writing-stats` | 写作统计 |
| **章节** | `GET/POST /api/projects/{id}/chapters` | 章节列表/创建 |
| | `GET/PUT/DELETE /api/chapters/{id}` | 章节详情/更新/删除 |
| | `POST /api/chapters/batch-delete` | 批量删除 |
| **角色** | `GET/POST /api/projects/{id}/characters` | 角色列表/创建 |
| | `PUT/DELETE /api/characters/{id}` | 角色更新/删除 |
| **世界观** | `GET/POST /api/projects/{id}/worldbuilding` | 世界观列表/创建 |
| | `PUT/DELETE /api/worldbuilding/{id}` | 世界观更新/删除 |
| **索引** | `GET/POST /api/projects/{id}/foreshadowing` | 伏笔列表/创建 |
| | `GET/POST /api/projects/{id}/plot-progress` | 情节进展 |
| | `GET/POST /api/projects/{id}/volume-summaries` | 卷级摘要 |
| **AI** | `POST /api/ai/generate` | AI 生成内容 |
| | `POST /api/ai/stream` | AI 流式生成（SSE） |
| | `POST /api/ai/suggest` | AI 智能建议（SSE） |
| | `POST /api/ai/init-suggest` | 创建向导 AI 辅助（SSE） |
| | `GET /api/ai/providers` | 获取 Provider 列表 |
| **搜索** | `GET /api/search?q=xxx` | 全局全文搜索 |
| **导出** | `GET /api/projects/{id}/export` | 导出小说 |
| **模板** | `GET/POST /api/templates` | 模板管理 |
| **一致性** | `POST /api/projects/{id}/consistency-check` | 一致性检查 |

> 所有 AI 接口的 `provider`/`model` 参数均可选，为空时使用配置文件默认值。

完整 API 文档：启动后访问 http://127.0.0.1:8080/docs

## ⌨️ 快捷键

| 快捷键 | 功能 |
|--------|------|
| `Ctrl+S` / `Cmd+S` | 保存章节 |
| `Ctrl+K` / `Cmd+K` | 全局搜索 |
| `Ctrl+滚轮` | 小说地图缩放 |

## 🔧 开发指南

### 后端开发

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

### 前端开发

```bash
cd frontend
npm install
npm run dev
```

### 构建生产版本

```bash
cd frontend
npm run build
```

## 📄 License

MIT

## 🙏 致谢

- [Vue 3](https://vuejs.org/) - 渐进式 JavaScript 框架
- [FastAPI](https://fastapi.tiangolo.com/) - 高性能 Python Web 框架
- [Element Plus](https://element-plus.org/) - Vue 3 UI 组件库
- [Vditor](https://github.com/Vanessa219/vditor) - 浏览器端 Markdown 编辑器
- [Mermaid](https://mermaid.js.org/) - JavaScript 图表工具
- [marked](https://marked.js.org/) - Markdown 解析器
- [SQLAlchemy](https://www.sqlalchemy.org/) - Python ORM
