"""世界观API"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models import WorldBuilding, Project
from app.core.logger import logger
from pydantic import BaseModel
from typing import Optional


class WorldBuildingCreate(BaseModel):
    category: str
    title: str
    content: Optional[str] = None
    is_core: bool = False


class WorldBuildingUpdate(BaseModel):
    category: Optional[str] = None
    title: Optional[str] = None
    content: Optional[str] = None
    is_core: Optional[bool] = None


class WorldBuildingResponse(BaseModel):
    id: int
    project_id: int
    category: str
    title: str
    content: Optional[str] = None
    is_core: bool
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True


router = APIRouter()


@router.get("/projects/{project_id}/worldbuilding", response_model=list[WorldBuildingResponse])
async def list_worldbuilding(
    project_id: int,
    category: str = None,
    db: AsyncSession = Depends(get_db)
):
    """获取世界观列表"""
    # 检查项目是否存在
    result = await db.execute(select(Project).where(Project.id == project_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="项目不存在")
    
    query = select(WorldBuilding).where(WorldBuilding.project_id == project_id)
    if category:
        query = query.where(WorldBuilding.category == category)
    query = query.order_by(WorldBuilding.category, WorldBuilding.title)
    
    result = await db.execute(query)
    items = result.scalars().all()
    
    # 转换为响应格式
    return [
        WorldBuildingResponse(
            id=item.id,
            project_id=item.project_id,
            category=item.category,
            title=item.title,
            content=item.content,
            is_core=item.is_core,
            created_at=item.created_at.isoformat() if item.created_at else None,
            updated_at=item.updated_at.isoformat() if item.updated_at else None,
        )
        for item in items
    ]


@router.post("/projects/{project_id}/worldbuilding", response_model=WorldBuildingResponse)
async def create_worldbuilding(
    project_id: int,
    data: WorldBuildingCreate,
    db: AsyncSession = Depends(get_db)
):
    """创建世界观"""
    # 检查项目是否存在
    result = await db.execute(select(Project).where(Project.id == project_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="项目不存在")
    
    world = WorldBuilding(
        project_id=project_id,
        category=data.category,
        title=data.title,
        content=data.content,
        is_core=data.is_core,
    )
    db.add(world)
    await db.commit()
    await db.refresh(world)
    logger.info(f"✅ 创建世界观: {world.title} ({world.category})")
    
    return WorldBuildingResponse(
        id=world.id,
        project_id=world.project_id,
        category=world.category,
        title=world.title,
        content=world.content,
        is_core=world.is_core,
        created_at=world.created_at.isoformat() if world.created_at else None,
        updated_at=world.updated_at.isoformat() if world.updated_at else None,
    )


@router.get("/worldbuilding/{world_id}", response_model=WorldBuildingResponse)
async def get_worldbuilding(world_id: int, db: AsyncSession = Depends(get_db)):
    """获取世界观详情"""
    result = await db.execute(select(WorldBuilding).where(WorldBuilding.id == world_id))
    world = result.scalar_one_or_none()
    if not world:
        raise HTTPException(status_code=404, detail="世界观不存在")
    
    return WorldBuildingResponse(
        id=world.id,
        project_id=world.project_id,
        category=world.category,
        title=world.title,
        content=world.content,
        is_core=world.is_core,
        created_at=world.created_at.isoformat() if world.created_at else None,
        updated_at=world.updated_at.isoformat() if world.updated_at else None,
    )


@router.put("/worldbuilding/{world_id}", response_model=WorldBuildingResponse)
async def update_worldbuilding(
    world_id: int,
    data: WorldBuildingUpdate,
    db: AsyncSession = Depends(get_db)
):
    """更新世界观"""
    result = await db.execute(select(WorldBuilding).where(WorldBuilding.id == world_id))
    world = result.scalar_one_or_none()
    if not world:
        raise HTTPException(status_code=404, detail="世界观不存在")
    
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(world, key, value)
    
    await db.commit()
    await db.refresh(world)
    logger.info(f"✅ 更新世界观: {world.title}")
    
    return WorldBuildingResponse(
        id=world.id,
        project_id=world.project_id,
        category=world.category,
        title=world.title,
        content=world.content,
        is_core=world.is_core,
        created_at=world.created_at.isoformat() if world.created_at else None,
        updated_at=world.updated_at.isoformat() if world.updated_at else None,
    )


@router.delete("/worldbuilding/{world_id}")
async def delete_worldbuilding(world_id: int, db: AsyncSession = Depends(get_db)):
    """删除世界观"""
    result = await db.execute(select(WorldBuilding).where(WorldBuilding.id == world_id))
    world = result.scalar_one_or_none()
    if not world:
        raise HTTPException(status_code=404, detail="世界观不存在")
    
    await db.delete(world)
    await db.commit()
    logger.info(f"🗑️ 删除世界观: {world.title}")
    return {"success": True, "message": "世界观已删除"}
