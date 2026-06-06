"""AI API"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.core.config import config
from app.schemas import AIGenerateRequest, AIChapterRequest, AIChapterGenerateRequest
from app.services import ai_service
from app.services.prompt_assembler import prompt_assembler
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
    """AI生成（简单模式）"""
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


@router.post("/ai/generate-chapter")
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


@router.post("/ai/preview-prompt")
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
