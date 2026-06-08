"""导出功能API"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models import Project, Chapter, Character, WorldBuilding, Foreshadowing
from app.core.logger import logger
from pydantic import BaseModel
from typing import Optional
import io
import json
import urllib.parse


class ExportRequest(BaseModel):
    format: str = "markdown"  # markdown, json, txt
    include_chapters: bool = True
    include_characters: bool = True
    include_worldbuilding: bool = True
    include_foreshadowing: bool = True
    chapter_ids: Optional[list[int]] = None


router = APIRouter()


def generate_markdown(project, chapters, characters, world_items, foreshadowing) -> str:
    """生成Markdown格式"""
    lines = []
    
    lines.append(f"# {project.name}\n")
    
    if project.description:
        lines.append(f"{project.description}\n")
    
    lines.append(f"**作者**: {project.author or '未设置'}")
    lines.append(f"**类型**: {project.genre or '未设置'}")
    lines.append(f"**目标字数**: {project.target_word_count / 10000}万字\n")
    
    lines.append("---\n")
    
    # 目录
    lines.append("## 目录\n")
    if chapters:
        for ch in sorted(chapters, key=lambda x: (x.volume_number, x.chapter_number)):
            lines.append(f"- 第{ch.chapter_number}章 {ch.title or '未命名'}")
    lines.append("")
    
    # 角色设定
    if characters:
        lines.append("## 角色设定\n")
        for char in characters:
            lines.append(f"### {char.name}\n")
            lines.append(f"- **类型**: {char.role_type}")
            if char.age:
                lines.append(f"- **年龄**: {char.age}")
            if char.identity:
                lines.append(f"- **身份**: {char.identity}")
            if char.profile:
                lines.append(f"\n{char.profile}\n")
            lines.append("")
    
    # 世界观设定
    if world_items:
        lines.append("## 世界观设定\n")
        categories = {}
        for item in world_items:
            if item.category not in categories:
                categories[item.category] = []
            categories[item.category].append(item)
        
        for category, items in categories.items():
            lines.append(f"### {category}\n")
            for item in items:
                lines.append(f"#### {item.title}\n")
                if item.content:
                    lines.append(f"{item.content}\n")
                lines.append("")
    
    # 章节内容
    if chapters:
        lines.append("## 正文\n")
        for ch in sorted(chapters, key=lambda x: (x.volume_number, x.chapter_number)):
            lines.append(f"## 第{ch.chapter_number}章 {ch.title or '未命名'}\n")
            if ch.content:
                lines.append(f"{ch.content}\n")
            lines.append("---\n")
    
    # 伏笔追踪
    if foreshadowing:
        lines.append("## 伏笔追踪\n")
        lines.append("| 编码 | 描述 | 类型 | 状态 | 预计回收 |")
        lines.append("|------|------|------|------|----------|")
        for f in foreshadowing:
            lines.append(f"| {f.code} | {f.description or '-'} | {f.foreshadowing_type or '-'} | {f.status} | {f.expected_recycle or '-'} |")
        lines.append("")
    
    return "\n".join(lines)


def generate_json(project, chapters, characters, world_items, foreshadowing) -> dict:
    """生成JSON格式"""
    return {
        "project": {
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "author": project.author,
            "genre": project.genre,
            "target_word_count": project.target_word_count,
        },
        "chapters": [
            {
                "id": ch.id,
                "volume_number": ch.volume_number,
                "chapter_number": ch.chapter_number,
                "title": ch.title,
                "content": ch.content,
                "word_count": ch.word_count,
                "status": ch.status,
            }
            for ch in sorted(chapters, key=lambda x: (x.volume_number, x.chapter_number))
        ],
        "characters": [
            {
                "id": char.id,
                "name": char.name,
                "role_type": char.role_type,
                "age": char.age,
                "identity": char.identity,
                "profile": char.profile,
            }
            for char in characters
        ],
        "worldbuilding": [
            {
                "id": item.id,
                "category": item.category,
                "title": item.title,
                "content": item.content,
                "is_core": item.is_core,
            }
            for item in world_items
        ],
        "foreshadowing": [
            {
                "id": f.id,
                "code": f.code,
                "description": f.description,
                "type": f.foreshadowing_type,
                "status": f.status,
                "expected_recycle": f.expected_recycle,
            }
            for f in foreshadowing
        ]
    }


def generate_txt(chapters) -> str:
    """生成纯文本格式"""
    lines = []
    for ch in sorted(chapters, key=lambda x: (x.volume_number, x.chapter_number)):
        lines.append(f"第{ch.chapter_number}章 {ch.title or '未命名'}")
        lines.append("")
        if ch.content:
            lines.append(ch.content)
        lines.append("")
        lines.append("=" * 50)
        lines.append("")
    return "\n".join(lines)


def generate_platform_txt(chapters) -> str:
    """生成网文平台格式（起点/番茄等）"""
    lines = []
    for ch in sorted(chapters, key=lambda x: (x.volume_number, x.chapter_number)):
        lines.append(f"第{ch.chapter_number}章 {ch.title or '未命名'}")
        lines.append("")
        if ch.content:
            # 网文平台：段落间空行，首行不缩进
            for para in ch.content.split('\n'):
                para = para.strip()
                if para:
                    lines.append(para)
                    lines.append("")
        lines.append("")
    return "\n".join(lines)


@router.post("/projects/{project_id}/export")
async def export_project(
    project_id: int,
    request: ExportRequest,
    db: AsyncSession = Depends(get_db)
):
    """导出项目"""
    logger.info(f"📤 导出项目: {project_id}, 格式: {request.format}")
    
    try:
        # 获取项目信息
        result = await db.execute(select(Project).where(Project.id == project_id))
        project = result.scalar_one_or_none()
        if not project:
            raise HTTPException(status_code=404, detail="项目不存在")
        
        # 获取章节（需要content字段）
        query = select(Chapter).where(Chapter.project_id == project_id)
        if request.chapter_ids:
            query = query.where(Chapter.id.in_(request.chapter_ids))
        result = await db.execute(query)
        chapters = list(result.scalars().all()) if request.include_chapters else []
        
        # 获取角色
        characters = []
        if request.include_characters:
            result = await db.execute(
                select(Character).where(Character.project_id == project_id)
            )
            characters = list(result.scalars().all())
        
        # 获取世界观
        world_items = []
        if request.include_worldbuilding:
            result = await db.execute(
                select(WorldBuilding).where(WorldBuilding.project_id == project_id)
            )
            world_items = list(result.scalars().all())
        
        # 获取伏笔
        foreshadowing = []
        if request.include_foreshadowing:
            result = await db.execute(
                select(Foreshadowing).where(Foreshadowing.project_id == project_id)
            )
            foreshadowing = list(result.scalars().all())
        
        logger.info(f"📊 数据统计: 章节={len(chapters)}, 角色={len(characters)}, 世界观={len(world_items)}, 伏笔={len(foreshadowing)}")
        
        # 根据格式生成内容
        if request.format == "markdown":
            content = generate_markdown(project, chapters, characters, world_items, foreshadowing)
            filename = f"{project.name}.md"
            media_type = "text/markdown; charset=utf-8"
        elif request.format == "json":
            data = generate_json(project, chapters, characters, world_items, foreshadowing)
            content = json.dumps(data, ensure_ascii=False, indent=2)
            filename = f"{project.name}.json"
            media_type = "application/json; charset=utf-8"
        elif request.format == "txt":
            content = generate_txt(chapters)
            filename = f"{project.name}.txt"
            media_type = "text/plain; charset=utf-8"
        elif request.format == "txt_platform":
            content = generate_platform_txt(chapters)
            filename = f"{project.name}_网文.txt"
            media_type = "text/plain; charset=utf-8"
        else:
            raise HTTPException(status_code=400, detail=f"不支持的格式: {request.format}")
        
        # URL编码文件名
        encoded_filename = urllib.parse.quote(filename, safe='')
        
        logger.info(f"✅ 导出完成: {filename}, 大小={len(content.encode('utf-8'))}字节")
        
        # 返回文件流
        content_bytes = content.encode("utf-8")
        return StreamingResponse(
            io.BytesIO(content_bytes),
            media_type=media_type,
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}",
                "Content-Length": str(len(content_bytes)),
                "Access-Control-Expose-Headers": "Content-Disposition"
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 导出失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"导出失败: {str(e)}")
