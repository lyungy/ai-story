"""小说写作系统 - 后端主入口"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import config
from app.core.database import init_db
from app.core.logger import logger
from app.api.router import api_router

app = FastAPI(
    title="小说写作系统",
    description="AI辅助小说写作管理系统",
    version="1.0.0"
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        f"http://127.0.0.1:{config.client.port}",
        f"http://localhost:{config.client.port}"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(api_router, prefix="/api")


@app.on_event("startup")
async def startup_event():
    """启动事件"""
    logger.info("=" * 50)
    logger.info("🚀 小说写作系统启动中...")
    logger.info("=" * 50)
    
    # 初始化数据库
    await init_db()
    
    # 显示配置信息
    logger.info(f"🤖 LLM Providers: {len(config.llm.providers)}")
    for provider in config.llm.providers:
        logger.info(f"   - {provider.name}: {len(provider.models)} 个模型")
    
    logger.info("=" * 50)
    logger.info(f"🌐 后端服务: http://127.0.0.1:{config.server.port}")
    logger.info(f"📚 API文档: http://127.0.0.1:{config.server.port}/docs")
    logger.info("=" * 50)


@app.on_event("shutdown")
async def shutdown_event():
    """关闭事件"""
    logger.info("👋 小说写作系统关闭")


@app.get("/")
async def root():
    """根路径"""
    return {
        "name": "小说写作系统",
        "version": "1.0.0",
        "status": "running",
        "port": config.server.port,
        "docs": f"http://127.0.0.1:{config.server.port}/docs"
    }


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=config.server.host,
        port=config.server.port,
        reload=config.server.debug,
        log_level="info"
    )
