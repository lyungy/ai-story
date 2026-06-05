# 小说写作系统

AI辅助长篇小说创作管理平台，支持100万字级别长篇小说创作。

## 功能特性

- 📁 **多项目管理**：支持同时管理多个小说项目
- ✍️ **智能写作**：集成多种AI模型，辅助生成章节内容
- 📊 **索引管理**：情节追踪、角色状态、伏笔管理
- 📝 **Markdown支持**：完整的Markdown编辑和预览
- 🎯 **一致性检查**：AI辅助检查故事一致性

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue 3 + Vite + Element Plus |
| 后端 | Python + FastAPI + SQLAlchemy |
| 数据库 | SQLite |
| AI | 兼容OpenAI API |

## 快速开始

### 1. 配置

编辑 `config.yaml`，配置AI提供商：

```yaml
llm:
  providers:
    - name: MiMo
      provider: openai
      api_key: your-api-key
      base_url: https://api.example.com/v1
      models:
        - id: model-id
          name: Model Name
```

### 2. 启动

```bash
# 进入项目目录
cd /Users/agent/Workspace/ai-story

# 启动服务
./start.sh
```

### 3. 访问

- 前端：http://127.0.0.1:5174
- 后端：http://127.0.0.1:8080
- API文档：http://127.0.0.1:8080/docs

### 4. 停止

按 `Ctrl+C` 停止所有服务。

## 项目结构

```
/Users/agent/Workspace/ai-story/
├── config.yaml              # 配置文件
├── start.sh                 # 启动脚本
├── backend/                 # 后端
│   ├── app/
│   │   ├── api/             # API路由
│   │   ├── core/            # 核心模块
│   │   ├── models/          # 数据模型
│   │   ├── schemas/         # 数据验证
│   │   └── services/        # 业务逻辑
│   ├── main.py              # 启动入口
│   └── requirements.txt
├── frontend/                # 前端
│   ├── src/
│   │   ├── api/             # API调用
│   │   ├── components/      # 组件
│   │   ├── views/           # 页面
│   │   └── ...
│   └── package.json
├── data/                    # 数据目录
│   ├── projects/            # 项目数据
│   └── logs/                # 日志
└── templates/               # 写作模板
```

## API接口

### 项目管理
- `GET /api/projects` - 获取项目列表
- `POST /api/projects` - 创建项目
- `GET /api/projects/{id}` - 获取项目详情
- `PUT /api/projects/{id}` - 更新项目
- `DELETE /api/projects/{id}` - 删除项目

### 章节管理
- `GET /api/projects/{id}/chapters` - 获取章节列表
- `POST /api/projects/{id}/chapters` - 创建章节
- `GET /api/chapters/{id}` - 获取章节详情
- `PUT /api/chapters/{id}` - 更新章节
- `DELETE /api/chapters/{id}` - 删除章节

### AI服务
- `GET /api/ai/providers` - 获取AI提供商列表
- `POST /api/ai/generate` - AI生成内容
- `POST /api/ai/chat` - AI对话

## 开发说明

### 后端开发

```bash
cd backend
source venv/bin/activate
python main.py
```

### 前端开发

```bash
cd frontend
npm install
npm run dev
```

## 配置说明

配置文件 `config.yaml` 支持以下配置项：

- `llm` - AI模型配置
- `storage` - 存储配置
- `server` - 后端服务配置
- `client` - 前端服务配置
- `logging` - 日志配置

详见 `config.yaml` 文件注释。
