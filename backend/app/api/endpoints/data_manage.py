"""数据管理API - 清理、重置"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.core.database import get_db
from app.models import (
    Project, Chapter, Character, 
    WorldBuilding, PlotProgress, Foreshadowing, VolumeSummary
)
from app.core.logger import logger

router = APIRouter()


@router.delete("/projects/{project_id}/reset")
async def reset_project_data(
    project_id: int,
    confirm: bool = False,
    db: AsyncSession = Depends(get_db)
):
    """清空项目所有数据（保留项目本身）
    
    - confirm=true 时才会真正删除
    """
    if not confirm:
        raise HTTPException(
            status_code=400, 
            detail="请设置 confirm=true 确认删除操作"
        )
    
    # 检查项目是否存在
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    
    project_name = project.name
    
    try:
        # 统计删除前的数据量
        counts = {}
        
        # 删除情节进展
        result = await db.execute(
            select(PlotProgress).where(PlotProgress.project_id == project_id)
        )
        counts["情节进展"] = len(result.scalars().all())
        await db.execute(
            delete(PlotProgress).where(PlotProgress.project_id == project_id)
        )
        
        # 删除伏笔
        result = await db.execute(
            select(Foreshadowing).where(Foreshadowing.project_id == project_id)
        )
        counts["伏笔"] = len(result.scalars().all())
        await db.execute(
            delete(Foreshadowing).where(Foreshadowing.project_id == project_id)
        )
        
        # 删除世界观
        result = await db.execute(
            select(WorldBuilding).where(WorldBuilding.project_id == project_id)
        )
        counts["世界观"] = len(result.scalars().all())
        await db.execute(
            delete(WorldBuilding).where(WorldBuilding.project_id == project_id)
        )
        
        # 删除角色
        result = await db.execute(
            select(Character).where(Character.project_id == project_id)
        )
        counts["角色"] = len(result.scalars().all())
        await db.execute(
            delete(Character).where(Character.project_id == project_id)
        )
        
        # 删除章节
        result = await db.execute(
            select(Chapter).where(Chapter.project_id == project_id)
        )
        counts["章节"] = len(result.scalars().all())
        await db.execute(
            delete(Chapter).where(Chapter.project_id == project_id)
        )
        
        # 删除卷级摘要
        result = await db.execute(
            select(VolumeSummary).where(VolumeSummary.project_id == project_id)
        )
        counts["卷级摘要"] = len(result.scalars().all())
        await db.execute(
            delete(VolumeSummary).where(VolumeSummary.project_id == project_id)
        )
        
        await db.commit()
        
        logger.info(f"🗑️ 项目数据已清空: {project_name}")
        
        return {
            "success": True,
            "message": f"项目「{project_name}」数据已清空",
            "deleted": counts
        }
        
    except Exception as e:
        await db.rollback()
        logger.error(f"❌ 清空数据失败: {e}")
        raise HTTPException(status_code=500, detail=f"清空失败: {str(e)}")


@router.delete("/projects/{project_id}/full")
async def delete_project_full(
    project_id: int,
    confirm: bool = False,
    db: AsyncSession = Depends(get_db)
):
    """删除项目及其所有数据（不可恢复）"""
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="请设置 confirm=true 确认删除操作"
        )
    
    # 检查项目是否存在
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    
    project_name = project.name
    
    try:
        # 先清空关联数据
        await db.execute(delete(PlotProgress).where(PlotProgress.project_id == project_id))
        await db.execute(delete(Foreshadowing).where(Foreshadowing.project_id == project_id))
        await db.execute(delete(WorldBuilding).where(WorldBuilding.project_id == project_id))
        await db.execute(delete(Character).where(Character.project_id == project_id))
        await db.execute(delete(Chapter).where(Chapter.project_id == project_id))
        await db.execute(delete(VolumeSummary).where(VolumeSummary.project_id == project_id))
        
        # 删除项目
        await db.delete(project)
        await db.commit()
        
        logger.info(f"🗑️ 项目已完全删除: {project_name}")
        
        return {
            "success": True,
            "message": f"项目「{project_name}」已完全删除"
        }
        
    except Exception as e:
        await db.rollback()
        logger.error(f"❌ 删除项目失败: {e}")
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")


@router.get("/projects/{project_id}/stats")
async def get_project_stats(
    project_id: int,
    db: AsyncSession = Depends(get_db)
):
    """获取项目数据统计"""
    # 检查项目是否存在
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    
    # 统计各表数据量
    stats = {
        "project_id": project_id,
        "project_name": project.name,
    }
    
    # 章节
    result = await db.execute(select(Chapter).where(Chapter.project_id == project_id))
    chapters = result.scalars().all()
    stats["chapters_count"] = len(chapters)
    stats["total_words"] = sum(ch.word_count or 0 for ch in chapters)
    
    # 角色
    result = await db.execute(select(Character).where(Character.project_id == project_id))
    stats["characters_count"] = len(result.scalars().all())
    
    # 世界观
    result = await db.execute(select(WorldBuilding).where(WorldBuilding.project_id == project_id))
    stats["worldbuilding_count"] = len(result.scalars().all())
    
    # 伏笔
    result = await db.execute(select(Foreshadowing).where(Foreshadowing.project_id == project_id))
    stats["foreshadowing_count"] = len(result.scalars().all())
    
    # 情节进展
    result = await db.execute(select(PlotProgress).where(PlotProgress.project_id == project_id))
    stats["plot_progress_count"] = len(result.scalars().all())
    
    # 计算目标完成度
    if project.target_word_count and project.target_word_count > 0:
        stats["completion_rate"] = f"{stats['total_words'] / project.target_word_count * 100:.1f}%"
    else:
        stats["completion_rate"] = "未设置目标"
    
    return stats
