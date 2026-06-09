"""AI API - 路由层，业务逻辑委托给 service 模块"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import config
from app.core.database import get_db
from app.schemas import AIGenerateRequest, AIChapterRequest, AIChapterGenerateRequest
from app.services import ai_service
from app.services.prompt_assembler import prompt_assembler
from app.services.ai_suggest import ai_suggest_service
from app.services.prompt_templates import (
    WIZARD_WORLD_PROMPT, WIZARD_CHARACTER_PROMPT, WIZARD_OUTLINE_PROMPT,
)
from app.core.logger import logger
from pydantic import BaseModel, Field
from typing import Optional
import json
import uuid
import asyncio
from fastapi.responses import StreamingResponse
from app.api.endpoints.ai_stream import _running_tasks

router = APIRouter()


# ==================== 基础端点 ====================


@router.get("/providers")
async def list_providers():
    """获取AI提供商列表"""
    providers = []
    for p in config.llm.providers:
        providers.append({
            "name": p.name,
            "provider": p.provider,
            "models": [{"id": m.id, "name": m.name, "reasoning": m.reasoning} for m in p.models],
        })
    return {
        "default_provider": config.llm.default_provider,
        "default_model": config.llm.default_model,
        "providers": providers,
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


# ==================== 章节生成 ====================


@router.post("/generate-chapter")
async def generate_chapter(request: AIChapterGenerateRequest):
    """AI章节生成（完整Prompt组装）"""
    try:
        logger.info(f"📝 章节生成请求: project={request.project_id}, chapter={request.chapter_id}")

        prompt_data = await prompt_assembler.assemble_chapter_prompt(
            project_id=request.project_id,
            chapter_id=request.chapter_id,
            user_input=request.user_input or "",
            template_id=request.template_id,
        )

        if request.preview_only:
            return {"success": True, "prompt": prompt_data, "message": "Prompt预览（未调用AI）"}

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

        return {"success": True, "content": content, "prompt": prompt_data, "message": "生成完成"}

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
    hint: Optional[str] = Field(None, description="用户补充提示")
    chapter_id: Optional[int] = Field(None, description="章节ID，plot_progress 类型必传")
    chapter_ids: Optional[list[int]] = Field(None, description="章节ID列表，volume_summary 类型必传")
    volume_title: Optional[str] = Field(None, description="卷标题，volume_summary 可选")
    preview_only: Optional[bool] = Field(False, description="仅返回prompt，不调用LLM")


@router.post("/suggest")
async def ai_suggest(request: AISuggestRequest, db: AsyncSession = Depends(get_db)):
    """AI智能建议"""
    try:
        return await ai_suggest_service.suggest(request, db)
    except ValueError as e:
        logger.error(f"❌ AI建议解析失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        logger.error(f"❌ AI建议失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/preview-prompt")
async def preview_prompt(request: AIChapterGenerateRequest):
    """预览组装后的Prompt（不调用AI）"""
    try:
        prompt_data = await prompt_assembler.assemble_chapter_prompt(
            project_id=request.project_id,
            chapter_id=request.chapter_id,
            user_input=request.user_input or "",
            template_id=request.template_id,
        )
        return {"success": True, "data": prompt_data}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"❌ Prompt预览失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 项目创建向导 AI 建议（SSE 流式） ====================


class AIInitSuggestRequest(BaseModel):
    """项目创建向导 AI 建议请求（无需 project_id）"""
    suggest_type: str = Field(..., description="建议类型: worldbuilding / character / outline")
    project_name: str = Field(..., description="小说名称")
    description: str = Field("", description="小说简介")
    genre: str = Field("都市", description="小说类型")
    hint: Optional[str] = Field(None, description="用户补充要求")
    existing_world: Optional[list[dict]] = Field(None, description="已确认的世界观列表")
    existing_characters: Optional[list[dict]] = Field(None, description="已确认的角色列表")
    role_type: Optional[str] = Field("main", description="角色类型: main / supporting")
    target_word_count: Optional[int] = Field(100000, description="目标字数（outline 类型用）")


@router.post("/init-suggest")
async def ai_init_suggest(request: AIInitSuggestRequest):
    """项目创建向导 AI 建议（SSE 流式，无需 project_id）"""
    provider_name = config.llm.default_provider
    model_id = config.llm.default_model

    if not provider_name or not model_id:
        raise HTTPException(status_code=400, detail="未配置AI提供商")

    hint_text = f"\n用户要求：{request.hint}" if request.hint else ""

    # 根据类型组装 prompt
    if request.suggest_type == "worldbuilding":
        prompt = WIZARD_WORLD_PROMPT.format(
            project_name=request.project_name,
            genre=request.genre,
            description=request.description or "暂无简介",
            hint=hint_text,
        )
    elif request.suggest_type == "character":
        world_summary = _format_wizard_world(request.existing_world)
        prompt = WIZARD_CHARACTER_PROMPT.format(
            project_name=request.project_name,
            genre=request.genre,
            description=request.description or "暂无简介",
            world_summary=world_summary,
            role_type=request.role_type or "main",
            hint=hint_text,
        )
    elif request.suggest_type == "outline":
        world_summary = _format_wizard_world(request.existing_world)
        character_summary = _format_wizard_chars(request.existing_characters)
        prompt = WIZARD_OUTLINE_PROMPT.format(
            project_name=request.project_name,
            genre=request.genre,
            target_word_count=request.target_word_count or 100000,
            description=request.description or "暂无简介",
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
                max_tokens=8000 if request.suggest_type == "outline" else 4000,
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

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Task-Id": task_id},
    )


# ==================== 内部工具 ====================

# _running_tasks 已在顶部从 ai_stream 导入


def _format_wizard_world(existing_world: Optional[list[dict]]) -> str:
    if not existing_world:
        return "暂无"
    return "\n".join(
        f"- [{w.get('category', '')}] {w.get('title', '')}: {(w.get('content', ''))[:100]}"
        for w in existing_world
    )


def _format_wizard_chars(existing_characters: Optional[list[dict]]) -> str:
    if not existing_characters:
        return "暂无"
    return "\n".join(
        f"- {c.get('name', '')}（{c.get('identity', '')}）: {(c.get('profile', ''))[:100]}"
        for c in existing_characters
        if c.get("name")
    )
