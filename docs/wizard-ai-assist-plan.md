# 项目创建向导 AI 辅助优化 — 技术方案

> 2026-06-08 | 状态：待老板确认

---

## 一、需求概述

在项目创建向导中，用户填写「小说名称 + 简介 + 类型」后，AI 根据这些信息逐步引导生成世界观设定和核心角色，用户审核调整后一键创建项目。

**核心要求**：
1. AI 生成过程使用 SSE 流式输出，与现有 PromptEditor + StreamOutput 保持一致
2. 世界观需要生成多条（基础设定、核心规则、社会结构、地点、物品等），尽可能全面
3. 每步提供 Prompt hint 输入框，用户可追加额外要求

---

## 二、新流程设计

```
Step 1: 基础信息（手动填写名称/简介/类型/作者/目标字数）
   │  用户点「下一步」
   ▼
Step 2: 世界观设定
   │  自动组装 prompt → SSE 流式生成 → 返回 JSON 数组
   │  前端解析后预填多条世界观卡片
   │  用户可编辑/删除/重新生成/手动添加
   │  用户确认后点「下一步」
   ▼
Step 3: 核心角色
   │  自动组装 prompt（含 Step1 基础信息 + Step2 已确认世界观）
   │  SSE 流式生成 → 返回 JSON
   │  前端解析后预填主角信息
   │  用户可编辑/重新生成
   │  可选：点「+ AI 添加女主/反派」触发额外角色生成
   │  用户确认后点「下一步」
   ▼
Step 4: 确认创建
   │  展示完整摘要
   │  点「创建项目」→ 批量写入（项目 + 世界观 + 角色）
   ▼
   跳转项目详情页
```

---

## 三、后端改动

### 3.1 新增 API：项目初始化建议

**端点**：`POST /api/ai/init-suggest`

**与现有 `/ai/suggest` 的区别**：
- 现有 suggest 需要 `project_id`（项目已存在），用于给已有项目补充内容
- 新接口不需要 `project_id`，直接接收小说基础信息，用于项目创建前的引导
- 世界观生成返回**数组**（多条），而非单条

**请求体**：
```python
class AIInitSuggestRequest(BaseModel):
    suggest_type: str           # "worldbuilding" | "character"
    project_name: str           # 小说名称
    description: str            # 小说简介
    genre: str                  # 小说类型
    hint: Optional[str]         # 用户补充要求
    # character 类型专属
    existing_world: Optional[list[dict]]  # Step2 已确认的世界观列表
    role_type: Optional[str]    # "main" | "supporting"，默认 "main"
```

**响应**：SSE 流式，复用 `/ai/stream` 格式

**Prompt 设计**：

#### 世界观 Prompt（多条生成）

```
你是一位专业的小说世界观架构师。请根据以下小说信息，构建完整的世界观体系。

小说信息：
- 书名：{project_name}
- 类型：{genre}
- 简介：{description}

{hint}

请构建尽可能全面的世界观，严格按以下JSON格式返回（不要返回其他内容）：
```json
{{
  "world_items": [
    {{
      "category": "basics",
      "title": "基础设定标题",
      "content": "详细内容（100-200字）",
      "is_core": true
    }},
    {{
      "category": "rules",
      "title": "核心规则标题",
      "content": "详细内容",
      "is_core": true
    }},
    {{
      "category": "society",
      "title": "社会结构标题",
      "content": "详细内容",
      "is_core": false
    }},
    {{
      "category": "locations",
      "title": "关键地点标题",
      "content": "详细内容",
      "is_core": false
    }},
    {{
      "category": "items",
      "title": "重要物品标题",
      "content": "详细内容",
      "is_core": false
    }}
  ]
}}
```

要求：
1. 根据小说类型和简介，推断需要哪些世界观维度
2. basics 和 rules 标记 is_core=true
3. 每条 content 要具体、有画面感，不要空泛描述
4. 至少覆盖 basics / rules / society / locations / items 五个维度
5. 如果小说有特殊体系（修仙/科技/魔法），增加对应维度
```

#### 角色 Prompt

