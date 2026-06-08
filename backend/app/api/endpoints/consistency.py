"""一致性检查API"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models import Project, Chapter, Character, WorldBuilding, Foreshadowing, PlotProgress
from app.services import ai_service
from app.core.config import config
from app.core.logger import logger
from pydantic import BaseModel
from typing import Optional


class ConsistencyCheckRequest(BaseModel):
    provider: Optional[str] = None
    model: Optional[str] = None
    check_types: list[str] = ["character", "plot", "world", "foreshadowing"]


class ConsistencyCheckResponse(BaseModel):
    success: bool
    report: str
    issues: list[dict]


router = APIRouter()


async def build_check_context(project_id: int, db: AsyncSession) -> dict:
    """构建检查上下文"""
    # 获取项目信息
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    
    # 获取角色列表
    result = await db.execute(
        select(Character).where(Character.project_id == project_id)
    )
    characters = result.scalars().all()
    
    # 获取世界观设定
    result = await db.execute(
        select(WorldBuilding).where(WorldBuilding.project_id == project_id)
    )
    world_items = result.scalars().all()
    
    # 获取伏笔列表
    result = await db.execute(
        select(Foreshadowing).where(Foreshadowing.project_id == project_id)
    )
    foreshadowing = result.scalars().all()
    
    # 获取最近章节
    result = await db.execute(
        select(Chapter)
        .where(Chapter.project_id == project_id)
        .order_by(Chapter.chapter_number.desc())
        .limit(10)
    )
    recent_chapters = result.scalars().all()
    
    # 获取情节进展
    result = await db.execute(
        select(PlotProgress)
        .where(PlotProgress.project_id == project_id)
        .order_by(PlotProgress.created_at.desc())
        .limit(10)
    )
    plot_progress = result.scalars().all()
    
    return {
        "project": project,
        "characters": characters,
        "world_items": world_items,
        "foreshadowing": foreshadowing,
        "recent_chapters": recent_chapters,
        "plot_progress": plot_progress,
    }


def format_character_info(characters) -> str:
    """格式化角色信息"""
    if not characters:
        return "暂无角色信息"
    
    lines = []
    for char in characters:
        lines.append(f"- {char.name} ({char.role_type}): {char.identity or '未设置身份'}")
        if char.current_status:
            lines.append(f"  当前状态: {char.current_status[:100]}")
    return "\n".join(lines)


def format_world_info(world_items) -> str:
    """格式化世界观信息"""
    if not world_items:
        return "暂无世界观设定"
    
    lines = []
    core_items = [w for w in world_items if w.is_core]
    other_items = [w for w in world_items if not w.is_core]
    
    if core_items:
        lines.append("【核心设定】")
        for item in core_items:
            lines.append(f"- [{item.category}] {item.title}: {(item.content or '')[:100]}")
    
    if other_items:
        lines.append("\n【其他设定】")
        for item in other_items[:10]:
            lines.append(f"- [{item.category}] {item.title}")
    
    return "\n".join(lines)


def format_foreshadowing_info(foreshadowing) -> str:
    """格式化伏笔信息"""
    if not foreshadowing:
        return "暂无伏笔"
    
    lines = []
    by_status = {}
    for f in foreshadowing:
        if f.status not in by_status:
            by_status[f.status] = []
        by_status[f.status].append(f)
    
    status_names = {
        "planned": "计划中",
        "setup": "已埋设",
        "recycled": "已回收",
        "abandoned": "已放弃"
    }
    
    for status, items in by_status.items():
        lines.append(f"【{status_names.get(status, status)}】")
        for item in items:
            lines.append(f"- {item.code}: {item.description or '无描述'} (预计回收: {item.expected_recycle or '未设置'})")
    
    return "\n".join(lines)


def format_chapter_summaries(chapters) -> str:
    """格式化章节摘要"""
    if not chapters:
        return "暂无章节"
    
    lines = []
    for ch in sorted(chapters, key=lambda x: x.chapter_number):
        content_preview = (ch.content or "")[:200].replace("\n", " ")
        lines.append(f"第{ch.chapter_number}章 {ch.title or '未命名'}: {content_preview}...")
    
    return "\n".join(lines)


@router.post("/projects/{project_id}/consistency-check", response_model=ConsistencyCheckResponse)
async def check_consistency(
    project_id: int,
    request: ConsistencyCheckRequest,
    db: AsyncSession = Depends(get_db)
):
    """执行一致性检查"""
    logger.info(f"🔍 开始一致性检查: 项目{project_id}")
    
    # 构建上下文
    context = await build_check_context(project_id, db)
    
    if not context["project"]:
        raise HTTPException(status_code=404, detail="项目不存在")
    
    # 构建检查提示词
    character_info = format_character_info(context["characters"])
    world_info = format_world_info(context["world_items"])
    foreshadowing_info = format_foreshadowing_info(context["foreshadowing"])
    chapter_info = format_chapter_summaries(context["recent_chapters"])
    
    system_prompt = """你是一位专业的小说编辑和一致性检查专家。请根据提供的小说信息，检查故事的一致性问题。

