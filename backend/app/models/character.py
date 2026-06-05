"""角色模型"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey
from app.core.database import Base


class Character(Base):
    """角色"""
    __tablename__ = "characters"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    name = Column(String(100), nullable=False, comment="角色名称")
    role_type = Column(String(20), default="supporting", comment="类型: main/supporting/minor")
    age = Column(String(50), comment="年龄")
    identity = Column(String(200), comment="身份")
    profile = Column(Text, comment="完整档案(Markdown)")
    current_status = Column(Text, comment="当前状态(JSON)")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "project_id": self.project_id,
            "name": self.name,
            "role_type": self.role_type,
            "age": self.age,
            "identity": self.identity,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def to_dict_with_profile(self):
        """包含档案的完整字典"""
        data = self.to_dict()
        data["profile"] = self.profile
        data["current_status"] = self.current_status
        return data
