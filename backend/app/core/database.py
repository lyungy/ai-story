"""数据库模块"""
from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from app.core.config import config
from app.core.logger import logger

# 数据库路径
data_dir = Path(config.storage.data_dir)
if not data_dir.is_absolute():
    from app.core.config import find_project_root
    data_dir = find_project_root() / data_dir
db_path = data_dir / "novel.db"
DATABASE_URL = f"sqlite+aiosqlite:///{db_path}"

# 创建引擎
engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    connect_args={"check_same_thread": False}
)

# 创建会话工厂
async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)


class Base(DeclarativeBase):
    """基础模型类"""
    pass


async def init_db():
    """初始化数据库"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info(f"✅ 数据库就绪: {db_path}")


async def get_db() -> AsyncSession:
    """获取数据库会话"""
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()
