"""SSE 流式生成端点"""
import json
import asyncio
import uuid
from typing import Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.services import ai_service
from app.core.config import config
from app.core.logger import logger

router = APIRouter()


# ==================== 请求模型 ====================

class AIStreamRequest(BaseModel):
    """AI流式生成请求"""
    provider: Optional[str] = Field(None, description="AI提供商，为空用默认")
    model: Optional[str] = Field(None, description="模型ID，为空用默认")
    messages: list[dict] = Field(..., description="消息列表 [{role, content}]")
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None


# 运行中的流式任务 {task_id: asyncio.Task}
_running_tasks: dict[str, asyncio.Task] = {}


# ==================== 端点 ====================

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

    response = StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Task-Id": task_id,
        },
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
