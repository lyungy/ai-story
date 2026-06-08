"""一致性检查API"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import json
import asyncio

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
    chapter_ids: Optional[list[int]] = None  # 指定章节 ID 列表，为空则检查全部


router = APIRouter()


async def build_check_context(
    project_id: int, db: AsyncSession, chapter_ids: Optional[list[int]] = None
) -> dict:
    """构建检查上下文"""
    # 获取项目信息
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()

    # 获取角色列表（含完整档案）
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

    # 获取章节（用户指定范围或全部）
    ch_query = (
        select(Chapter)
        .where(Chapter.project_id == project_id)
        .order_by(Chapter.chapter_number)
    )
    if chapter_ids:
        ch_query = ch_query.where(Chapter.id.in_(chapter_ids))
    result = await db.execute(ch_query)
    chapters = result.scalars().all()

    # 获取情节进展
    result = await db.execute(
        select(PlotProgress)
        .where(PlotProgress.project_id == project_id)
        .order_by(PlotProgress.created_at.desc())
        .limit(20)
    )
    plot_progress = result.scalars().all()

    return {
        "project": project,
        "characters": characters,
        "world_items": world_items,
        "foreshadowing": foreshadowing,
        "chapters": chapters,
        "plot_progress": plot_progress,
    }


def format_character_info(characters) -> str:
    """格式化角色信息（含完整档案）"""
    if not characters:
        return "暂无角色信息"

    lines = []
    for char in characters:
        role_label = {"main": "主角", "supporting": "配角", "minor": "次要"}.get(
            char.role_type, char.role_type
        )
        lines.append(f"### {char.name}（{role_label}）")
        if char.age:
            lines.append(f"- 年龄: {char.age}")
        if char.identity:
            lines.append(f"- 身份: {char.identity}")
        if char.profile:
            lines.append(f"- 档案: {char.profile[:500]}")
        if char.current_status:
            lines.append(f"- 当前状态: {char.current_status[:200]}")
        lines.append("")
    return "\n".join(lines)


def format_world_info(world_items) -> str:
    """格式化世界观信息"""
    if not world_items:
        return "暂无世界观设定"

    lines = []
    core_items = [w for w in world_items if w.is_core]
    other_items = [w for w in world_items if not w.is_core]

    if core_items:
        lines.append("### 核心规则（不可违反）")
        for item in core_items:
            lines.append(f"- **{item.title}**：{(item.content or '')[:300]}")
        lines.append("")

    if other_items:
        lines.append("### 其他设定")
        for item in other_items[:10]:
            lines.append(f"- [{item.category}] {item.title}：{(item.content or '')[:200]}")
        lines.append("")

    return "\n".join(lines)


def format_foreshadowing_info(foreshadowing) -> str:
    """格式化伏笔信息"""
    if not foreshadowing:
        return "暂无伏笔"

    lines = []
    status_names = {
        "planned": "计划中",
        "setup": "已埋设",
        "active": "待回收",
        "recycled": "已回收",
        "abandoned": "已放弃",
    }

    by_status = {}
    for f in foreshadowing:
        by_status.setdefault(f.status, []).append(f)

    for status, items in by_status.items():
        lines.append(f"### {status_names.get(status, status)}")
        for item in items:
            recycle = item.expected_recycle or "未设置"
            lines.append(
                f"- **{item.code}**: {item.description or '无描述'} "
                f"| 类型: {item.foreshadowing_type or '-'} "
                f"| 预计回收: {recycle}"
            )
        lines.append("")

    return "\n".join(lines)


def format_chapter_content(chapters) -> str:
    """格式化章节内容（全文）"""
    if not chapters:
        return "暂无章节内容"

    lines = []
    for ch in chapters:
        lines.append(f"### 第{ch.chapter_number}章 {ch.title or '未命名'}")
        if ch.content:
            # 限制单章内容长度，避免 token 溢出
            content = ch.content[:3000]
            if len(ch.content) > 3000:
                content += "\n...（内容截断）"
            lines.append(content)
        else:
            lines.append("（暂无内容）")
        lines.append("")
    return "\n".join(lines)


def format_plot_progress(plot_progress) -> str:
    """格式化情节进展"""
    if not plot_progress:
        return "暂无情节进展记录"

    lines = []
    for pp in sorted(plot_progress, key=lambda x: x.created_at):
        lines.append(f"- 第{pp.chapter_id}章: {pp.core_event or '-'} | 情绪: {pp.mood or '-'}")
    return "\n".join(lines)


@router.post("/projects/{project_id}/consistency-check")
async def check_consistency(
    project_id: int,
    request: ConsistencyCheckRequest,
    db: AsyncSession = Depends(get_db),
):
    """执行一致性检查（SSE 流式）"""
    provider = request.provider or config.llm.default_provider
    model = request.model or config.llm.default_model

    async def generate_stream():
        # 1. 构建上下文
        yield f"data: {json.dumps({'type': 'progress', 'content': '正在加载小说数据...'})}\n\n"

        context = await build_check_context(project_id, db, request.chapter_ids)
        if not context["project"]:
            yield f"data: {json.dumps({'type': 'error', 'content': '项目不存在'})}\n\n"
            return

        # 2. 组装各维度内容
        yield f"data: {json.dumps({'type': 'progress', 'content': '正在组装检查上下文...'})}\n\n"

        character_info = format_character_info(context["characters"])
        world_info = format_world_info(context["world_items"])
        foreshadowing_info = format_foreshadowing_info(context["foreshadowing"])
        chapter_content = format_chapter_content(context["chapters"])
        plot_info = format_plot_progress(context["plot_progress"])

        chapter_count = len(context["chapters"])
        yield f"data: {json.dumps({'type': 'progress', 'content': f'已加载 {chapter_count} 个章节，开始 AI 检查...'})}\n\n"

        # 3. 组装 Prompt
        system_prompt = """你是一位专业的小说编辑和一致性检查专家。请对以下小说内容进行全面的一致性检查。

