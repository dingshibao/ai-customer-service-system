"""
日志配置：统一格式、级别与输出（控制台 + 可选文件）
"""
import logging
import sys
from pathlib import Path

from app.core.config import settings


def setup_logging() -> None:
    """根据 settings 配置根日志与 app 日志。应用启动时调用一次即可。"""
    level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    log_format = (
        "%(asctime)s | %(levelname)-8s | %(name)s | %(filename)s:%(lineno)d | %(message)s"
    )
    date_format = "%Y-%m-%d %H:%M:%S"

    # 根 logger
    root = logging.getLogger()
    root.setLevel(level)
    # 避免重复添加 handler（例如 reload 时）
    if root.handlers:
        for h in root.handlers[:]:
            root.removeHandler(h)

    # 控制台
    console = logging.StreamHandler(sys.stdout)
    console.setLevel(level)
    console.setFormatter(logging.Formatter(log_format, datefmt=date_format))
    root.addHandler(console)

    # 可选：写文件
    if settings.LOG_FILE and settings.LOG_FILE.strip():
        path = Path(settings.LOG_FILE.strip())
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            file_handler = logging.FileHandler(path, encoding="utf-8")
            file_handler.setLevel(level)
            file_handler.setFormatter(logging.Formatter(log_format, datefmt=date_format))
            root.addHandler(file_handler)
        except OSError:
            root.warning("无法创建日志文件 %s，仅输出到控制台", path)

    # 应用内建议用 get_logger(__name__)
    logging.getLogger("app").setLevel(level)
    logging.getLogger("uvicorn").setLevel(logging.INFO)


def get_logger(name: str) -> logging.Logger:
    """获取带命名空间的 logger，便于按模块区分。"""
    return logging.getLogger(name)
