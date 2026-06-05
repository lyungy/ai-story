"""模板管理API"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models.template import Template
from app.core.logger import logger
from pydantic import BaseModel
from typing import Optional


class TemplateCreate(BaseModel):
    name: str
    category: str
    description: Optional[str] = None
    content: str
    is_system: bool = False
    sort_order: int = 0


class TemplateUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    content: Optional[str] = None
    sort_order: Optional[int] = None


class TemplateResponse(BaseModel):
    id: int
    name: str
    category: str
    description: Optional[str]
    content: str
    is_system: bool
    sort_order: int
    created_at: str
    updated_at: str
    
    class Config:
        from_attributes = True


router = APIRouter()


@router.get("/templates")
async def list_templates(
    category: Optional[str] = Query(None, description="按分类筛选"),
    db: AsyncSession = Depends(get_db)
):
    """获取模板列表"""
    query = select(Template)
    if category:
        query = query.where(Template.category == category)
    query = query.order_by(Template.sort_order, Template.id)
    
    result = await db.execute(query)
    templates = result.scalars().all()
    
    return [
        {
            "id": t.id,
            "name": t.name,
            "category": t.category,
            "description": t.description,
            "content": t.content,
            "is_system": t.is_system,
            "sort_order": t.sort_order,
            "created_at": str(t.created_at),
            "updated_at": str(t.updated_at)
        }
        for t in templates
    ]


@router.get("/templates/{template_id}")
async def get_template(
    template_id: int,
    db: AsyncSession = Depends(get_db)
):
    """获取单个模板"""
    result = await db.execute(select(Template).where(Template.id == template_id))
    template = result.scalar_one_or_none()
    
    if not template:
        raise HTTPException(status_code=404, detail="模板不存在")
    
    return {
        "id": template.id,
        "name": template.name,
        "category": template.category,
        "description": template.description,
        "content": template.content,
        "is_system": template.is_system,
        "sort_order": template.sort_order,
        "created_at": str(template.created_at),
        "updated_at": str(template.updated_at)
    }


@router.post("/templates")
async def create_template(
    data: TemplateCreate,
    db: AsyncSession = Depends(get_db)
):
    """创建模板"""
    template = Template(
        name=data.name,
        category=data.category,
        description=data.description,
        content=data.content,
        is_system=data.is_system,
        sort_order=data.sort_order
    )
    db.add(template)
    await db.commit()
    await db.refresh(template)
    
    logger.info(f"✅ 模板创建成功: {template.name}")
    
    return {
        "id": template.id,
        "name": template.name,
        "category": template.category,
        "message": "模板创建成功"
    }


@router.put("/templates/{template_id}")
async def update_template(
    template_id: int,
    data: TemplateUpdate,
    db: AsyncSession = Depends(get_db)
):
    """更新模板"""
    result = await db.execute(select(Template).where(Template.id == template_id))
    template = result.scalar_one_or_none()
    
    if not template:
        raise HTTPException(status_code=404, detail="模板不存在")
    
    if template.is_system:
        raise HTTPException(status_code=403, detail="系统模板不可修改")
    
    update_data = data.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(template, key, value)
    
    await db.commit()
    
    logger.info(f"✅ 模板更新成功: {template.name}")
    
    return {"message": "模板更新成功"}


@router.delete("/templates/{template_id}")
async def delete_template(
    template_id: int,
    db: AsyncSession = Depends(get_db)
):
    """删除模板"""
    result = await db.execute(select(Template).where(Template.id == template_id))
    template = result.scalar_one_or_none()
    
    if not template:
        raise HTTPException(status_code=404, detail="模板不存在")
    
    if template.is_system:
        raise HTTPException(status_code=403, detail="系统模板不可删除")
    
    await db.delete(template)
    await db.commit()
    
    logger.info(f"✅ 模板删除成功: {template.name}")
    
    return {"message": "模板删除成功"}


@router.get("/template-categories")
async def list_categories():
    """获取模板分类列表"""
    return {
        "categories": [
            {"value": "worldbuilding", "label": "世界观模板"},
            {"value": "character", "label": "角色模板"},
            {"value": "outline", "label": "大纲模板"},
            {"value": "style", "label": "风格指南"},
            {"value": "workflow", "label": "工作流模板"},
            {"value": "prompt", "label": "Prompt模板"},
        ]
    }