检查要点：
1. 角色一致性：角色行为是否符合其设定？是否有性格矛盾？
2. 情节逻辑：事件发展是否合理？是否有逻辑漏洞？
3. 世界观遵守：是否违反已设定的规则？
4. 伏笔管理：是否有遗忘的伏笔？伏笔回收是否合理？

请用中文输出检查报告，格式清晰，问题具体。"""

    user_prompt = f"""请检查以下小说的一致性：

## 项目信息
名称：{context["project"].name}
类型：{context["project"].genre or '未设置'}

## 角色设定
{character_info}

## 世界观设定
{world_info}

## 伏笔状态
{foreshadowing_info}

## 最近章节内容
{chapter_info}

请进行一致性检查，列出发现的问题和建议。"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]
    
    try:
        provider = request.provider or config.llm.default_provider
        model = request.model or config.llm.default_model
        report = await ai_service.generate(
            provider_name=provider,
            model_id=model,
            messages=messages,
            max_tokens=4000
        )
        
        logger.info(f"✅ 一致性检查完成")
        
        return ConsistencyCheckResponse(
            success=True,
            report=report,
            issues=[]  # 后续可以解析报告提取结构化问题
        )
    except Exception as e:
        logger.error(f"❌ 一致性检查失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class ContextBuildRequest(BaseModel):
    provider: Optional[str] = None
    model: Optional[str] = None
    chapter_id: Optional[int] = None
    context_types: list[str] = ["world_rules", "characters", "plot", "foreshadowing"]


class ContextBuildResponse(BaseModel):
    success: bool
    context: str
    token_estimate: int


@router.post("/projects/{project_id}/build-context", response_model=ContextBuildResponse)
async def build_context(
    project_id: int,
    request: ContextBuildRequest,
    db: AsyncSession = Depends(get_db)
):
    """构建写作上下文"""
    logger.info(f"📝 构建写作上下文: 项目{project_id}")
    
    context_parts = []
    
    # 获取项目信息
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    
    context_parts.append(f"# {project.name}\n类型: {project.genre or '未设置'}")
    
    # 根据请求的类型构建上下文
    if "world_rules" in request.context_types:
        result = await db.execute(
            select(WorldBuilding)
            .where(WorldBuilding.project_id == project_id)
            .where(WorldBuilding.is_core == True)
        )
        core_world = result.scalars().all()
        if core_world:
            context_parts.append("\n## 核心世界观规则")
            for item in core_world:
                context_parts.append(f"- {item.title}: {(item.content or '')[:200]}")
    
    if "characters" in request.context_types:
        result = await db.execute(
            select(Character).where(Character.project_id == project_id)
        )
        characters = result.scalars().all()
        if characters:
            context_parts.append("\n## 角色设定")
            for char in characters:
                context_parts.append(f"- {char.name} ({char.role_type}): {char.identity or ''}")
    
    if "foreshadowing" in request.context_types:
        result = await db.execute(
            select(Foreshadowing)
            .where(Foreshadowing.project_id == project_id)
            .where(Foreshadowing.status == "setup")
        )
        active_foreshadowing = result.scalars().all()
        if active_foreshadowing:
            context_parts.append("\n## 当前活跃伏笔")
            for f in active_foreshadowing:
                context_parts.append(f"- {f.code}: {f.description or ''}")
    
    if "plot" in request.context_types and request.chapter_id:
        # 获取前一章内容
        result = await db.execute(
            select(Chapter).where(Chapter.id == request.chapter_id)
        )
        current_chapter = result.scalar_one_or_none()
        if current_chapter:
            # 获取前一章
            result = await db.execute(
                select(Chapter)
                .where(Chapter.project_id == project_id)
                .where(Chapter.chapter_number < current_chapter.chapter_number)
                .order_by(Chapter.chapter_number.desc())
                .limit(1)
            )
            prev_chapter = result.scalar_one_or_none()
            if prev_chapter and prev_chapter.content:
                context_parts.append(f"\n## 前一章结尾\n{prev_chapter.content[-500:]}")
    
    context = "\n".join(context_parts)
    token_estimate = len(context) // 2  # 粗略估计中文token数
    
    logger.info(f"✅ 上下文构建完成，预估{token_estimate} tokens")
    
    return ContextBuildResponse(
        success=True,
        context=context,
        token_estimate=token_estimate
    )
