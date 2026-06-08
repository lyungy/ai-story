"""AI API"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import config
from app.core.database import get_db
from app.models import Project, Character, WorldBuilding, Foreshadowing, Chapter, PlotProgress
from app.schemas import AIGenerateRequest, AIChapterRequest, AIChapterGenerateRequest
from app.services import ai_service
from app.services.prompt_assembler import prompt_assembler
from app.core.logger import logger
from pydantic import BaseModel, Field
from typing import Optional
import json
import re

router = APIRouter()


@router.get("/providers")
async def list_providers():
    """获取AI提供商列表"""
    providers = []
    for p in config.llm.providers:
        providers.append({
            "name": p.name,
            "provider": p.provider,
            "models": [{"id": m.id, "name": m.name, "reasoning": m.reasoning} for m in p.models]
        })
    return {
        "default_provider": config.llm.default_provider,
        "default_model": config.llm.default_model,
        "providers": providers
    }


@router.post("/generate")
async def generate(request: AIGenerateRequest):
    """AI生成（简单模式）"""
    try:
        provider = request.provider or config.llm.default_provider
        model = request.model or config.llm.default_model
        messages = [{"role": "user", "content": request.prompt}]
        result = await ai_service.generate(
            provider_name=provider,
            model_id=model,
            messages=messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )
        return {"success": True, "content": result}
    except Exception as e:
        logger.error(f"❌ AI生成失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat")
async def chat(request: AIGenerateRequest):
    """AI对话"""
    try:
        provider = request.provider or config.llm.default_provider
        model = request.model or config.llm.default_model
        messages = [{"role": "user", "content": request.prompt}]
        result = await ai_service.generate(
            provider_name=provider,
            model_id=model,
            messages=messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )
        return {"success": True, "content": result}
    except Exception as e:
        logger.error(f"❌ AI对话失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate-chapter")
async def generate_chapter(request: AIChapterGenerateRequest):
    """
    AI章节生成（完整Prompt组装）
    
    使用模板系统组装完整的上下文，生成高质量章节内容
    """
    try:
        logger.info(f"📝 章节生成请求: project={request.project_id}, chapter={request.chapter_id}")
        
        # 1. 组装Prompt
        prompt_data = await prompt_assembler.assemble_chapter_prompt(
            project_id=request.project_id,
            chapter_id=request.chapter_id,
            user_input=request.user_input or "",
            template_id=request.template_id,
        )
        
        # 2. 如果只是预览，直接返回Prompt
        if request.preview_only:
            return {
                "success": True,
                "prompt": prompt_data,
                "message": "Prompt预览（未调用AI）"
            }
        
        # 3. 调用AI生成
        messages = [
            {"role": "system", "content": prompt_data["system"]},
            {"role": "user", "content": prompt_data["user"]},
        ]
        
        content = await ai_service.generate(
            provider_name=request.provider,
            model_id=request.model,
            messages=messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )
        
        return {
            "success": True,
            "content": content,
            "prompt": prompt_data,
            "message": "生成完成"
        }
        
    except ValueError as e:
        logger.error(f"❌ 参数错误: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"❌ 章节生成失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ==================== AI 智能建议 ====================

class AISuggestRequest(BaseModel):
    """AI智能建议请求"""
    project_id: int = Field(..., description="项目ID")
    suggest_type: str = Field(..., description="建议类型: character / worldbuilding / foreshadowing / plot_progress / volume_summary")
    provider: Optional[str] = Field(None, description="AI提供商，为空用默认")
    model: Optional[str] = Field(None, description="模型ID，为空用默认")
    hint: Optional[str] = Field(None, description="用户补充提示，如'需要一个反派角色'")
    chapter_id: Optional[int] = Field(None, description="章节ID，plot_progress 类型必传")
    chapter_ids: Optional[list[int]] = Field(None, description="章节ID列表，volume_summary 类型必传")
    volume_title: Optional[str] = Field(None, description="用户填写的卷标题，volume_summary 可选")
    preview_only: Optional[bool] = Field(False, description="仅返回组装好的prompt，不调用LLM")


def _extract_json(text: str) -> dict:
    """从AI返回文本中提取JSON"""
    # 尝试直接解析
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # 尝试提取 ```json ... ``` 块
    match = re.search(r'```(?:json)?\s*\n?(\{.*?\})\s*```', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass
    # 尝试提取第一个 { ... }
    match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    raise ValueError(f"AI返回内容无法解析为JSON: {text[:200]}")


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
  "summary": "详细摘要（300-600字），包含：\n1. 本卷主线剧情走向\n2. 关键转折点\n3. 角色成长与关系变化\n4. 伏笔埋设与回收情况\n5. 本卷结尾状态与下卷铺垫"
}}
```

要求：
1. 基于各章的情节进展记录综合分析，不要遗漏重要事件
2. 突出角色弧光和关系变化
3. 汇总伏笔状态（埋设/推进/回收）
4. 结尾状态要为下卷提供明确方向"""


