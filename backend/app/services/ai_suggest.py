"""AI 建议服务 - 角色/世界观/伏笔/情节进展/卷摘要的 AI 生成逻辑"""
import re
import json
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Project, Chapter, Character, WorldBuilding,
    Foreshadowing, PlotProgress,
)
from app.services import ai_service
from app.services.prompt_templates import (
    CHARACTER_PROMPT, WORLDBUILDING_PROMPT, FORESHADOWING_PROMPT,
    PLOT_PROGRESS_PROMPT, VOLUME_SUMMARY_PROMPT,
)
from app.core.config import config
from app.core.logger import logger


class AISuggestService:
    """AI 建议服务 — 根据 suggest_type 分发到对应处理函数"""

    async def suggest(self, request, db: AsyncSession) -> dict:
        """统一入口

        Args:
            request: AISuggestRequest 实例
            db: 数据库会话

        Returns:
            {"success": True, "data": {...}, "raw": "..."}
        """
        project = await self._get_project(request.project_id, db)
        provider_name = request.provider or config.llm.default_provider
        model_id = request.model or config.llm.default_model

        if not provider_name or not model_id:
            raise ValueError("未配置AI提供商，请在设置中配置")

        hint_text = f"\n用户要求：{request.hint}" if request.hint else ""

        dispatch = {
            "character": self._suggest_character,
            "worldbuilding": self._suggest_worldbuilding,
            "foreshadowing": self._suggest_foreshadowing,
            "plot_progress": self._suggest_plot_progress,
            "volume_summary": self._suggest_volume_summary,
        }

        handler = dispatch.get(request.suggest_type)
        if not handler:
            raise ValueError(f"不支持的建议类型: {request.suggest_type}")

        prompt = await handler(project, request, hint_text, db)

        # preview_only 模式
        if request.preview_only:
            return {
                "success": True,
                "prompt": {
                    "system": "你是一位专业的小说编辑。请根据提供的信息生成内容。严格按JSON格式返回。",
                    "user": prompt,
                },
            }

        logger.info(f"🤖 AI建议: type={request.suggest_type}, project={project.name}")

        messages = [{"role": "user", "content": prompt}]
        result = await ai_service.generate(
            provider_name=provider_name,
            model_id=model_id,
            messages=messages,
            temperature=0.8,
            max_tokens=2000,
        )

        data = self.extract_json(result)
        return {"success": True, "data": data, "raw": result}

    # ==================== 各类型处理函数 ====================

    async def _suggest_character(self, project, request, hint: str, db: AsyncSession) -> str:
        chars = await self._query_all(db, Character, request.project_id)
        existing_chars = self._format_chars(chars) or "暂无"

        world_items = await self._query_all(db, WorldBuilding, request.project_id)
        world_summary = self._format_world_summary(world_items) or "暂无"

        return CHARACTER_PROMPT.format(
            project_name=project.name,
            genre=project.genre or "未设置",
            description=project.description or "暂无简介",
            existing_chars=existing_chars,
            world_summary=world_summary,
            hint=hint,
        )

    async def _suggest_worldbuilding(self, project, request, hint: str, db: AsyncSession) -> str:
        world_items = await self._query_all(db, WorldBuilding, request.project_id)
        existing_world = self._format_world_list(world_items) or "暂无"

        return WORLDBUILDING_PROMPT.format(
            project_name=project.name,
            genre=project.genre or "未设置",
            description=project.description or "暂无简介",
            existing_world=existing_world,
            hint=hint,
        )

    async def _suggest_foreshadowing(self, project, request, hint: str, db: AsyncSession) -> str:
        chars = await self._query_all(db, Character, request.project_id)
        existing_chars = self._format_chars(chars) or "暂无"

        world_items = await self._query_all(db, WorldBuilding, request.project_id)
        world_summary = "\n".join(
            f"- [{w.category}] {w.title}" for w in world_items
        ) if world_items else "暂无"

        fs_items = await self._query_all(db, Foreshadowing, request.project_id)
        existing_fs = "\n".join(
            f"- {f.code}: {f.description}（{f.status}）" for f in fs_items
        ) if fs_items else "暂无"

        return FORESHADOWING_PROMPT.format(
            project_name=project.name,
            genre=project.genre or "未设置",
            description=project.description or "暂无简介",
            existing_chars=existing_chars,
            existing_foreshadowing=existing_fs,
            world_summary=world_summary,
            hint=hint,
        )

    async def _suggest_plot_progress(self, project, request, hint: str, db: AsyncSession) -> str:
        if not request.chapter_id:
            raise ValueError("plot_progress 类型需要传 chapter_id")

        chapter = await self._get_chapter(request.chapter_id, db)
        chars = await self._query_all(db, Character, request.project_id)
        existing_chars = self._format_chars(chars) or "暂无"

        fs_items = await self._query_all(db, Foreshadowing, request.project_id)
        existing_fs = "\n".join(
            f"- {f.code}: {f.description}（{f.status}）" for f in fs_items
        ) if fs_items else "暂无"

        content = chapter.content or ""
        if len(content) > 8000:
            content = content[:8000] + "\n\n... (内容已截取前8000字)"

        return PLOT_PROGRESS_PROMPT.format(
            project_name=project.name,
            genre=project.genre or "未设置",
            chapter_number=chapter.chapter_number,
            chapter_title=chapter.title or "未命名",
            word_count=chapter.word_count or len(content),
            chapter_content=content,
            existing_chars=existing_chars,
            existing_foreshadowing=existing_fs,
            hint=hint,
        )

    async def _suggest_volume_summary(self, project, request, hint: str, db: AsyncSession) -> str:
        if not request.chapter_ids:
            raise ValueError("volume_summary 类型需要传 chapter_ids")

        result = await db.execute(
            select(Chapter)
            .where(Chapter.project_id == request.project_id)
            .where(Chapter.id.in_(request.chapter_ids))
            .order_by(Chapter.chapter_number)
        )
        chapters = list(result.scalars().all())
        if not chapters:
            raise ValueError("未找到指定章节")

        chars = await self._query_all(db, Character, request.project_id)
        existing_chars = self._format_chars(chars) or "暂无"

        # 获取情节进展
        pp_result = await db.execute(
            select(PlotProgress).where(PlotProgress.chapter_id.in_(request.chapter_ids))
        )
        pp_map = {pp.chapter_id: pp for pp in pp_result.scalars().all()}

        chapters_text = []
        total_wc = 0
        for ch in chapters:
            total_wc += ch.word_count or len(ch.content or "")
            pp = pp_map.get(ch.id)
            if pp:
                parts = [f"### 第{ch.chapter_number}章 {ch.title or '未命名'}（{ch.word_count or 0}字）"]
                if pp.core_event:
                    parts.append(f"**核心事件**：{pp.core_event}")
                if pp.plot_status:
                    parts.append(f"**情节线状态**：{pp.plot_status}")
                if pp.character_changes:
                    parts.append(f"**角色变化**：{pp.character_changes}")
                if pp.foreshadowing_ops:
                    parts.append(f"**伏笔操作**：{pp.foreshadowing_ops}")
                if pp.mood:
                    parts.append(f"**情绪基调**：{pp.mood}")
                chapters_text.append("\n".join(parts))
            else:
                content = (ch.content or "")[:2000]
                if len(ch.content or "") > 2000:
                    content += "\n... (已截取)"
                chapters_text.append(
                    f"### 第{ch.chapter_number}章 {ch.title or '未命名'}（{ch.word_count or 0}字）\n{content}"
                )

        ch_range = f"第{chapters[0].chapter_number}章-第{chapters[-1].chapter_number}章"
        vol_title_hint = f"\n用户指定的卷标题：{request.volume_title}（请优先使用）" if getattr(request, "volume_title", None) else ""

        return VOLUME_SUMMARY_PROMPT.format(
            project_name=project.name,
            genre=project.genre or "未设置",
            volume_number=request.hint or "1",
            chapter_range=ch_range,
            total_word_count=total_wc,
            chapters_content="\n\n".join(chapters_text),
            existing_chars=existing_chars,
            hint=f"\n用户要求：{request.hint}" if request.hint else "",
        ) + vol_title_hint

    # ==================== 工具方法 ====================

    @staticmethod
    async def _get_project(project_id: int, db: AsyncSession) -> Project:
        result = await db.execute(select(Project).where(Project.id == project_id))
        project = result.scalar_one_or_none()
        if not project:
            raise ValueError("项目不存在")
        return project

    @staticmethod
    async def _get_chapter(chapter_id: int, db: AsyncSession) -> Chapter:
        result = await db.execute(select(Chapter).where(Chapter.id == chapter_id))
        chapter = result.scalar_one_or_none()
        if not chapter:
            raise ValueError("章节不存在")
        return chapter

    @staticmethod
    async def _query_all(db: AsyncSession, model, project_id: int):
        result = await db.execute(select(model).where(model.project_id == project_id))
        return result.scalars().all()

    @staticmethod
    def _format_chars(chars) -> str:
        if not chars:
            return ""
        return "\n".join(
            f"- {c.name}（{c.role_type}，{c.identity or '未知'}）" for c in chars
        )

    @staticmethod
    def _format_world_summary(world_items) -> str:
        if not world_items:
            return ""
        return "\n".join(
            f"- [{w.category}] {w.title}: {(w.content or '')[:80]}" for w in world_items
        )

    @staticmethod
    def _format_world_list(world_items) -> str:
        if not world_items:
            return ""
        return "\n".join(
            f"- [{w.category}] {w.title}: {(w.content or '')[:100]}" for w in world_items
        )

    @staticmethod
    def extract_json(text: str) -> dict:
        """从 AI 返回文本中提取 JSON"""
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        match = re.search(r"```(?:json)?\s*\n?(\{.*?\})\s*```", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        match = re.search(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
        raise ValueError(f"AI返回内容无法解析为JSON: {text[:200]}")


# 全局实例
ai_suggest_service = AISuggestService()
