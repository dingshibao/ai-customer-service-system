"""
知识库初始化模块：仅包含构建入口。
公共组件（切块、嵌入、向量存储与在线检索）均在 app.rag。
"""
from .build import build_knowledge_base, main

__all__ = ["build_knowledge_base", "main"]
