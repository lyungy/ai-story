"""章节API"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.core.database import get_db
from app.models import Chapter, Project
from app.schemas import ChapterCreate, ChapterUpdate, ChapterResponse, ChapterDetailResponse
from app.core.logger import logger

router = APIRouter()


@router.get("/projects/{project_id}/chapters", response_model=list[ChapterResponse])
async def list_chapters(
    project_id: int,
    volume: int = None,
    db: AsyncSession = Depends(get_db)
):
    """获取章节列表"""
    # 检查项目是否存在
    result = await db.execute(select(Project).where(Project.id == project_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="项目不存在")
    
    query = select(Chapter).where(Chapter.project_id == project_id)
    if volume is not None:
        query = query.where(Chapter.volume_number == volume)
    query = query.order_by(Chapter.volume_number, Chapter.chapter_number)
    
    result = await db.execute(query)
    return result.scalars().all()


@router.post("/projects/{project_id}/chapters", response_model=ChapterResponse)
async def create_chapter(
    project_id: int,
    data: ChapterCreate,
    db: AsyncSession = Depends(get_db)
):
    """创建章节"""
    # 检查项目是否存在
    result = await db.execute(select(Project).where(Project.id == project_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="项目不存在")
    
    # 计算字数
    word_count = len(data.content) if data.content else 0
    
    chapter = Chapter(
        project_id=project_id,
        volume_number=data.volume_number,
        chapter_number=data.chapter_number,
        title=data.title,
        content=data.content,
        word_count=word_count,
        blueprint=data.blueprint,
    )
    db.add(chapter)
    await db.commit()
    await db.refresh(chapter)
    logger.info(f"✅ 创建章节: 第{chapter.chapter_number}章 {chapter.title or ''}")
    return chapter


@router.get("/chapters/{chapter_id}", response_model=ChapterDetailResponse)
async def get_chapter(chapter_id: int, db: AsyncSession = Depends(get_db)):
    """获取章节详情"""
    result = await db.execute(select(Chapter).where(Chapter.id == chapter_id))
    chapter = result.scalar_one_or_none()
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    return chapter


@router.put("/chapters/{chapter_id}", response_model=ChapterResponse)
async def update_chapter(
    chapter_id: int,
    data: ChapterUpdate,
    db: AsyncSession = Depends(get_db)
):
    """更新章节"""
    result = await db.execute(select(Chapter).where(Chapter.id == chapter_id))
    chapter = result.scalar_one_or_none()
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    
    update_data = data.model_dump(exclude_unset=True)
    
    # 更新字数
    if "content" in update_data:
        update_data["word_count"] = len(update_data["content"])
    
    for key, value in update_data.items():
        setattr(chapter, key, value)
    
    await db.commit()
    await db.refresh(chapter)
    logger.info(f"✅ 更新章节: 第{chapter.chapter_number}章")
    return chapter


@router.delete("/chapters/{chapter_id}")
async def delete_chapter(chapter_id: int, db: AsyncSession = Depends(get_db)):
    """删除章节"""
    result = await db.execute(select(Chapter).where(Chapter.id == chapter_id))
    chapter = result.scalar_one_or_none()
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    
    await db.delete(chapter)
    await db.commit()
    logger.info(f"🗑️ 删除章节: 第{chapter.chapter_number}章")
    return {"success": True, "message": "章节已删除"}


@router.post("/chapters/batch-delete")
async def batch_delete_chapters(
    data: dict,
    db: AsyncSession = Depends(get_db)
):
    """批量删除章节"""
    ids = data.get("ids", [])
    if not ids:
        raise HTTPException(status_code=400, detail="请选择要删除的章节")
    
    # 查询要删除的章节
    result = await db.execute(select(Chapter).where(Chapter.id.in_(ids)))
    chapters = result.scalars().all()
    
    if not chapters:
        raise HTTPException(status_code=404, detail="未找到要删除的章节")
    
    count = len(chapters)
    for chapter in chapters:
        await db.delete(chapter)
    
    await db.commit()
    logger.info(f"🗑️ 批量删除 {count} 个章节")
    return {"success": True, "message": f"已删除 {count} 个章节", "deleted": count}
