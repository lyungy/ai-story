"""Prompt组装服务 - 将模板与数据组装成完整的AI提示词"""
import asyncio
from typing import Optional
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import async_session
from app.models import (
    Project, Chapter, Character, WorldBuilding, 
    PlotProgress, Foreshadowing, VolumeSummary
)
from app.models.template import Template
from app.core.logger import logger


class PromptAssembler:
    """Prompt组装服务"""
    
    # ==================== 公共方法 ====================
    
    async def assemble_chapter_prompt(
        self,
        project_id: int,
        chapter_id: int,
        user_input: str = "",
        template_id: Optional[int] = None,
    ) -> dict:
        """
        组装章节写作Prompt
        
        Args:
            project_id: 项目ID
            chapter_id: 章节ID
            user_input: 用户补充要求
            template_id: 可选的Prompt模板ID
            
        Returns:
            {
                "system": "系统提示词",
                "user": "用户提示词",
                "metadata": { 元数据 }
            }
        """
        logger.info(f"🔧 开始组装Prompt: project={project_id}, chapter={chapter_id}")
        
        async with async_session() as db:
            # 并行获取所有数据
            results = await asyncio.gather(
                self._get_project(db, project_id),
                self._get_chapter(db, chapter_id),
                self._get_characters(db, project_id),
                self._get_worldbuilding(db, project_id),
                self._get_plot_progress(db, project_id, limit=3),
                self._get_active_foreshadowing(db, project_id),
                self._get_style_guide(db, project_id),
                self._get_volume_summary(db, project_id),
            )
            
            project, chapter, characters, worldbuilding, \
            plot_progress, foreshadowing, style_guide, volume_summary = results
            
            # 获取上一章结尾
            last_ending = await self._get_last_chapter_ending(
                db, project_id, chapter.chapter_number
            )
            
            # 获取模板（如果指定）
            template_content = None
            if template_id:
                template_content = await self._get_template(db, template_id)
        
        # 组装Prompt
        system_prompt = self._build_system_prompt(project, style_guide)
        user_prompt = self._build_user_prompt(
            project=project,
            chapter=chapter,
            characters=characters,
            worldbuilding=worldbuilding,
            plot_progress=plot_progress,
            foreshadowing=foreshadowing,
            last_ending=last_ending,
            style_guide=style_guide,
            volume_summary=volume_summary,
            user_input=user_input,
            template_content=template_content,
        )
        
        # 计算元数据
        metadata = {
            "token_estimate": len(user_prompt) // 2,  # 粗略估算
            "char_count": len(user_prompt),
            "included_sections": [],
        }
        
        if worldbuilding:
            metadata["included_sections"].append("worldbuilding")
        if characters:
            metadata["included_sections"].append("characters")
        if plot_progress:
            metadata["included_sections"].append("plot_progress")
        if foreshadowing:
            metadata["included_sections"].append("foreshadowing")
        if last_ending:
            metadata["included_sections"].append("last_ending")
        if chapter.blueprint:
            metadata["included_sections"].append("blueprint")
        if style_guide:
            metadata["included_sections"].append("style_guide")
        
        logger.info(f"✅ Prompt组装完成: {metadata['char_count']} 字符, "
                    f"约 {metadata['token_estimate']} tokens")
        
        return {
            "system": system_prompt,
            "user": user_prompt,
            "metadata": metadata,
        }
    
    # ==================== 数据获取方法 ====================
    
    async def _get_project(self, db: AsyncSession, project_id: int) -> Project:
        """获取项目信息"""
        result = await db.execute(
            select(Project).where(Project.id == project_id)
        )
        project = result.scalar_one_or_none()
        if not project:
            raise ValueError(f"项目不存在: {project_id}")
        return project
    
    async def _get_chapter(self, db: AsyncSession, chapter_id: int) -> Chapter:
        """获取章节信息"""
        result = await db.execute(
            select(Chapter).where(Chapter.id == chapter_id)
        )
        chapter = result.scalar_one_or_none()
        if not chapter:
            raise ValueError(f"章节不存在: {chapter_id}")
        return chapter
    
    async def _get_characters(
        self, db: AsyncSession, project_id: int
    ) -> list[Character]:
        """获取项目的所有角色"""
        result = await db.execute(
            select(Character)
            .where(Character.project_id == project_id)
            .order_by(Character.role_type, Character.id)
        )
        return list(result.scalars().all())
    
    async def _get_worldbuilding(
        self, db: AsyncSession, project_id: int
    ) -> list[WorldBuilding]:
        """获取世界观设定"""
        result = await db.execute(
            select(WorldBuilding)
            .where(WorldBuilding.project_id == project_id)
            .order_by(WorldBuilding.is_core.desc(), WorldBuilding.id)
        )
        return list(result.scalars().all())
    
    async def _get_plot_progress(
        self, db: AsyncSession, project_id: int, limit: int = 3
    ) -> list[PlotProgress]:
        """获取最近的情节进展"""
        result = await db.execute(
            select(PlotProgress)
            .where(PlotProgress.project_id == project_id)
            .order_by(desc(PlotProgress.created_at))
            .limit(limit)
        )
        items = list(result.scalars().all())
        items.reverse()  # 按时间正序
        return items
    
    async def _get_active_foreshadowing(
        self, db: AsyncSession, project_id: int
    ) -> list[Foreshadowing]:
        """获取活跃的伏笔"""
        result = await db.execute(
            select(Foreshadowing)
            .where(Foreshadowing.project_id == project_id)
            .where(Foreshadowing.status == 'active')
            .order_by(Foreshadowing.code)
        )
        return list(result.scalars().all())
    
    async def _get_style_guide(
        self, db: AsyncSession, project_id: int
    ) -> Optional[WorldBuilding]:
        """获取风格指南（从世界观中查找）"""
        result = await db.execute(
            select(WorldBuilding)
            .where(WorldBuilding.project_id == project_id)
            .where(WorldBuilding.category == 'style')
        )
        return result.scalar_one_or_none()
    
    async def _get_volume_summary(
        self, db: AsyncSession, project_id: int
    ) -> Optional[VolumeSummary]:
        """获取最新的卷级摘要"""
        result = await db.execute(
            select(VolumeSummary)
            .where(VolumeSummary.project_id == project_id)
            .order_by(desc(VolumeSummary.volume_number))
            .limit(1)
        )
        return result.scalar_one_or_none()
    
    async def _get_last_chapter_ending(
        self, db: AsyncSession, project_id: int, current_chapter_number: int
    ) -> Optional[str]:
        """获取上一章的结尾内容（最后500字）"""
        if current_chapter_number <= 0:
            return None
            
        result = await db.execute(
            select(Chapter)
            .where(Chapter.project_id == project_id)
            .where(Chapter.chapter_number == current_chapter_number - 1)
        )
        chapter = result.scalar_one_or_none()
        
        if not chapter or not chapter.content:
            return None
        
        # 取最后500字
        ending = chapter.content[-500:]
        # 尝试在句号处截断
        for punct in ['。', '！', '？', '\n']:
            idx = ending.find(punct)
            if idx > 0:
                ending = ending[idx + 1:]
                break
        
        return ending.strip()
    
    async def _get_template(
        self, db: AsyncSession, template_id: int
    ) -> Optional[str]:
        """获取模板内容"""
        result = await db.execute(
            select(Template).where(Template.id == template_id)
        )
        template = result.scalar_one_or_none()
        return template.content if template else None
    
    # ==================== Prompt组装方法 ====================
    
    def _build_system_prompt(
        self, project: Project, style_guide: Optional[WorldBuilding] = None
    ) -> str:
        """组装系统提示词"""
        
        style_section = ""
        if style_guide and style_guide.content:
            # 提取风格指南的核心要点
            style_section = f"""

### 风格要求
{self._extract_style_summary(style_guide.content)}"""
        
        return f"""你是一位专业的小说写作助手，正在协助创作长篇小说《{project.name}》。

## 核心要求

1. **世界观一致性**：严格遵守世界观设定中的核心规则，不得违反
2. **角色一致性**：角色行为必须符合其性格特质、语言特征、当前状态
3. **情节连续性**：与已有情节保持连贯，不得产生矛盾
4. **伏笔管理**：按照伏笔追踪表执行埋设/回收操作
5. **质量要求**：内容生动、对话自然、节奏流畅{style_section}

## 输出格式

- 使用Markdown格式
- 章节标题格式：`# 第X章：标题`
- 对话格式：使用中文引号「」
- 场景转换使用空行分隔
- 如果需要记录创作笔记（伏笔操作、角色变化等），请在正文结束后用 `---` 分隔线单独列出，格式如下：
```
正文内容...

---

## 创作笔记
- 伏笔操作：...
- 角色变化：...
```"""
    
    def _build_user_prompt(
        self,
        project: Project,
        chapter: Chapter,
        characters: list[Character],
        worldbuilding: list[WorldBuilding],
        plot_progress: list[PlotProgress],
        foreshadowing: list[Foreshadowing],
        last_ending: Optional[str],
        style_guide: Optional[WorldBuilding],
        volume_summary: Optional[VolumeSummary],
        user_input: str,
        template_content: Optional[str],
    ) -> str:
        """组装用户提示词"""
        
        sections = []
        
        # 一、世界观核心规则
        worldbuilding_section = self._build_worldbuilding_section(worldbuilding)
        if worldbuilding_section:
            sections.append(worldbuilding_section)
        
        # 二、卷级摘要（如果有）
        if volume_summary and volume_summary.summary:
            sections.append(f"""## 二、卷级背景

**第{volume_summary.volume_number}卷：{volume_summary.title or '未命名'}**
章节范围：{volume_summary.chapter_range or '未设置'}

{volume_summary.summary}""")
        
        # 三、相关角色状态
        character_section = self._build_character_section(characters)
        if character_section:
            sections.append(character_section)
        
        # 四、情节进展
        progress_section = self._build_progress_section(plot_progress)
        if progress_section:
            sections.append(progress_section)
        
        # 五、伏笔状态
        foreshadowing_section = self._build_foreshadowing_section(foreshadowing)
        if foreshadowing_section:
            sections.append(foreshadowing_section)
        
        # 六、上一章结尾
        if last_ending:
            sections.append(f"""## 六、上一章结尾

> 用于保持连贯性，请从这里自然衔接

{last_ending}""")
        
        # 七、本章蓝图
        blueprint_section = self._build_blueprint_section(chapter)
        if blueprint_section:
            sections.append(blueprint_section)
        
        # 八、用户补充要求
        if user_input:
            sections.append(f"""## 八、用户补充要求

{user_input}""")
        
        # 组装最终Prompt
        header = f"请为《{project.name}》创作第{chapter.chapter_number}章"
        if chapter.title:
            header += f"：{chapter.title}"
        header += "的内容。"
        
        return header + "\n\n" + "\n\n---\n\n".join(sections)
    
    # ==================== 段落组装方法 ====================
    
    def _build_worldbuilding_section(
        self, worldbuilding: list[WorldBuilding]
    ) -> str:
        """组装世界观段落"""
        if not worldbuilding:
            return ""
        
        # 分离核心规则和其他设定
        core_rules = [w for w in worldbuilding if w.is_core]
        other_items = [w for w in worldbuilding if not w.is_core]
        
        section = "## 一、世界观设定\n\n"
        
        if core_rules:
            section += "### 核心规则（不可违反）\n\n"
            for item in core_rules:
                section += f"**{item.title}**\n{item.content}\n\n"
        
        if other_items:
            section += "### 其他设定\n\n"
            for item in other_items[:3]:  # 限制数量
                section += f"**{item.title}**：{item.content[:200]}\n\n"
        
        return section.strip()
    
    def _build_character_section(self, characters: list[Character]) -> str:
        """组装角色段落"""
        if not characters:
            return ""
        
        section = "## 二、相关角色状态\n\n"
        
        for char in characters[:5]:  # 限制角色数量
            section += f"### {char.name}\n"
            section += f"- **身份**：{char.identity or '未设置'}\n"
            section += f"- **类型**：{self._get_role_type_label(char.role_type)}\n"
            
            if char.age:
                section += f"- **年龄**：{char.age}\n"
            if char.profile:
                # 截取前200字
                profile_preview = char.profile[:200]
                if len(char.profile) > 200:
                    profile_preview += "..."
                section += f"- **简介**：{profile_preview}\n"
            
            section += "\n"
        
        return section.strip()
    
    def _build_progress_section(
        self, plot_progress: list[PlotProgress]
    ) -> str:
        """组装情节进展段落"""
        if not plot_progress:
            return ""
        
        section = "## 三、情节进展（最近章节）\n\n"
        section += "| 章节 | 核心事件 | 情绪基调 |\n"
        section += "|------|----------|----------|\n"
        
        for p in plot_progress:
            chapter_ref = f"第{p.chapter_id}章"  # 这里可能需要关联查询获取章节号
            event = p.core_event or "-"
            mood = p.mood or "-"
            section += f"| {chapter_ref} | {event} | {mood} |\n"
        
        return section.strip()
    
    def _build_foreshadowing_section(
        self, foreshadowing: list[Foreshadowing]
    ) -> str:
        """组装伏笔段落"""
        if not foreshadowing:
            return ""
        
        section = "## 四、伏笔状态（待回收）\n\n"
        section += "| 编码 | 描述 | 类型 | 预计回收 |\n"
        section += "|------|------|------|----------|\n"
        
        for f in foreshadowing:
            code = f.code
            desc = f.description or "-"
            ftype = f.foreshadowing_type or "-"
            recycle = f.expected_recycle or "-"
            section += f"| {code} | {desc} | {ftype} | {recycle} |\n"
        
        return section.strip()
    
    def _build_blueprint_section(self, chapter: Chapter) -> str:
        """组装章节蓝图段落"""
        if not chapter.blueprint:
            return ""
        
        section = "## 七、本章蓝图\n\n"
        section += chapter.blueprint
        
        return section
    
    # ==================== 辅助方法 ====================
    
    def _get_role_type_label(self, role_type: str) -> str:
        """获取角色类型标签"""
        labels = {
            "main": "主角",
            "supporting": "配角",
            "minor": "龙套",
            "villain": "反派",
        }
        return labels.get(role_type, role_type or "未设置")
    
    def _extract_style_summary(self, style_content: str) -> str:
        """从风格指南中提取核心要点"""
        # 简单截取前300字
        if len(style_content) <= 300:
            return style_content
        return style_content[:300] + "..."


# 全局实例
prompt_assembler = PromptAssembler()
