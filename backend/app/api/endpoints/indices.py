"""索引API - 情节进展、伏笔追踪"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models import PlotProgress, Foreshadowing, VolumeSummary, Chapter, Project
from app.core.logger import logger
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


# ==================== Schemas ====================

class PlotProgressCreate(BaseModel):
    chapter_id: int
    core_event: Optional[str] = None
    plot_status: Optional[str] = None
    character_changes: Optional[str] = None
    foreshadowing_ops: Optional[str] = None
    mood: Optional[str] = None


class PlotProgressUpdate(BaseModel):
    core_event: Optional[str] = None
    plot_status: Optional[str] = None
    character_changes: Optional[str] = None
    foreshadowing_ops: Optional[str] = None
    mood: Optional[str] = None


class PlotProgressResponse(BaseModel):
    id: int
    chapter_id: int
    project_id: int
    core_event: Optional[str] = None
    plot_status: Optional[str] = None
    character_changes: Optional[str] = None
    foreshadowing_ops: Optional[str] = None
    mood: Optional[str] = None
    created_at: Optional[str] = None

    class Config:
        from_attributes = True


class ForeshadowingCreate(BaseModel):
    code: str
    description: Optional[str] = None
    foreshadowing_type: Optional[str] = None
    plot_line: Optional[str] = None
    setup_chapter_id: Optional[int] = None
    expected_recycle: Optional[str] = None
    related_characters: Optional[str] = None
    notes: Optional[str] = None


class ForeshadowingUpdate(BaseModel):
    description: Optional[str] = None
    foreshadowing_type: Optional[str] = None
    plot_line: Optional[str] = None
    setup_chapter_id: Optional[int] = None
    expected_recycle: Optional[str] = None
    actual_recycle_chapter_id: Optional[int] = None
    status: Optional[str] = None
    related_characters: Optional[str] = None
    notes: Optional[str] = None


class ForeshadowingResponse(BaseModel):
    id: int
    project_id: int
    code: str
    description: Optional[str] = None
    foreshadowing_type: Optional[str] = None
    plot_line: Optional[str] = None
    setup_chapter_id: Optional[int] = None
    expected_recycle: Optional[str] = None
    actual_recycle_chapter_id: Optional[int] = None
    status: str
    related_characters: Optional[str] = None
    notes: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True


class VolumeSummaryCreate(BaseModel):
    volume_number: int
    title: Optional[str] = None
    chapter_range: Optional[str] = None
    total_word_count: int = 0
    summary: Optional[str] = None


class VolumeSummaryUpdate(BaseModel):
    title: Optional[str] = None
    chapter_range: Optional[str] = None
    total_word_count: Optional[int] = None
    summary: Optional[str] = None


class VolumeSummaryResponse(BaseModel):
    id: int
    project_id: int
    volume_number: int
    title: Optional[str] = None
    chapter_range: Optional[str] = None
    total_word_count: int
    summary: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True


router = APIRouter()


# ==================== 情节进展 API ====================

@router.get("/projects/{project_id}/plot-progress", response_model=list[PlotProgressResponse])
async def list_plot_progress(
    project_id: int,
    db: AsyncSession = Depends(get_db)
):
    """获取情节进展列表"""
    result = await db.execute(
        select(PlotProgress)
        .where(PlotProgress.project_id == project_id)
        .order_by(PlotProgress.created_at.desc())
    )
    items = result.scalars().all()
    
    return [
        PlotProgressResponse(
            id=item.id,
            chapter_id=item.chapter_id,
            project_id=item.project_id,
            core_event=item.core_event,
            plot_status=item.plot_status,
            character_changes=item.character_changes,
            foreshadowing_ops=item.foreshadowing_ops,
            mood=item.mood,
            created_at=item.created_at.isoformat() if item.created_at else None,
        )
        for item in items
    ]


@router.post("/projects/{project_id}/plot-progress", response_model=PlotProgressResponse)
async def create_plot_progress(
    project_id: int,
    data: PlotProgressCreate,
    db: AsyncSession = Depends(get_db)
):
    """创建情节进展"""
    # 检查章节是否存在
    result = await db.execute(select(Chapter).where(Chapter.id == data.chapter_id))
    chapter = result.scalar_one_or_none()
    if not chapter:
        raise HTTPException(status_code=404, detail="章节不存在")
    
    # 检查是否已存在
    result = await db.execute(
        select(PlotProgress).where(PlotProgress.chapter_id == data.chapter_id)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="该章节已有情节进展记录")
    
    progress = PlotProgress(
        project_id=project_id,
        chapter_id=data.chapter_id,
        core_event=data.core_event,
        plot_status=data.plot_status,
        character_changes=data.character_changes,
        foreshadowing_ops=data.foreshadowing_ops,
        mood=data.mood,
    )
    db.add(progress)
    await db.commit()
    await db.refresh(progress)
    logger.info(f"✅ 创建情节进展: 章节{chapter.chapter_number}")
    
    return PlotProgressResponse(
        id=progress.id,
        chapter_id=progress.chapter_id,
        project_id=progress.project_id,
        core_event=progress.core_event,
        plot_status=progress.plot_status,
        character_changes=progress.character_changes,
        foreshadowing_ops=progress.foreshadowing_ops,
        mood=progress.mood,
        created_at=progress.created_at.isoformat() if progress.created_at else None,
    )


@router.put("/plot-progress/{progress_id}", response_model=PlotProgressResponse)
async def update_plot_progress(
    progress_id: int,
    data: PlotProgressUpdate,
    db: AsyncSession = Depends(get_db)
):
    """更新情节进展"""
    result = await db.execute(select(PlotProgress).where(PlotProgress.id == progress_id))
    progress = result.scalar_one_or_none()
    if not progress:
        raise HTTPException(status_code=404, detail="情节进展不存在")
    
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(progress, key, value)
    
    await db.commit()
    await db.refresh(progress)
    logger.info(f"✅ 更新情节进展: {progress_id}")
    
    return PlotProgressResponse(
        id=progress.id,
        chapter_id=progress.chapter_id,
        project_id=progress.project_id,
        core_event=progress.core_event,
        plot_status=progress.plot_status,
        character_changes=progress.character_changes,
        foreshadowing_ops=progress.foreshadowing_ops,
        mood=progress.mood,
        created_at=progress.created_at.isoformat() if progress.created_at else None,
    )


@router.delete("/plot-progress/{progress_id}")
async def delete_plot_progress(progress_id: int, db: AsyncSession = Depends(get_db)):
    """删除情节进展"""
    result = await db.execute(select(PlotProgress).where(PlotProgress.id == progress_id))
    progress = result.scalar_one_or_none()
    if not progress:
        raise HTTPException(status_code=404, detail="情节进展不存在")
    await db.delete(progress)
    await db.commit()
    logger.info(f"🗑️ 删除情节进展: {progress_id}")
    return {"success": True, "message": "情节进展已删除"}


# ==================== 伏笔追踪 API ====================

@router.get("/projects/{project_id}/foreshadowing", response_model=list[ForeshadowingResponse])
async def list_foreshadowing(
    project_id: int,
    status: str = None,
    plot_line: str = None,
    db: AsyncSession = Depends(get_db)
):
    """获取伏笔列表"""
    query = select(Foreshadowing).where(Foreshadowing.project_id == project_id)
    
    if status:
        query = query.where(Foreshadowing.status == status)
    if plot_line:
        query = query.where(Foreshadowing.plot_line == plot_line)
    
    query = query.order_by(Foreshadowing.code)
    
    result = await db.execute(query)
    items = result.scalars().all()
    
    return [
        ForeshadowingResponse(
            id=item.id,
            project_id=item.project_id,
            code=item.code,
            description=item.description,
            foreshadowing_type=item.foreshadowing_type,
            plot_line=item.plot_line,
            setup_chapter_id=item.setup_chapter_id,
            expected_recycle=item.expected_recycle,
            actual_recycle_chapter_id=item.actual_recycle_chapter_id,
            status=item.status,
            related_characters=item.related_characters,
            notes=item.notes,
            created_at=item.created_at.isoformat() if item.created_at else None,
            updated_at=item.updated_at.isoformat() if item.updated_at else None,
        )
        for item in items
    ]


@router.post("/projects/{project_id}/foreshadowing", response_model=ForeshadowingResponse)
async def create_foreshadowing(
    project_id: int,
    data: ForeshadowingCreate,
    db: AsyncSession = Depends(get_db)
):
    """创建伏笔"""
    # 检查编码是否重复
    result = await db.execute(
        select(Foreshadowing)
        .where(Foreshadowing.project_id == project_id)
        .where(Foreshadowing.code == data.code)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail=f"伏笔编码 {data.code} 已存在")
    
    foreshadowing = Foreshadowing(
        project_id=project_id,
        code=data.code,
        description=data.description,
        foreshadowing_type=data.foreshadowing_type,
        plot_line=data.plot_line,
        setup_chapter_id=data.setup_chapter_id,
        expected_recycle=data.expected_recycle,
        related_characters=data.related_characters,
        notes=data.notes,
    )
    db.add(foreshadowing)
    await db.commit()
    await db.refresh(foreshadowing)
    logger.info(f"✅ 创建伏笔: {foreshadowing.code}")
    
    return ForeshadowingResponse(
        id=foreshadowing.id,
        project_id=foreshadowing.project_id,
        code=foreshadowing.code,
        description=foreshadowing.description,
        foreshadowing_type=foreshadowing.foreshadowing_type,
        plot_line=foreshadowing.plot_line,
        setup_chapter_id=foreshadowing.setup_chapter_id,
        expected_recycle=foreshadowing.expected_recycle,
        actual_recycle_chapter_id=foreshadowing.actual_recycle_chapter_id,
        status=foreshadowing.status,
        related_characters=foreshadowing.related_characters,
        notes=foreshadowing.notes,
        created_at=foreshadowing.created_at.isoformat() if foreshadowing.created_at else None,
        updated_at=foreshadowing.updated_at.isoformat() if foreshadowing.updated_at else None,
    )


@router.put("/foreshadowing/{foreshadowing_id}", response_model=ForeshadowingResponse)
async def update_foreshadowing(
    foreshadowing_id: int,
    data: ForeshadowingUpdate,
    db: AsyncSession = Depends(get_db)
):
    """更新伏笔"""
    result = await db.execute(
        select(Foreshadowing).where(Foreshadowing.id == foreshadowing_id)
    )
    foreshadowing = result.scalar_one_or_none()
    if not foreshadowing:
        raise HTTPException(status_code=404, detail="伏笔不存在")
    
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(foreshadowing, key, value)
    
    await db.commit()
    await db.refresh(foreshadowing)
    logger.info(f"✅ 更新伏笔: {foreshadowing.code}")
    
    return ForeshadowingResponse(
        id=foreshadowing.id,
        project_id=foreshadowing.project_id,
        code=foreshadowing.code,
        description=foreshadowing.description,
        foreshadowing_type=foreshadowing.foreshadowing_type,
        plot_line=foreshadowing.plot_line,
        setup_chapter_id=foreshadowing.setup_chapter_id,
        expected_recycle=foreshadowing.expected_recycle,
        actual_recycle_chapter_id=foreshadowing.actual_recycle_chapter_id,
        status=foreshadowing.status,
        related_characters=foreshadowing.related_characters,
        notes=foreshadowing.notes,
        created_at=foreshadowing.created_at.isoformat() if foreshadowing.created_at else None,
        updated_at=foreshadowing.updated_at.isoformat() if foreshadowing.updated_at else None,
    )


@router.delete("/foreshadowing/{foreshadowing_id}")
async def delete_foreshadowing(foreshadowing_id: int, db: AsyncSession = Depends(get_db)):
    """删除伏笔"""
    result = await db.execute(
        select(Foreshadowing).where(Foreshadowing.id == foreshadowing_id)
    )
    foreshadowing = result.scalar_one_or_none()
    if not foreshadowing:
        raise HTTPException(status_code=404, detail="伏笔不存在")
    
    await db.delete(foreshadowing)
    await db.commit()
    logger.info(f"🗑️ 删除伏笔: {foreshadowing.code}")
    return {"success": True, "message": "伏笔已删除"}


# ==================== 卷级摘要 API ====================

@router.get("/projects/{project_id}/volume-summaries", response_model=list[VolumeSummaryResponse])
async def list_volume_summaries(
    project_id: int,
    db: AsyncSession = Depends(get_db)
):
    """获取卷级摘要列表"""
    result = await db.execute(
        select(VolumeSummary)
        .where(VolumeSummary.project_id == project_id)
        .order_by(VolumeSummary.volume_number)
    )
    items = result.scalars().all()
    
    return [
        VolumeSummaryResponse(
            id=item.id,
            project_id=item.project_id,
            volume_number=item.volume_number,
            title=item.title,
            chapter_range=item.chapter_range,
            total_word_count=item.total_word_count,
            summary=item.summary,
            created_at=item.created_at.isoformat() if item.created_at else None,
            updated_at=item.updated_at.isoformat() if item.updated_at else None,
        )
        for item in items
    ]


@router.post("/projects/{project_id}/volume-summaries", response_model=VolumeSummaryResponse)
async def create_volume_summary(
    project_id: int,
    data: VolumeSummaryCreate,
    db: AsyncSession = Depends(get_db)
):
    """创建卷级摘要"""
    # 检查卷号是否重复
    result = await db.execute(
        select(VolumeSummary)
        .where(VolumeSummary.project_id == project_id)
        .where(VolumeSummary.volume_number == data.volume_number)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail=f"第{data.volume_number}卷已存在")
    
    summary = VolumeSummary(
        project_id=project_id,
        volume_number=data.volume_number,
        title=data.title,
        chapter_range=data.chapter_range,
        total_word_count=data.total_word_count,
        summary=data.summary,
    )
    db.add(summary)
    await db.commit()
    await db.refresh(summary)
    logger.info(f"✅ 创建卷级摘要: 第{summary.volume_number}卷")
    
    return VolumeSummaryResponse(
        id=summary.id,
        project_id=summary.project_id,
        volume_number=summary.volume_number,
        title=summary.title,
        chapter_range=summary.chapter_range,
        total_word_count=summary.total_word_count,
        summary=summary.summary,
        created_at=summary.created_at.isoformat() if summary.created_at else None,
        updated_at=summary.updated_at.isoformat() if summary.updated_at else None,
    )


@router.put("/volume-summaries/{summary_id}", response_model=VolumeSummaryResponse)
async def update_volume_summary(
    summary_id: int,
    data: VolumeSummaryUpdate,
    db: AsyncSession = Depends(get_db)
):
    """更新卷级摘要"""
    result = await db.execute(
        select(VolumeSummary).where(VolumeSummary.id == summary_id)
    )
    summary = result.scalar_one_or_none()
    if not summary:
        raise HTTPException(status_code=404, detail="卷级摘要不存在")
    
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(summary, key, value)
    
    await db.commit()
    await db.refresh(summary)
    logger.info(f"✅ 更新卷级摘要: 第{summary.volume_number}卷")
    
    return VolumeSummaryResponse(
        id=summary.id,
        project_id=summary.project_id,
        volume_number=summary.volume_number,
        title=summary.title,
        chapter_range=summary.chapter_range,
        total_word_count=summary.total_word_count,
        summary=summary.summary,
        created_at=summary.created_at.isoformat() if summary.created_at else None,
        updated_at=summary.updated_at.isoformat() if summary.updated_at else None,
    )


@router.delete("/volume-summaries/{summary_id}")
async def delete_volume_summary(summary_id: int, db: AsyncSession = Depends(get_db)):
    """删除卷级摘要"""
    result = await db.execute(
        select(VolumeSummary).where(VolumeSummary.id == summary_id)
    )
    summary = result.scalar_one_or_none()
    if not summary:
        raise HTTPException(status_code=404, detail="卷级摘要不存在")
    
    await db.delete(summary)
    await db.commit()
    logger.info(f"🗑️ 删除卷级摘要: 第{summary.volume_number}卷")
    return {"success": True, "message": "卷级摘要已删除"}
