"""Prompt 模板 - AI 建议/向导使用的系统提示词"""

# ==================== 通用建议模板 ====================

CHARACTER_PROMPT = """你是一位专业的小说角色设计师。请根据以下小说信息，创建一个有深度的角色。

小说信息：
- 书名：{project_name}
- 类型：{genre}
- 简介：{description}

已有角色：
{existing_chars}

已有世界观：
{world_summary}

{hint}

请严格按以下JSON格式返回（不要返回其他内容）：
```json
{{
  "name": "角色名",
  "role_type": "main 或 supporting 或 minor",
  "age": "年龄",
  "identity": "身份/职业",
  "profile": "详细的人物设定（200-400字），包含外貌、性格、背景故事、能力、弱点、口头禅等"
}}
```

要求：
1. 角色名要有中国特色或符合小说风格
2. 身份要与世界观设定一致
3. profile 要有细节，便于AI后续写作引用
4. 不要与已有角色重复"""

WORLDBUILDING_PROMPT = """你是一位专业的小说世界观架构师。请根据以下小说信息，创建一条世界观设定。

小说信息：
- 书名：{project_name}
- 类型：{genre}
- 简介：{description}

已有世界观设定：
{existing_world}

{hint}

请严格按以下JSON格式返回（不要返回其他内容）：
```json
{{
  "category": "分类（basics/rules/society/locations/organizations/items/magic/history/races/other 选一个）",
  "title": "设定标题",
  "content": "详细的设定内容（150-300字），包含具体的规则、描述、数据",
  "is_core": true 或 false
}}
```

要求：
1. 内容要具体、有画面感，不要空泛描述
2. 与已有设定不重复、不矛盾
3. 分类选择要准确
4. 核心规则/关键地点/重要组织标记 is_core=true"""

FORESHADOWING_PROMPT = """你是一位专业的小说伏笔设计师。请根据以下小说信息，设计一条伏笔。

小说信息：
- 书名：{project_name}
- 类型：{genre}
- 简介：{description}

已有角色：
{existing_chars}

已有伏笔：
{existing_foreshadowing}

已有世界观：
{world_summary}

{hint}

请严格按以下JSON格式返回（不要返回其他内容）：
```json
{{
  "code": "伏笔编码（如 F04）",
  "description": "伏笔描述（一句话概括）",
  "foreshadowing_type": "类型（悬念/暗示/铺垫/线索/氛围 选一个）",
  "plot_line": "所属情节线（主线/支线名）",
  "expected_recycle": "预计回收章节和方式",
  "related_characters": "关联角色名，逗号分隔",
  "notes": "写作注意事项（如何埋设、如何呼应）"
}}
```

要求：
1. 编码不要与已有伏笔重复
2. 伏笔要与已有角色和世界观关联
3. 回收方式要具体，便于后续写作时兑现
4. notes 要给出明确的埋设和回收手法"""

PLOT_PROGRESS_PROMPT = """你是一位专业的小说编辑。请阅读以下章节内容，提取情节进展信息。

小说：《{project_name}》 类型：{genre}

章节信息：
- 章节号：第{chapter_number}章
- 标题：{chapter_title}
- 字数：{word_count}字

章节内容：
{chapter_content}

已有角色：
{existing_chars}

已有伏笔：
{existing_foreshadowing}

{hint}

请严格按以下JSON格式返回（不要返回其他内容）：
```json
{{
  "core_event": "本章核心事件（1-3句话概括主要发生了什么）",
  "plot_status": "情节线状态变化（如：主线推进到XX阶段，支线A出现转折）",
  "character_changes": "角色变化（如：林远-觉醒等级提升到函数级；苏晴-暴露卧底身份）",
  "foreshadowing_ops": "伏笔操作（如：F01-线索出现；F02-已回收；新增F05-XXX伏笔）",
  "mood": "本章情绪基调（如：紧张压抑/温暖治愈/热血激昂/悬疑诡异）"
}}
```

要求：
1. core_event 要简洁准确，抓住主线
2. character_changes 只记录有变化的角色
3. foreshadowing_ops 标注埋设/推进/回收状态
4. mood 用2-4个词概括"""

VOLUME_SUMMARY_PROMPT = """你是一位专业的小说编辑。请根据以下各章的情节进展记录，生成一份卷级摘要。

小说：《{project_name}》 类型：{genre}

本卷信息：
- 卷号：第{volume_number}卷
- 章节范围：{chapter_range}
- 总字数：{total_word_count}字

各章节情节进展：
{chapters_content}

已有角色：
{existing_chars}

{hint}

请生成卷级摘要，严格按以下JSON格式返回：
```json
{{
  "title": "卷标题（2-6字概括本卷主题）",
  "summary": "详细摘要（300-600字），包含：\\n1. 本卷主线剧情走向\\n2. 关键转折点\\n3. 角色成长与关系变化\\n4. 伏笔埋设与回收情况\\n5. 本卷结尾状态与下卷铺垫"
}}
```

要求：
1. 基于各章的情节进展记录综合分析，不要遗漏重要事件
2. 突出角色弧光和关系变化
3. 汇总伏笔状态（埋设/推进/回收）
4. 结尾状态要为下卷提供明确方向"""


# ==================== 项目创建向导模板 ====================

WIZARD_WORLD_PROMPT = """你是一位专业的小说世界观架构师。请根据以下小说信息，构建完整的世界观体系。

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
      "content": "详细内容（100-200字），包含具体的规则、描述、数据",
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
1. 根据小说类型和简介，推断需要哪些世界观维度，内容要贴合故事背景
2. basics 和 rules 标记 is_core=true
3. 每条 content 要具体、有画面感，不要空泛描述
4. 至少覆盖 basics / rules / society / locations / items 五个维度
5. 如果小说有特殊体系（修仙/科技/魔法），增加对应维度的条目
6. 每条 title 要简洁有力，content 要有实质性设定"""

WIZARD_CHARACTER_PROMPT = """你是一位专业的小说角色设计师。请根据以下小说信息，创建一个有深度的角色。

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
2. 身份要与世界观设定一致，能融入故事背景
3. profile 要有细节，便于后续写作引用
4. 角色要有鲜明的特点和内在冲突"""

WIZARD_OUTLINE_PROMPT = """你是一位专业的小说大纲设计师。请根据以下小说信息，设计全书章节大纲。

小说信息：
- 书名：{project_name}
- 类型：{genre}
- 目标字数：{target_word_count}字
- 简介：{description}

世界观设定：
{world_summary}

核心角色：
{character_summary}

{hint}

请设计全书章节大纲，严格按以下JSON格式返回（不要返回其他内容）：
```json
{{
  "chapters": [
    {{
      "chapter_number": 1,
      "title": "章节标题",
      "blueprint": "本章剧情概要（100-200字），包含核心事件、角色互动、情节推进"
    }}
  ]
}}
```

要求：
1. 根据目标字数合理规划章节数（每章 3000-5000 字）
2. 第一章要抓人，设置悬念
3. 每章有明确的核心事件和推进点
4. 前后章节情节连贯，有因果关系
5. 伏笔要提前规划埋设和回收章节
6. 结尾要有高潮和余韵"""
