"""
用户长期记忆：MySQL 持久化 + Milvus 向量检索，支持事实冲突检测与相关性查询。
"""
from .service import long_term_memory_service

__all__ = ["long_term_memory_service"]
