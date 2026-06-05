"""日志模块"""
import sys
from loguru import logger

# 移除默认处理器
logger.remove()

# 控制台输出（带颜色）
logger.add(
    sys.stdout,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <7}</level> | <cyan>{message}</cyan>",
    level="INFO",
    colorize=True
)

__all__ = ["logger"]
