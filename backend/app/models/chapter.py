"""章节模型"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from app.core.database import Base


class Chapter(Base):
    """章节"""
    __tablename__ = "chapters"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    volume_number = Column(Integer, default=1, comment="卷号")
    chapter_number = Column(Integer, nullable=False, comment="章节号")
    title = Column(String(200), comment="章节标题")
    content = Column(Text, comment="章节内容(Markdown)")
    word_count = Column(Integer, default=0, comment="字数")
    status = Column(String(20), default="draft", comment="状态: draft/writing/completed")
    blueprint = Column(Text, comment="章节蓝图(JSON)")
    notes = Column(Text, comment="创作笔记")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "project_id": self.project_id,
            "volume_number": self.volume_number,
            "chapter_number": self.chapter_number,
            "title": self.title,
            "word_count": self.word_count,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def to_dict_with_content(self):
        """包含内容的完整字典"""
        data = self.to_dict()
        data["content"] = self.content
        data["blueprint"] = self.blueprint
        data["notes"] = self.notes
        return data
