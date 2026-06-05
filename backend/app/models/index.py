"""索引模型"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey
from app.core.database import Base


class WorldBuilding(Base):
    """世界观设定"""
    __tablename__ = "worldbuilding"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    category = Column(String(50), nullable=False, comment="分类: rules/locations/items/history/tech")
    title = Column(String(200), nullable=False, comment="标题")
    content = Column(Text, comment="内容(Markdown)")
    is_core = Column(Boolean, default=False, comment="是否核心设定")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "project_id": self.project_id,
            "category": self.category,
            "title": self.title,
            "content": self.content,
            "is_core": self.is_core,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class PlotProgress(Base):
    """情节进展"""
    __tablename__ = "plot_progress"

    id = Column(Integer, primary_key=True, autoincrement=True)
    chapter_id = Column(Integer, ForeignKey("chapters.id"), nullable=False, unique=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    core_event = Column(Text, comment="核心事件")
    plot_status = Column(Text, comment="情节线状态(JSON)")
    character_changes = Column(Text, comment="角色变化(JSON)")
    foreshadowing_ops = Column(Text, comment="伏笔操作(JSON)")
    mood = Column(String(100), comment="情绪基调")
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "chapter_id": self.chapter_id,
            "project_id": self.project_id,
            "core_event": self.core_event,
            "plot_status": self.plot_status,
            "character_changes": self.character_changes,
            "foreshadowing_ops": self.foreshadowing_ops,
            "mood": self.mood,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Foreshadowing(Base):
    """伏笔"""
    __tablename__ = "foreshadowing"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    code = Column(String(20), nullable=False, comment="编号: F01, F02...")
    description = Column(Text, comment="描述")
    foreshadowing_type = Column(String(20), comment="类型: 线索/暗示/铺垫/悬念/氛围")
    plot_line = Column(String(50), comment="情节线: 主线/支线A/支线B...")
    setup_chapter_id = Column(Integer, ForeignKey("chapters.id"), comment="埋设章节")
    expected_recycle = Column(String(100), comment="预计回收范围")
    actual_recycle_chapter_id = Column(Integer, ForeignKey("chapters.id"), comment="实际回收章节")
    status = Column(String(20), default="planned", comment="状态: planned/setup/recycled/abandoned")
    related_characters = Column(Text, comment="关联角色(JSON)")
    notes = Column(Text, comment="备注")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "project_id": self.project_id,
            "code": self.code,
            "description": self.description,
            "foreshadowing_type": self.foreshadowing_type,
            "plot_line": self.plot_line,
            "setup_chapter_id": self.setup_chapter_id,
            "expected_recycle": self.expected_recycle,
            "actual_recycle_chapter_id": self.actual_recycle_chapter_id,
            "status": self.status,
            "related_characters": self.related_characters,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class VolumeSummary(Base):
    """卷级摘要"""
    __tablename__ = "volume_summaries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    volume_number = Column(Integer, nullable=False, comment="卷号")
    title = Column(String(200), comment="卷标题")
    chapter_range = Column(String(50), comment="章节范围")
    total_word_count = Column(Integer, default=0, comment="总字数")
    summary = Column(Text, comment="摘要(JSON)")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "project_id": self.project_id,
            "volume_number": self.volume_number,
            "title": self.title,
            "chapter_range": self.chapter_range,
            "total_word_count": self.total_word_count,
            "summary": self.summary,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
