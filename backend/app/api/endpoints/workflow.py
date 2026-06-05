"""引导式工作流API - 串联所有功能"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models import (
    Project, Chapter, Character, 
    WorldBuilding, Foreshadowing, PlotProgress,
    Template
)
from app.core.logger import logger
from pydantic import BaseModel
from typing import Optional, List


class WorkflowStep(BaseModel):
    step: int
    name: str
    description: str
    status: str  # pending, in_progress, completed, skipped
    data: Optional[dict] = None


class ProjectWorkflow(BaseModel):
    project_id: int
    project_name: str
    current_step: int
    total_steps: int
    steps: List[WorkflowStep]
    progress_percent: float


router = APIRouter()


def get_workflow_steps():
    """获取工作流步骤定义"""
    return [
        {
            "step": 1,
            "name": "项目基础设置",
            "key": "project_setup",
            "description": "创建项目，设置名称、类型、目标字数",
            "required": True,
            "next": "worldbuilding"
        },
        {
            "step": 2,
            "name": "世界观构建",
            "key": "worldbuilding",
            "description": "设定世界观规则、地点、组织、物品等",
            "required": True,
            "min_items": 1,
            "next": "characters"
        },
        {
            "step": 3,
            "name": "角色设计",
            "key": "characters",
            "description": "创建主要角色和配角，设定角色关系",
            "required": True,
            "min_items": 2,
            "next": "outline"
        },
        {
            "step": 4,
            "name": "故事大纲",
            "key": "outline",
            "description": "规划主线剧情、卷章结构、伏笔设计",
            "required": True,
            "next": "writing"
        },
        {
            "step": 5,
            "name": "章节创作",
            "key": "writing",
            "description": "逐章生成内容，支持AI辅助和人工编辑",
            "required": True,
            "next": "review"
        },
        {
            "step": 6,
            "name": "质量审核",
            "key": "review",
            "description": "一致性检查、伏笔回收检查、最终审核",
            "required": False,
            "next": "export"
        },
        {
            "step": 7,
            "name": "导出发布",
            "key": "export",
            "description": "导出为Markdown/JSON/TXT格式",
            "required": False,
            "next": None
        }
    ]


@router.get("/projects/{project_id}/workflow")
async def get_project_workflow(
    project_id: int,
    db: AsyncSession = Depends(get_db)
):
    """获取项目工作流状态"""
    # 获取项目
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    
    # 获取各阶段数据
    steps = get_workflow_steps()
    workflow_steps = []
    current_step = 1
    completed_steps = 0
    
    # 步骤1: 项目基础设置
    has_project = bool(project.name and project.genre)
    step1_status = "completed" if has_project else "pending"
    if step1_status == "completed":
        completed_steps += 1
        current_step = 2
    
    workflow_steps.append(WorkflowStep(
        step=1,
        name="项目基础设置",
        description="创建项目，设置名称、类型、目标字数",
        status=step1_status,
        data={
            "name": project.name,
            "genre": project.genre,
            "target_word_count": project.target_word_count,
            "description": project.description
        }
    ))
    
    # 步骤2: 世界观构建
    result = await db.execute(
        select(WorldBuilding).where(WorldBuilding.project_id == project_id)
    )
    world_items = result.scalars().all()
    has_world = len(world_items) >= 1
    step2_status = "completed" if has_world else ("in_progress" if current_step == 2 else "pending")
    if step2_status == "completed":
        completed_steps += 1
        if current_step <= 2:
            current_step = 3
    
    workflow_steps.append(WorkflowStep(
        step=2,
        name="世界观构建",
        description=f"设定世界观规则、地点、组织等 (当前: {len(world_items)}项)",
        status=step2_status,
        data={
            "items_count": len(world_items),
            "items": [
                {"id": w.id, "category": w.category, "title": w.title}
                for w in world_items[:5]  # 只返回前5个
            ]
        }
    ))
    
    # 步骤3: 角色设计
    result = await db.execute(
        select(Character).where(Character.project_id == project_id)
    )
    characters = result.scalars().all()
    has_characters = len(characters) >= 2
    step3_status = "completed" if has_characters else ("in_progress" if current_step == 3 else "pending")
    if step3_status == "completed":
        completed_steps += 1
        if current_step <= 3:
            current_step = 4
    
    workflow_steps.append(WorkflowStep(
        step=3,
        name="角色设计",
        description=f"创建主要角色和配角 (当前: {len(characters)}个)",
        status=step3_status,
        data={
            "characters_count": len(characters),
            "main_count": len([c for c in characters if c.role_type == "main"]),
            "characters": [
                {"id": c.id, "name": c.name, "role_type": c.role_type}
                for c in characters[:5]
            ]
        }
    ))
    
    # 步骤4: 故事大纲 (伏笔数量作为指标)
    result = await db.execute(
        select(Foreshadowing).where(Foreshadowing.project_id == project_id)
    )
    foreshadowing = result.scalars().all()
    has_outline = len(foreshadowing) >= 1
    step4_status = "completed" if has_outline else ("in_progress" if current_step == 4 else "pending")
    if step4_status == "completed":
        completed_steps += 1
        if current_step <= 4:
            current_step = 5
    
    workflow_steps.append(WorkflowStep(
        step=4,
        name="故事大纲",
        description=f"规划主线剧情、伏笔设计 (伏笔: {len(foreshadowing)}个)",
        status=step4_status,
        data={
            "has_outline": len(foreshadowing) > 0,
            "foreshadowing_count": len(foreshadowing)
        }
    ))
    
    # 步骤5: 章节创作
    result = await db.execute(
        select(Chapter).where(Chapter.project_id == project_id)
    )
    chapters = result.scalars().all()
    total_words = sum(ch.word_count or 0 for ch in chapters)
    target_words = project.target_word_count or 10000
    has_chapters = len(chapters) >= 1
    writing_progress = min(total_words / target_words * 100, 100) if target_words > 0 else 0
    
    step5_status = "completed" if writing_progress >= 100 else ("in_progress" if has_chapters else ("pending" if current_step <= 5 else "pending"))
    if step5_status == "completed":
        completed_steps += 1
        if current_step <= 5:
            current_step = 6
    elif step5_status == "in_progress":
        current_step = 5
    
    workflow_steps.append(WorkflowStep(
        step=5,
        name="章节创作",
        description=f"已写 {len(chapters)}章, {total_words}字 ({writing_progress:.1f}%)",
        status=step5_status,
        data={
            "chapters_count": len(chapters),
            "total_words": total_words,
            "target_words": target_words,
            "progress_percent": round(writing_progress, 1)
        }
    ))
    
    # 步骤6: 质量审核
    result = await db.execute(
        select(PlotProgress).where(PlotProgress.project_id == project_id)
    )
    plot_progress = result.scalars().all()
    has_review = len(plot_progress) >= len(chapters) and len(chapters) > 0
    step6_status = "completed" if has_review else ("in_progress" if current_step == 6 else "pending")
    if step6_status == "completed":
        completed_steps += 1
        current_step = 7
    
    workflow_steps.append(WorkflowStep(
        step=6,
        name="质量审核",
        description=f"一致性检查、情节进展记录 ({len(plot_progress)}/{len(chapters)}章已记录)",
        status=step6_status,
        data={
            "plot_progress_count": len(plot_progress),
            "chapters_count": len(chapters),
            "coverage_percent": round(len(plot_progress) / len(chapters) * 100, 1) if len(chapters) > 0 else 0
        }
    ))
    
    # 步骤7: 导出发布
    step7_status = "pending"
    workflow_steps.append(WorkflowStep(
        step=7,
        name="导出发布",
        description="导出为Markdown/JSON/TXT格式",
        status=step7_status,
        data={}
    ))
    
    # 计算总进度
    progress_percent = round(completed_steps / len(steps) * 100, 1)
    
    return ProjectWorkflow(
        project_id=project_id,
        project_name=project.name,
        current_step=current_step,
        total_steps=len(steps),
        steps=workflow_steps,
        progress_percent=progress_percent
    )


@router.get("/workflow/guide")
async def get_workflow_guide():
    """获取工作流指导说明"""
    return {
        "title": "小说创作工作流",
        "description": "按照以下步骤完成你的小说创作",
        "steps": get_workflow_steps(),
        "tips": [
            "建议按顺序完成每个步骤",
            "每个步骤都可以随时返回修改",
            "AI会在合适时机提供辅助建议",
            "完成前置步骤后，后续步骤会自动解锁"
        ]
    }


class QuickStartRequest(BaseModel):
    name: str
    genre: str
    description: Optional[str] = ""
    target_word_count: int = 10000
    use_template: bool = True


@router.post("/workflow/quick-start")
async def quick_start(
    data: QuickStartRequest,
    db: AsyncSession = Depends(get_db)
):
    """快速开始 - 一键创建项目并初始化模板"""
    
    # 1. 创建项目
    project = Project(
        name=data.name,
        genre=data.genre,
        description=data.description,
        target_word_count=data.target_word_count
    )
    db.add(project)
    await db.flush()
    
    logger.info(f"✅ 项目创建成功: {project.name}")
    
    # 2. 如果选择使用模板，复制系统模板内容
    template_items = []
    if data.use_template:
        # 获取世界观模板
        result = await db.execute(
            select(Template)
            .where(Template.category == "worldbuilding")
            .where(Template.is_system == True)
            .limit(1)
        )
        world_template = result.scalar_one_or_none()
        
        if world_template:
            world = WorldBuilding(
                project_id=project.id,
                category="template",
                title="世界观设定",
                content=world_template.content,
                is_core=True
            )
            db.add(world)
            template_items.append("worldbuilding")
        
        # 获取角色模板
        result = await db.execute(
            select(Template)
            .where(Template.category == "character")
            .where(Template.is_system == True)
            .limit(1)
        )
        char_template = result.scalar_one_or_none()
        
        if char_template:
            # 创建主角占位
            character = Character(
                project_id=project.id,
                name="主角",
                role_type="main",
                profile=char_template.content
            )
            db.add(character)
            template_items.append("character")
    
    await db.commit()
    await db.refresh(project)
    
    return {
        "success": True,
        "project_id": project.id,
        "project_name": project.name,
        "templates_applied": template_items,
        "next_step": 2,
        "next_action": "worldbuilding",
        "message": f"项目「{project.name}」创建成功！下一步：完善世界观设定"
    }


@router.get("/projects/{project_id}/workflow/next-action")
async def get_next_action(
    project_id: int,
    db: AsyncSession = Depends(get_db)
):
    """获取下一步建议操作"""
    # 获取工作流状态
    workflow = await get_project_workflow(project_id, db)
    
    # 找到当前步骤
    current = None
    for step in workflow.steps:
        if step.status in ["pending", "in_progress"]:
            current = step
            break
    
    if not current:
        return {
            "completed": True,
            "message": "恭喜！所有步骤已完成",
            "action": "export"
        }
    
    # 生成下一步建议
    actions = {
        1: {
            "action": "setup_project",
            "title": "完善项目设置",
            "description": "设置项目名称、类型、目标字数",
            "link": f"/projects/{project_id}",
            "api": f"PUT /projects/{project_id}"
        },
        2: {
            "action": "add_worldbuilding",
            "title": "添加世界观设定",
            "description": "添加世界观规则、地点、组织等",
            "link": f"/projects/{project_id}/worldbuilding",
            "api": "POST /projects/{project_id}/worldbuilding",
            "suggestion": "建议至少添加1项核心世界观设定"
        },
        3: {
            "action": "add_characters",
            "title": "创建角色",
            "description": "创建主角和重要配角",
            "link": f"/projects/{project_id}/characters",
            "api": "POST /projects/{project_id}/characters",
            "suggestion": "建议至少创建2个角色（1主角1配角）"
        },
        4: {
            "action": "create_outline",
            "title": "规划故事大纲",
            "description": "设计主线剧情和伏笔",
            "link": f"/projects/{project_id}/outline",
            "api": "POST /projects/{project_id}/foreshadowing",
            "suggestion": "建议至少设计1条主线伏笔"
        },
        5: {
            "action": "write_chapters",
            "title": "开始章节创作",
            "description": "使用AI生成或手动编写章节",
            "link": f"/projects/{project_id}/chapters",
            "api": "POST /projects/{project_id}/chapters/generate",
            "suggestion": "建议先生成前几章，再逐步完善"
        },
        6: {
            "action": "review_quality",
            "title": "质量审核",
            "description": "检查一致性，记录情节进展",
            "link": f"/projects/{project_id}/consistency",
            "api": "POST /projects/{project_id}/consistency/check",
            "suggestion": "建议每写完一章都进行质量检查"
        },
        7: {
            "action": "export",
            "title": "导出作品",
            "description": "导出为Markdown/JSON/TXT格式",
            "link": f"/projects/{project_id}/export",
            "api": "POST /projects/{project_id}/export"
        }
    }
    
    action = actions.get(current.step, {})
    
    return {
        "current_step": current.step,
        "step_name": current.name,
        "status": current.status,
        "progress_percent": workflow.progress_percent,
        "action": action,
        "message": f"当前步骤: {current.name} - {current.description}"
    }
