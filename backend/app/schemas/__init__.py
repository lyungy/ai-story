"""Pydantic Schemas"""
from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime


# ==================== 项目 Schemas ====================

class ProjectCreate(BaseModel):
    """创建项目"""
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    author: Optional[str] = None
    genre: Optional[str] = None
    target_word_count: int = 1000000


class ProjectUpdate(BaseModel):
    """更新项目"""
    name: Optional[str] = None
    description: Optional[str] = None
    author: Optional[str] = None
    genre: Optional[str] = None
    target_word_count: Optional[int] = None
    status: Optional[str] = None


class ProjectResponse(BaseModel):
    """项目响应"""
    id: int
    name: str
    description: Optional[str] = None
    author: Optional[str] = None
    genre: Optional[str] = None
    target_word_count: int
    status: str
    chapter_count: int = 0
    current_word_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ==================== 章节 Schemas ====================

class ChapterCreate(BaseModel):
    """创建章节"""
    volume_number: int = 1
    chapter_number: int
    title: Optional[str] = None
    content: Optional[str] = None
    blueprint: Optional[str] = None


class ChapterUpdate(BaseModel):
    """更新章节"""
    title: Optional[str] = None
    content: Optional[str] = None
    status: Optional[str] = None
    blueprint: Optional[str] = None
    notes: Optional[str] = None


class ChapterResponse(BaseModel):
    """章节响应"""
    id: int
    project_id: int
    volume_number: int
    chapter_number: int
    title: Optional[str] = None
    word_count: int
    status: str
    blueprint: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ChapterDetailResponse(ChapterResponse):
    """章节详情响应"""
    content: Optional[str] = None
    blueprint: Optional[str] = None
    notes: Optional[str] = None
    notes: Optional[str] = None


# ==================== 角色 Schemas ====================

class CharacterCreate(BaseModel):
    """创建角色"""
    name: str = Field(..., min_length=1, max_length=100)
    role_type: str = "supporting"
    age: Optional[str] = None
    identity: Optional[str] = None
    profile: Optional[str] = None


class CharacterUpdate(BaseModel):
    """更新角色"""
    name: Optional[str] = None
    role_type: Optional[str] = None
    age: Optional[str] = None
    identity: Optional[str] = None
    profile: Optional[str] = None
    current_status: Optional[str] = None


class CharacterResponse(BaseModel):
    """角色响应"""
    id: int
    project_id: int
    name: str
    role_type: str
    age: Optional[str] = None
    identity: Optional[str] = None
    profile: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CharacterDetailResponse(CharacterResponse):
    """角色详情响应"""
    profile: Optional[str] = None
    current_status: Optional[str] = None


# ==================== AI Schemas ====================

class AIGenerateRequest(BaseModel):
    """AI生成请求"""
    provider: Optional[str] = Field(None, description="AI提供商名称（为空则用默认）")
    model: Optional[str] = Field(None, description="模型ID（为空则用默认）")
    prompt: str = Field(..., description="提示词")
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None


class AIChapterRequest(BaseModel):
    """AI章节生成请求"""
    provider: str
    model: str
    include_context: bool = True
    context_types: list[str] = ["world_rules", "characters", "plot", "foreshadowing"]


class AIChapterGenerateRequest(BaseModel):
    """AI章节生成请求（使用完整Prompt组装）"""
    project_id: int = Field(..., description="项目ID")
    chapter_id: int = Field(..., description="章节ID")
    provider: str = Field(..., description="AI提供商名称")
    model: str = Field(..., description="模型ID")
    user_input: Optional[str] = Field(None, description="用户补充要求")
    template_id: Optional[int] = Field(None, description="Prompt模板ID")
    preview_only: bool = Field(False, description="仅预览Prompt不生成")
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None


class AIPromptPreview(BaseModel):
    """AI Prompt预览响应"""
    system: str
    user: str
    metadata: dict


# ==================== 通用 Schemas ====================

class ApiResponse(BaseModel):
    """通用API响应"""
    success: bool = True
    message: str = "ok"
    data: Optional[dict] = None


class PaginatedResponse(BaseModel):
    """分页响应"""
    items: list
    total: int
    page: int = 1
    page_size: int = 20
