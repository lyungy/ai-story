"""角色API"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models import Character, Project
from app.schemas import CharacterCreate, CharacterUpdate, CharacterResponse, CharacterDetailResponse
from app.core.logger import logger

router = APIRouter()


@router.get("/projects/{project_id}/characters", response_model=list[CharacterResponse])
async def list_characters(
    project_id: int,
    role_type: str = None,
    db: AsyncSession = Depends(get_db)
):
    """获取角色列表"""
    # 检查项目是否存在
    result = await db.execute(select(Project).where(Project.id == project_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="项目不存在")
    
    query = select(Character).where(Character.project_id == project_id)
    if role_type:
        query = query.where(Character.role_type == role_type)
    query = query.order_by(Character.role_type, Character.name)
    
    result = await db.execute(query)
    return result.scalars().all()


@router.post("/projects/{project_id}/characters", response_model=CharacterResponse)
async def create_character(
    project_id: int,
    data: CharacterCreate,
    db: AsyncSession = Depends(get_db)
):
    """创建角色"""
    # 检查项目是否存在
    result = await db.execute(select(Project).where(Project.id == project_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="项目不存在")
    
    character = Character(
        project_id=project_id,
        name=data.name,
        role_type=data.role_type,
        age=data.age,
        identity=data.identity,
        profile=data.profile,
    )
    db.add(character)
    await db.commit()
    await db.refresh(character)
    logger.info(f"✅ 创建角色: {character.name} ({character.role_type})")
    return character


@router.get("/characters/{character_id}", response_model=CharacterDetailResponse)
async def get_character(character_id: int, db: AsyncSession = Depends(get_db)):
    """获取角色详情"""
    result = await db.execute(select(Character).where(Character.id == character_id))
    character = result.scalar_one_or_none()
    if not character:
        raise HTTPException(status_code=404, detail="角色不存在")
    return character


@router.put("/characters/{character_id}", response_model=CharacterResponse)
async def update_character(
    character_id: int,
    data: CharacterUpdate,
    db: AsyncSession = Depends(get_db)
):
    """更新角色"""
    result = await db.execute(select(Character).where(Character.id == character_id))
    character = result.scalar_one_or_none()
    if not character:
        raise HTTPException(status_code=404, detail="角色不存在")
    
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(character, key, value)
    
    await db.commit()
    await db.refresh(character)
    logger.info(f"✅ 更新角色: {character.name}")
    return character


@router.delete("/characters/{character_id}")
async def delete_character(character_id: int, db: AsyncSession = Depends(get_db)):
    """删除角色"""
    result = await db.execute(select(Character).where(Character.id == character_id))
    character = result.scalar_one_or_none()
    if not character:
        raise HTTPException(status_code=404, detail="角色不存在")
    
    await db.delete(character)
    await db.commit()
    logger.info(f"🗑️ 删除角色: {character.name}")
    return {"success": True, "message": "角色已删除"}
