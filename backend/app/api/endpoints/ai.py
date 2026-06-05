"""AI API"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.core.config import config
from app.schemas import AIGenerateRequest, AIChapterRequest
from app.services import ai_service
from app.core.logger import logger

router = APIRouter()


@router.get("/ai/providers")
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


@router.post("/ai/generate")
async def generate(request: AIGenerateRequest):
    """AI生成"""
    try:
        messages = [{"role": "user", "content": request.prompt}]
        result = await ai_service.generate(
            provider_name=request.provider,
            model_id=request.model,
            messages=messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )
        return {"success": True, "content": result}
    except Exception as e:
        logger.error(f"❌ AI生成失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ai/chat")
async def chat(request: AIGenerateRequest):
    """AI对话"""
    try:
        messages = [{"role": "user", "content": request.prompt}]
        result = await ai_service.generate(
            provider_name=request.provider,
            model_id=request.model,
            messages=messages,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )
        return {"success": True, "content": result}
    except Exception as e:
        logger.error(f"❌ AI对话失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))
