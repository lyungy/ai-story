"""初始化系统模板"""
import asyncio
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.database import engine, async_session, Base
from app.models.template import Template
from sqlalchemy import select
from pathlib import Path


# 模板目录
TEMPLATES_DIR = Path(__file__).parent.parent / "templates"


async def init_templates():
    """初始化系统模板"""
    print("🔄 正在初始化系统模板...")
    
    # 创建表
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async with async_session() as db:
        # 检查是否已有模板
        result = await db.execute(select(Template))
        if result.scalars().first():
            print("⚠️  模板已存在，跳过初始化")
            return
        
        # 定义系统模板
        templates = [
            # 世界观模板
            {
                "name": "世界观基础模板",
                "category": "worldbuilding",
                "description": "适用于所有类型小说的世界观设定框架",
                "file": "worldbuilding/world_template.md",
                "sort_order": 1
            },
            # 角色模板
            {
                "name": "角色档案模板",
                "category": "character",
                "description": "详细的角色设定档案模板",
                "file": "characters/character_template.md",
                "sort_order": 2
            },
            {
                "name": "角色名册模板",
                "category": "character",
                "description": "所有角色的快速查询文档",
                "file": "characters/roster.md",
                "sort_order": 3
            },
            # 大纲模板
            {
                "name": "故事大纲模板",
                "category": "outline",
                "description": "整体故事结构规划模板",
                "file": "plot/outline_template.md",
                "sort_order": 4
            },
            {
                "name": "章节蓝图模板",
                "category": "outline",
                "description": "单章详细规划模板",
                "file": "plot/chapter_blueprint_template.md",
                "sort_order": 5
            },
            # 风格指南
            {
                "name": "写作风格指南模板",
                "category": "style",
                "description": "定义叙事风格和语言规范",
                "file": "style/style_guide_template.md",
                "sort_order": 6
            },
            # 索引模板
            {
                "name": "情节进展追踪表",
                "category": "workflow",
                "description": "记录每章关键情节发展",
                "file": "indices/plot_progress_table.md",
                "sort_order": 7
            },
            {
                "name": "伏笔追踪表",
                "category": "workflow",
                "description": "管理伏笔的埋设与回收",
                "file": "indices/foreshadowing_tracker.md",
                "sort_order": 8
            },
            {
                "name": "角色状态索引",
                "category": "workflow",
                "description": "追踪角色状态变化",
                "file": "indices/character_status_index.md",
                "sort_order": 9
            },
            # Prompt模板
            {
                "name": "章节写作Prompt",
                "category": "prompt",
                "description": "AI生成章节内容的Prompt",
                "file": "prompts/chapter_writing_prompt.md",
                "sort_order": 10
            },
            {
                "name": "一致性检查Prompt",
                "category": "prompt",
                "description": "AI检查内容一致性的Prompt",
                "file": "prompts/consistency_check_prompt.md",
                "sort_order": 11
            },
        ]
        
        # 导入模板
        for tmpl in templates:
            file_path = TEMPLATES_DIR / tmpl["file"]
            
            if file_path.exists():
                content = file_path.read_text(encoding="utf-8")
                
                template = Template(
                    name=tmpl["name"],
                    category=tmpl["category"],
                    description=tmpl["description"],
                    content=content,
                    is_system=True,
                    sort_order=tmpl["sort_order"]
                )
                db.add(template)
                print(f"  ✅ 导入: {tmpl['name']}")
            else:
                print(f"  ⚠️  文件不存在: {tmpl['file']}")
        
        await db.commit()
    
    print("\n✅ 系统模板初始化完成!")


if __name__ == "__main__":
    asyncio.run(init_templates())