请从以下四个维度逐一检查：

## 一、角色一致性
- 角色行为是否符合其性格设定、身份背景？
- 角色的外貌、年龄、能力是否有前后矛盾？
- 角色的语言风格是否一致？
- 角色关系是否有矛盾？

## 二、情节逻辑
- 事件因果关系是否合理？
- 时间线是否有矛盾（如角色同时出现在两个地点）？
- 是否有已死/已离开的角色再次出现？
- 情节发展是否符合逻辑？

## 三、世界观遵守
- 是否违反了核心世界观规则？
- 力量体系、科技水平是否前后一致？
- 地理、历史等设定是否有矛盾？

## 四、伏笔管理
- 已埋设的伏笔是否被遗忘？
- 伏笔回收是否合理？
- 是否有凭空出现的线索（未埋设就回收）？

## 输出格式

请按以下格式输出检查报告：

---

# 一致性检查报告

## 📊 检查概览
- 检查范围：（列出检查的章节）
- 检查维度：角色一致性 / 情节逻辑 / 世界观遵守 / 伏笔管理

## 🔴 严重问题（影响故事逻辑，必须修复）
（如果没有则写「无」）

## 🟡 警告（可能存在矛盾，建议确认）
（如果没有则写「无」）

## 🟢 建议（可优化的点）
（如果没有则写「无」）

## ✅ 总结
（整体评价和改进建议）

---

注意：
- 只报告你确实发现的问题，不要猜测或编造
- 每个问题请注明涉及的章节
- 如果没有发现问题，如实说明即可"""

        user_prompt = f"""请检查以下小说的一致性：

# 小说信息
名称：{context["project"].name}
类型：{context["project"].genre or '未设置'}
作者：{context["project"].author or '未设置'}

# 角色设定
{character_info}

# 世界观设定
{world_info}

# 伏笔状态
{foreshadowing_info}

# 情节进展记录
{plot_info}

# 章节内容（共{chapter_count}章）
{chapter_content}

请进行全面的一致性检查。"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        # 4. 调用 AI 流式生成
        yield f"data: {json.dumps({'type': 'progress', 'content': 'AI 正在分析中...'})}\n\n"

        try:
            async for chunk in ai_service.stream(
                provider_name=provider,
                model_id=model,
                messages=messages,
                max_tokens=8000,
            ):
                if chunk["type"] == "content":
                    yield f"data: {json.dumps({'type': 'content', 'content': chunk['content']})}\n\n"
                elif chunk["type"] == "thinking":
                    yield f"data: {json.dumps({'type': 'thinking', 'content': chunk['content']})}\n\n"
                elif chunk["type"] == "error":
                    yield f"data: {json.dumps({'type': 'error', 'content': chunk['content']})}\n\n"
                    return
                elif chunk["type"] == "done":
                    break
        except Exception as e:
            logger.error(f"❌ 一致性检查流式生成失败: {e}")
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"
            return

        yield f"data: {json.dumps({'type': 'done'})}\n\n"
        logger.info(f"✅ 一致性检查完成: 项目{project_id}")

    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


class ContextBuildRequest(BaseModel):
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
    db: AsyncSession = Depends(get_db),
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
        result = await db.execute(
            select(Chapter).where(Chapter.id == request.chapter_id)
        )
        current_chapter = result.scalar_one_or_none()
        if current_chapter:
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
    token_estimate = len(context) // 2

    logger.info(f"✅ 上下文构建完成，预估{token_estimate} tokens")

    return ContextBuildResponse(
        success=True,
        context=context,
        token_estimate=token_estimate,
    )