```
你是一位专业的小说角色设计师。请根据以下小说信息，创建一个有深度的角色。

小说信息：
- 书名：{project_name}
- 类型：{genre}
- 简介：{description}

已确认的世界观设定：
{world_summary}

{hint}

请严格按以下JSON格式返回（不要返回其他内容）：
```json
{{
  "name": "角色名",
  "role_type": "{role_type}",
  "age": "年龄",
  "identity": "身份/职业",
  "profile": "详细的人物设定（200-400字），包含外貌、性格、背景故事、能力、弱点、口头禅等"
}}
```

要求：
1. 角色名要符合小说风格和世界观
2. 身份要与世界观设定一致
3. profile 要有细节，便于后续写作引用
```

### 3.2 实现位置

在 `backend/app/api/endpoints/ai.py` 中新增：
- `AIInitSuggestRequest` 请求模型
- `WIZARD_WORLD_PROMPT` 常量
- `WIZARD_CHARACTER_PROMPT` 常量
- `POST /api/ai/init-suggest` 端点（SSE 流式）

---

## 四、前端改动

### 4.1 复用组件

现有组件直接复用：
- `PromptEditor.vue` — Prompt 编辑弹窗
- `StreamOutput.vue` — SSE 流式输出展示弹窗

### 4.2 ProjectWizard.vue 改造

**Step 1（基础信息）**：
- 不变，但增加 hint 输入框：「对 AI 的补充要求（可选）」

**Step 2（世界观设定）**：
- 进入时自动触发 AI 流式生成
- 复用 StreamOutput 展示生成过程
- 生成完成后解析 JSON，渲染为多条世界观卡片
- 每条卡片可编辑（category / title / content / is_core）
- 操作按钮：🔄 重新生成 | ✏️ 手动添加 | 🗑️ 删除

**Step 3（核心角色）**：
- 进入时自动触发 AI 流式生成主角
- 生成完成后预填主角表单
- 可选：「+ AI 添加女主」「+ AI 添加反派」按钮
- 每个角色可编辑/重新生成

**Step 4（确认创建）**：
- 展示完整摘要：基础信息 + 世界观条数 + 角色列表
- 点「创建项目」批量写入

### 4.3 数据流

```
Step 1 填写完成
    ↓
组装 prompt（名称 + 简介 + 类型 + hint）
    ↓
POST /api/ai/init-suggest (SSE)
    ↓
StreamOutput 展示
    ↓
解析 JSON → 预填 Step 2 表单
    ↓
用户审核/修改 → 确认
    ↓
组装 prompt（名称 + 简介 + 类型 + 已确认世界观 + hint）
    ↓
POST /api/ai/init-suggest (SSE)
    ↓
StreamOutput 展示
    ↓
解析 JSON → 预填 Step 3 表单
    ↓
用户审核/修改 → 确认
    ↓
Step 4 确认 → 批量创建
```

---

## 五、API 新增汇总

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/ai/init-suggest` | 项目创建向导 AI 建议（SSE 流式） |

请求参数：`suggest_type` / `project_name` / `description` / `genre` / `hint` / `existing_world` / `role_type`

响应：SSE 流式，事件格式与 `/ai/stream` 一致

---

## 六、文件改动清单

| 文件 | 改动 |
|------|------|
| `backend/app/api/endpoints/ai.py` | 新增 `AIInitSuggestRequest` + `WIZARD_WORLD_PROMPT` + `WIZARD_CHARACTER_PROMPT` + `POST /init-suggest` 端点 |
| `frontend/src/api/index.ts` | 新增 `initSuggestApi` 封装 |
| `frontend/src/views/ProjectWizard.vue` | 重写 Step 2/3 为 AI 辅助模式，复用 PromptEditor + StreamOutput |

---

## 七、风险点

| 风险 | 应对 |
|------|------|
| AI 返回的 JSON 格式不规范 | 复用已有的 JSON 提取逻辑（代码块 → 首尾花括号） |
| 世界观生成条数不确定 | prompt 明确要求数组格式，前端按数组解析 |
| 流式中断 | StreamOutput 已有 stop 功能，中断后可重新生成 |
| 创建时部分世界观/角色写入失败 | 逐条写入 + 错误提示，不回滚已成功的 |
