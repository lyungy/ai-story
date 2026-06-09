"""API路由"""
from fastapi import APIRouter

from app.api.endpoints import projects, chapters, ai, ai_stream, characters, worldbuilding, indices, consistency, export, templates, data_manage, workflow, search

api_router = APIRouter()

# 注册子路由
api_router.include_router(projects.router, tags=["项目管理"])
api_router.include_router(chapters.router, tags=["章节管理"])
api_router.include_router(characters.router, tags=["角色管理"])
api_router.include_router(worldbuilding.router, tags=["世界观管理"])
api_router.include_router(indices.router, tags=["索引管理"])
api_router.include_router(consistency.router, tags=["一致性检查"])
api_router.include_router(export.router, tags=["导出功能"])
api_router.include_router(templates.router, tags=["模板管理"])
api_router.include_router(data_manage.router, tags=["数据管理"])
api_router.include_router(workflow.router, tags=["工作流"])
api_router.include_router(ai.router, prefix="/ai", tags=["AI服务"])
api_router.include_router(ai_stream.router, prefix="/ai", tags=["AI流式服务"])
api_router.include_router(search.router, tags=["全局搜索"])


@api_router.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "ok", "service": "小说写作系统"}
