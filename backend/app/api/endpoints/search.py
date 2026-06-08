"""全局全文搜索"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_

from app.core.database import get_db
from app.models import Project, Chapter, Character, WorldBuilding, Foreshadowing

router = APIRouter()


@router.get("/search")
async def global_search(q: str = '', db: AsyncSession = Depends(get_db)):
    """全局全文搜索（跨所有项目）"""
    if not q or len(q.strip()) < 1:
        return {"results": []}

    results = []
    q_like = f"%{q.strip()}%"
    q_lower = q.strip().lower()

    # 查询所有项目（用于关联项目名）
    projects_result = await db.execute(select(Project))
    project_map = {p.id: p.name for p in projects_result.scalars().all()}

    # 搜索章节（SQL LIKE）
    ch_result = await db.execute(
        select(Chapter).where(or_(
            Chapter.title.like(q_like),
            Chapter.content.like(q_like),
        ))
    )
    for ch in ch_result.scalars().all():
        title_match = ch.title and q_lower in ch.title.lower()
        content_match = ch.content and q_lower in ch.content.lower()
        snippet = ''
        if content_match and ch.content:
            idx = ch.content.lower().find(q_lower)
            start = max(0, idx - 60)
            end = min(len(ch.content), idx + len(q) + 60)
            snippet = '...' + ch.content[start:end].replace('\n', ' ') + '...'
        results.append({
            'type': 'chapter', 'id': ch.id, 'project_id': ch.project_id,
            'project_name': project_map.get(ch.project_id, ''),
            'chapter_number': ch.chapter_number,
            'title': ch.title or '未命名',
            'match': 'title' if title_match else 'content',
            'snippet': snippet or (ch.title or ''),
        })

    # 搜索角色
    char_result = await db.execute(
        select(Character).where(or_(
            Character.name.like(q_like),
            Character.profile.like(q_like),
            Character.identity.like(q_like),
        ))
    )
    for c in char_result.scalars().all():
        results.append({
            'type': 'character', 'id': c.id, 'project_id': c.project_id,
            'project_name': project_map.get(c.project_id, ''),
            'name': c.name,
            'snippet': (c.profile or c.identity or '')[:120],
        })

    # 搜索世界观
    wb_result = await db.execute(
        select(WorldBuilding).where(or_(
            WorldBuilding.title.like(q_like),
            WorldBuilding.content.like(q_like),
        ))
    )
    for w in wb_result.scalars().all():
        results.append({
            'type': 'worldbuilding', 'id': w.id, 'project_id': w.project_id,
            'project_name': project_map.get(w.project_id, ''),
            'title': w.title, 'snippet': (w.content or '')[:120],
        })

    # 搜索伏笔
    fs_result = await db.execute(
        select(Foreshadowing).where(or_(
            Foreshadowing.code.like(q_like),
            Foreshadowing.description.like(q_like),
            Foreshadowing.notes.like(q_like),
        ))
    )
    for f in fs_result.scalars().all():
        results.append({
            'type': 'foreshadowing', 'id': f.id, 'project_id': f.project_id,
            'project_name': project_map.get(f.project_id, ''),
            'code': f.code, 'description': f.description,
            'snippet': (f.description or f.notes or '')[:120],
        })

    return {"results": results}
