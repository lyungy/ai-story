"""项目API"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, cast, Date
from datetime import datetime, timedelta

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

    # 批量查询每个项目最后编辑的章节（按 updated_at 取最新）
    last_ch_subq = (
        select(
            Chapter.project_id,
            func.max(Chapter.updated_at).label('max_updated')
        )
        .group_by(Chapter.project_id)
        .subquery()
    )
    last_ch_result = await db.execute(
        select(Chapter).join(
            last_ch_subq,
            (Chapter.project_id == last_ch_subq.c.project_id) &
            (Chapter.updated_at == last_ch_subq.c.max_updated)
        )
    )
    last_ch_map = {ch.project_id: ch for ch in last_ch_result.scalars().all()}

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
            'last_chapter': ({
                'id': last_ch_map[p.id].id,
                'chapter_number': last_ch_map[p.id].chapter_number,
                'title': last_ch_map[p.id].title,
            } if p.id in last_ch_map else None),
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


@router.get("/projects/{project_id}/writing-stats")
async def get_writing_stats(project_id: int, db: AsyncSession = Depends(get_db)):
    """获取写作统计"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    # 所有章节
    ch_result = await db.execute(
        select(Chapter).where(Chapter.project_id == project_id).order_by(Chapter.chapter_number)
    )
    chapters = ch_result.scalars().all()

    total_words = sum(ch.word_count or 0 for ch in chapters)
    total_chapters = len(chapters)
    completed_chapters = sum(1 for ch in chapters if ch.status == 'completed')
    avg_words = total_words // total_chapters if total_chapters else 0

    # 每日字数统计（基于 updated_at）
    today = datetime.utcnow().date()
    daily_stats = []
    for i in range(29, -1, -1):
        d = today - timedelta(days=i)
        day_words = sum(
            ch.word_count or 0 for ch in chapters
            if ch.updated_at and ch.updated_at.date() == d
        )
        if day_words > 0 or i < 7:  # 最近7天即使为0也展示
            daily_stats.append({
                'date': d.isoformat(),
                'words_added': day_words,
            })

    today_words = sum(ch.word_count or 0 for ch in chapters if ch.updated_at and ch.updated_at.date() == today)
    week_ago = today - timedelta(days=7)
    week_words = sum(ch.word_count or 0 for ch in chapters if ch.updated_at and ch.updated_at.date() >= week_ago)

    # 连续写作天数
    streak = 0
    for i in range(365):
        d = today - timedelta(days=i)
        has_update = any(ch.updated_at and ch.updated_at.date() == d for ch in chapters)
        if has_update:
            streak += 1
        elif i > 0:  # 今天还没写不算断
            break

    return {
        'total_words': total_words,
        'total_chapters': total_chapters,
        'completed_chapters': completed_chapters,
        'today_words': today_words,
        'week_words': week_words,
        'writing_streak': streak,
        'avg_words_per_chapter': avg_words,
        'daily_stats': daily_stats,
        'target_word_count': project.target_word_count,
        'completion_rate': round(total_words / project.target_word_count * 100, 1) if project.target_word_count else 0,
    }


@router.get("/projects/{project_id}/search")
async def global_search(project_id: int, q: str = '', db: AsyncSession = Depends(get_db)):
    """全局全文搜索（章节/角色/世界观/伏笔）"""
    if not q or len(q.strip()) < 1:
        return {"results": []}

    results = []
    q_lower = q.lower()

    # 搜索章节
    ch_result = await db.execute(select(Chapter).where(Chapter.project_id == project_id))
    for ch in ch_result.scalars().all():
        title_match = ch.title and q_lower in ch.title.lower()
        content_match = ch.content and q_lower in ch.content.lower()
        if title_match or content_match:
            snippet = ''
            if content_match and ch.content:
                idx = ch.content.lower().find(q_lower)
                start = max(0, idx - 60)
                end = min(len(ch.content), idx + len(q) + 60)
                snippet = ch.content[start:end].replace('\n', ' ')
            results.append({
                'type': 'chapter', 'id': ch.id, 'chapter_number': ch.chapter_number,
                'title': ch.title or '未命名', 'match': 'title' if title_match else 'content',
                'snippet': snippet or (ch.title or ''),
            })

    # 搜索角色
    from app.models import Character
    char_result = await db.execute(select(Character).where(Character.project_id == project_id))
    for c in char_result.scalars().all():
        if q_lower in (c.name or '').lower() or q_lower in (c.profile or '').lower() or q_lower in (c.identity or '').lower():
            results.append({
                'type': 'character', 'id': c.id, 'name': c.name,
                'snippet': (c.profile or c.identity or '')[:120],
            })

    # 搜索世界观
    from app.models import WorldBuilding
    wb_result = await db.execute(select(WorldBuilding).where(WorldBuilding.project_id == project_id))
    for w in wb_result.scalars().all():
        if q_lower in (w.title or '').lower() or q_lower in (w.content or '').lower():
            results.append({
                'type': 'worldbuilding', 'id': w.id, 'title': w.title,
                'snippet': (w.content or '')[:120],
            })

    # 搜索伏笔
    from app.models import Foreshadowing
    fs_result = await db.execute(select(Foreshadowing).where(Foreshadowing.project_id == project_id))
    for f in fs_result.scalars().all():
        if q_lower in (f.code or '').lower() or q_lower in (f.description or '').lower():
            results.append({
                'type': 'foreshadowing', 'id': f.id, 'code': f.code,
                'snippet': (f.description or '')[:120],
            })

    return {"results": results[:50], "total": len(results)}