@router.post("/suggest")
async def ai_suggest(request: AISuggestRequest, db: AsyncSession = Depends(get_db)):
    """AI智能建议 - 为角色/世界观/伏笔提供创建建议"""
    # 获取项目信息
    result = await db.execute(select(Project).where(Project.id == request.project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    provider_name = request.provider or config.llm.default_provider
    model_id = request.model or config.llm.default_model

    if not provider_name or not model_id:
        raise HTTPException(status_code=400, detail="未配置AI提供商，请在设置中配置")

    hint_text = f"\n用户要求：{request.hint}" if request.hint else ""

    try:
        if request.suggest_type == "character":
            # 获取已有角色
            chars_result = await db.execute(
                select(Character).where(Character.project_id == request.project_id)
            )
            chars = chars_result.scalars().all()
            existing_chars = "\n".join(
                f"- {c.name}（{c.role_type}，{c.identity or '未知'}）" for c in chars
            ) if chars else "暂无"

            # 获取世界观摘要
            world_result = await db.execute(
                select(WorldBuilding).where(WorldBuilding.project_id == request.project_id)
            )
            world_items = world_result.scalars().all()
            world_summary = "\n".join(
                f"- [{w.category}] {w.title}: {(w.content or '')[:80]}" for w in world_items
            ) if world_items else "暂无"

            prompt = CHARACTER_PROMPT.format(
                project_name=project.name,
                genre=project.genre or '未设置',
                description=project.description or '暂无简介',
                existing_chars=existing_chars,
                world_summary=world_summary,
                hint=hint_text,
            )

        elif request.suggest_type == "worldbuilding":
            world_result = await db.execute(
                select(WorldBuilding).where(WorldBuilding.project_id == request.project_id)
            )
            world_items = world_result.scalars().all()
            existing_world = "\n".join(
                f"- [{w.category}] {w.title}: {(w.content or '')[:100]}" for w in world_items
            ) if world_items else "暂无"

            prompt = WORLDBUILDING_PROMPT.format(
                project_name=project.name,
                genre=project.genre or '未设置',
                description=project.description or '暂无简介',
                existing_world=existing_world,
                hint=hint_text,
            )

        elif request.suggest_type == "foreshadowing":
            # 角色
            chars_result = await db.execute(
                select(Character).where(Character.project_id == request.project_id)
            )
            chars = chars_result.scalars().all()
            existing_chars = "\n".join(
                f"- {c.name}（{c.role_type}，{c.identity or '未知'}）" for c in chars
            ) if chars else "暂无"

            # 世界观
            world_result = await db.execute(
                select(WorldBuilding).where(WorldBuilding.project_id == request.project_id)
            )
            world_items = world_result.scalars().all()
            world_summary = "\n".join(
                f"- [{w.category}] {w.title}" for w in world_items
            ) if world_items else "暂无"

            # 已有伏笔
            fs_result = await db.execute(
                select(Foreshadowing).where(Foreshadowing.project_id == request.project_id)
            )
            fs_items = fs_result.scalars().all()
            existing_fs = "\n".join(
                f"- {f.code}: {f.description}（{f.status}）" for f in fs_items
            ) if fs_items else "暂无"

            prompt = FORESHADOWING_PROMPT.format(
                project_name=project.name,
                genre=project.genre or '未设置',
                description=project.description or '暂无简介',
                existing_chars=existing_chars,
                existing_foreshadowing=existing_fs,
                world_summary=world_summary,
                hint=hint_text,
            )
        elif request.suggest_type == "plot_progress":
            if not request.chapter_id:
                raise HTTPException(status_code=400, detail="plot_progress 类型需要传 chapter_id")

            # 获取章节内容
            ch_result = await db.execute(select(Chapter).where(Chapter.id == request.chapter_id))
            chapter = ch_result.scalar_one_or_none()
            if not chapter:
                raise HTTPException(status_code=404, detail="章节不存在")

            # 角色
            chars_result = await db.execute(
                select(Character).where(Character.project_id == request.project_id)
            )
            chars = chars_result.scalars().all()
            existing_chars = "\n".join(
                f"- {c.name}（{c.role_type}，{c.identity or '未知'}）" for c in chars
            ) if chars else "暂无"

            # 伏笔
            fs_result = await db.execute(
                select(Foreshadowing).where(Foreshadowing.project_id == request.project_id)
            )
            fs_items = fs_result.scalars().all()
            existing_fs = "\n".join(
                f"- {f.code}: {f.description}（{f.status}）" for f in fs_items
            ) if fs_items else "暂无"

            # 截取内容（避免 token 过长）
            content = chapter.content or ""
            if len(content) > 8000:
                content = content[:8000] + "\n\n... (内容已截取前8000字)"

            prompt = PLOT_PROGRESS_PROMPT.format(
                project_name=project.name,
                genre=project.genre or '未设置',
                chapter_number=chapter.chapter_number,
                chapter_title=chapter.title or '未命名',
                word_count=chapter.word_count or len(content),
                chapter_content=content,
                existing_chars=existing_chars,
                existing_foreshadowing=existing_fs,
                hint=hint_text,
            )
        elif request.suggest_type == "volume_summary":
            if not request.chapter_ids:
                raise HTTPException(status_code=400, detail="volume_summary 类型需要传 chapter_ids")

            # 获取章节内容
            ch_result = await db.execute(
                select(Chapter)
                .where(Chapter.project_id == request.project_id)
                .where(Chapter.id.in_(request.chapter_ids))
                .order_by(Chapter.chapter_number)
            )
            chapters = list(ch_result.scalars().all())
            if not chapters:
                raise HTTPException(status_code=404, detail="未找到指定章节")

            # 角色
            chars_result = await db.execute(
                select(Character).where(Character.project_id == request.project_id)
            )
            chars = chars_result.scalars().all()
            existing_chars = "\n".join(
                f"- {c.name}（{c.role_type}，{c.identity or '未知'}）" for c in chars
            ) if chars else "暂无"

            # 获取这些章节的情节进展
            pp_result = await db.execute(
                select(PlotProgress)
                .where(PlotProgress.chapter_id.in_(request.chapter_ids))
            )
            pp_map = {pp.chapter_id: pp for pp in pp_result.scalars().all()}

            # 拼接章节情节进展（优先用情节进展，无则截取正文）
            chapters_text = []
            total_wc = 0
            for ch in chapters:
                total_wc += ch.word_count or len(ch.content or "")
                pp = pp_map.get(ch.id)
                if pp:
                    # 有情节进展记录，用结构化摘要
                    parts = [f"### 第{ch.chapter_number}章 {ch.title or '未命名'}（{ch.word_count or 0}字）"]
                    if pp.core_event:
                        parts.append(f"**核心事件**：{pp.core_event}")
                    if pp.plot_status:
                        parts.append(f"**情节线状态**：{pp.plot_status}")
                    if pp.character_changes:
                        parts.append(f"**角色变化**：{pp.character_changes}")
                    if pp.foreshadowing_ops:
                        parts.append(f"**伏笔操作**：{pp.foreshadowing_ops}")
                    if pp.mood:
                        parts.append(f"**情绪基调**：{pp.mood}")
                    chapters_text.append("\n".join(parts))
                else:
                    # 无情节进展，截取正文摘要
                    content = (ch.content or "")[:2000]
                    if len(ch.content or "") > 2000:
                        content += "\n... (已截取)"
                    chapters_text.append(f"### 第{ch.chapter_number}章 {ch.title or '未命名'}（{ch.word_count or 0}字）\n{content}")

            ch_range = f"第{chapters[0].chapter_number}章-第{chapters[-1].chapter_number}章"

            vol_title_hint = f"\n用户指定的卷标题：{request.volume_title}（请优先使用）" if request.volume_title else ""
            prompt = VOLUME_SUMMARY_PROMPT.format(
                project_name=project.name,
                genre=project.genre or '未设置',
                volume_number=request.hint or '1',
                chapter_range=ch_range,
                total_word_count=total_wc,
                chapters_content="\n\n".join(chapters_text),
                existing_chars=existing_chars,
                hint=f"\n用户要求：{request.hint}" if request.hint else "",
            ) + vol_title_hint
        else:
            raise HTTPException(status_code=400, detail=f"不支持的建议类型: {request.suggest_type}")

        # preview_only 模式：只返回组装好的 prompt，不调用 LLM
        if request.preview_only:
            return {
                "success": True,
                "prompt": {
                    "system": "你是一位专业的小说编辑。请根据提供的信息生成内容。严格按JSON格式返回。",
                    "user": prompt,
                }
            }

        logger.info(f"🤖 AI建议: type={request.suggest_type}, project={project.name}")

        messages = [{"role": "user", "content": prompt}]
        result = await ai_service.generate(
            provider_name=provider_name,
            model_id=model_id,
            messages=messages,
            temperature=0.8,
            max_tokens=2000,
        )

        data = _extract_json(result)
        return {"success": True, "data": data, "raw": result}

    except ValueError as e:
        logger.error(f"❌ AI建议解析失败: {e}")
        raise HTTPException(status_code=500, detail=f"AI返回内容解析失败: {str(e)}")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ AI建议失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/preview-prompt")
async def preview_prompt(request: AIChapterGenerateRequest):
    """
    预览组装后的Prompt（不调用AI）
    
    用于调试和查看Prompt结构
    """
    try:
        prompt_data = await prompt_assembler.assemble_chapter_prompt(
            project_id=request.project_id,
            chapter_id=request.chapter_id,
            user_input=request.user_input or "",
            template_id=request.template_id,
        )
        
        return {
            "success": True,
            "data": prompt_data,
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"❌ Prompt预览失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ==================== SSE 流式生成 ====================
import asyncio
import uuid
from fastapi.responses import StreamingResponse

# 运行中的流式任务 {task_id: asyncio.Task}
_running_tasks: dict[str, asyncio.Task] = {}


class AIStreamRequest(BaseModel):
    """AI流式生成请求"""
    provider: Optional[str] = Field(None, description="AI提供商，为空用默认")
    model: Optional[str] = Field(None, description="模型ID，为空用默认")
    messages: list[dict] = Field(..., description="消息列表 [{role, content}]")
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None


@router.post("/stream")
async def ai_stream(request: AIStreamRequest):
    """SSE 流式生成端点

    返回 text/event-stream，每行格式：
      event: thinking|content|done|error
      data: {...}
    """
    provider_name = request.provider or config.llm.default_provider
    model_id = request.model or config.llm.default_model

    if not provider_name or not model_id:
        raise HTTPException(status_code=400, detail="未配置AI提供商")

    task_id = str(uuid.uuid4())[:8]
    logger.info(f"📡 SSE 流式请求: task={task_id}, provider={provider_name}, model={model_id}")

    async def event_generator():
        try:
            async for event in ai_service.stream(
                provider_name=provider_name,
                model_id=model_id,
                messages=request.messages,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
            ):
                # 检查任务是否被取消
                task = _running_tasks.get(task_id)
                if task and task.cancelled():
                    yield f"event: error\ndata: {json.dumps({'content': '已停止生成'})}\n\n"
                    return

                event_type = event.get("type", "content")
                yield f"event: {event_type}\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"

        except asyncio.CancelledError:
            yield f"event: error\ndata: {json.dumps({'content': '已停止生成'})}\n\n"
        except Exception as e:
            logger.error(f"❌ SSE 流式异常: {e}", exc_info=True)
            yield f"event: error\ndata: {json.dumps({'content': str(e)}, ensure_ascii=False)}\n\n"
        finally:
            _running_tasks.pop(task_id, None)

    # 包装为 Task 以便支持取消
    response = StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Task-Id": task_id,
        }
    )
    return response


@router.post("/stop/{task_id}")
async def stop_stream(task_id: str):
    """停止正在进行的流式生成"""
    task = _running_tasks.get(task_id)
    if task and not task.done():
        task.cancel()
        logger.info(f"⏹ 停止生成: task={task_id}")
        return {"success": True, "message": "已停止生成"}
    return {"success": False, "message": "任务不存在或已完成"}


# ==================== 项目创建向导 AI 建议 ====================

class AIInitSuggestRequest(BaseModel):
    """项目创建向导 AI 建议请求（无需 project_id）"""
    suggest_type: str = Field(..., description="建议类型: worldbuilding / character / outline")
    project_name: str = Field(..., description="小说名称")
    description: str = Field('', description="小说简介")
    genre: str = Field('都市', description="小说类型")
    hint: Optional[str] = Field(None, description="用户补充要求")
    existing_world: Optional[list[dict]] = Field(None, description="已确认的世界观列表")
    existing_characters: Optional[list[dict]] = Field(None, description="已确认的角色列表")
    role_type: Optional[str] = Field('main', description="角色类型: main / supporting")
    target_word_count: Optional[int] = Field(100000, description="目标字数（outline 类型用）")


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


@router.post("/init-suggest")
async def ai_init_suggest(request: AIInitSuggestRequest):
    """项目创建向导 AI 建议（SSE 流式，无需 project_id）"""
    provider_name = config.llm.default_provider
    model_id = config.llm.default_model

    if not provider_name or not model_id:
        raise HTTPException(status_code=400, detail="未配置AI提供商")

    hint_text = f"\n用户要求：{request.hint}" if request.hint else ""

    if request.suggest_type == "worldbuilding":
        prompt = WIZARD_WORLD_PROMPT.format(
            project_name=request.project_name,
            genre=request.genre,
            description=request.description or '暂无简介',
            hint=hint_text,
        )
    elif request.suggest_type == "character":
        # 组装世界观摘要
        if request.existing_world:
            world_summary = "\n".join(
                f"- [{w.get('category', '')}] {w.get('title', '')}: {(w.get('content', ''))[:100]}"
                for w in request.existing_world
            )
        else:
            world_summary = "暂无"

        prompt = WIZARD_CHARACTER_PROMPT.format(
            project_name=request.project_name,
            genre=request.genre,
            description=request.description or '暂无简介',
            world_summary=world_summary,
            role_type=request.role_type or 'main',
            hint=hint_text,
        )
    elif request.suggest_type == "outline":
        # 世界观摘要
        if request.existing_world:
            world_summary = "\n".join(
                f"- [{w.get('category', '')}] {w.get('title', '')}: {(w.get('content', ''))[:150]}"
                for w in request.existing_world
            )
        else:
            world_summary = "暂无"
        # 角色摘要
        if request.existing_characters:
            character_summary = "\n".join(
                f"- {c.get('name', '')}（{c.get('identity', '')}）: {(c.get('profile', ''))[:100]}"
                for c in request.existing_characters if c.get('name')
            )
        else:
            character_summary = "暂无"

        prompt = WIZARD_OUTLINE_PROMPT.format(
            project_name=request.project_name,
            genre=request.genre,
            target_word_count=request.target_word_count or 100000,
            description=request.description or '暂无简介',
            world_summary=world_summary,
            character_summary=character_summary,
            hint=hint_text,
        )
    else:
        raise HTTPException(status_code=400, detail=f"不支持的建议类型: {request.suggest_type}")

    task_id = str(uuid.uuid4())[:8]
    logger.info(f"📡 项目向导 AI 建议: task={task_id}, type={request.suggest_type}, name={request.project_name}")

    messages = [
        {"role": "system", "content": "你是一位专业的小说架构师。请根据提供的信息生成内容。严格按JSON格式返回。"},
        {"role": "user", "content": prompt},
    ]

    async def event_generator():
        try:
            async for event in ai_service.stream(
                provider_name=provider_name,
                model_id=model_id,
                messages=messages,
                temperature=0.8,
                max_tokens=8000 if request.suggest_type == 'outline' else 4000,
            ):
                task = _running_tasks.get(task_id)
                if task and task.cancelled():
                    yield f"event: error\ndata: {json.dumps({'content': '已停止生成'})}\n\n"
                    return
                event_type = event.get("type", "content")
                yield f"event: {event_type}\ndata: {json.dumps(event, ensure_ascii=False)}\n\n"
        except asyncio.CancelledError:
            yield f"event: error\ndata: {json.dumps({'content': '已停止生成'})}\n\n"
        except Exception as e:
            logger.error(f"❌ 向导 AI 建议异常: {e}", exc_info=True)
            yield f"event: error\ndata: {json.dumps({'content': str(e)}, ensure_ascii=False)}\n\n"
        finally:
            _running_tasks.pop(task_id, None)

    response = StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Task-Id": task_id,
        }
    )
    return response
