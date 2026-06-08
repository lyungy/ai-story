"""项目API"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.models import Project, Chapter
from app.schemas import ProjectCreate, ProjectUpdate, ProjectResponse
from app.core.logger import logger

router = APIRouter()


@router.get("/projects")
async def list_projects(db: AsyncSession = Depends(get_db)):
    """获取项目列表（含章节统计）"""
    result = await db.execute(select(Project).order_by(Project.updated_at.desc()))
    projects = result.scalars().all()

    # 批量查询所有项目的章节统计
    stats_result = await db.execute(
        select(
            Chapter.project_id,
            func.count(Chapter.id).label('chapter_count'),
            func.coalesce(func.sum(Chapter.word_count), 0).label('total_words'),
        ).group_by(Chapter.project_id)
    )
    stats_map = {
        row.project_id: {'chapter_count': row.chapter_count, 'total_words': row.total_words}
        for row in stats_result.all()
    }

    return [
        {
            'id': p.id,
            'name': p.name,
            'description': p.description,
            'author': p.author,
            'genre': p.genre,
            'target_word_count': p.target_word_count,
            'status': p.status,
            'chapter_count': stats_map.get(p.id, {}).get('chapter_count', 0),
            'current_word_count': stats_map.get(p.id, {}).get('total_words', 0),
            'created_at': p.created_at,
            'updated_at': p.updated_at,
        }
        for p in projects
    ]


@router.post("/projects", response_model=ProjectResponse)
async def create_project(data: ProjectCreate, db: AsyncSession = Depends(get_db)):
    """创建项目"""
    project = Project(**data.model_dump())
    db.add(project)
    await db.commit()
    await db.refresh(project)
    logger.info(f"✅ 创建项目: {project.name} (ID: {project.id})")
    return project


@router.get("/projects/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: int, db: AsyncSession = Depends(get_db)):
    """获取项目详情"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    return project


@router.put("/projects/{project_id}", response_model=ProjectResponse)
async def update_project(project_id: int, data: ProjectUpdate, db: AsyncSession = Depends(get_db)):
    """更新项目"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(project, key, value)
    
    await db.commit()
    await db.refresh(project)
    logger.info(f"✅ 更新项目: {project.name}")
    return project


@router.delete("/projects/{project_id}")
async def delete_project(project_id: int, db: AsyncSession = Depends(get_db)):
    """删除项目"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    
    await db.delete(project)
    await db.commit()
    logger.info(f"🗑️ 删除项目: {project.name}")
    return {"success": True, "message": "项目已删除"}
