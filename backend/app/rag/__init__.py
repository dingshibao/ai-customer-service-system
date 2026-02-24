"""
RAG 公共组件：切块、嵌入、向量存储；在线检索（混合检索 + RRF）。
供离线初始化（app.knowledge_base_init）与 Tool 层检索共用。
"""
from .chunker import chunk_markdown_file, collect_markdown_files, ChunkResult
from .embedding import EmbeddingModel, BGE_M3_DIM
from .milvus_store import MilvusKnowledgeStore
from .retrieval import rrf_fuse, keyword_rank, hybrid_search_rrf
from .search import search_knowledge

__all__ = [
    "chunk_markdown_file",
    "collect_markdown_files",
    "ChunkResult",
    "EmbeddingModel",
    "BGE_M3_DIM",
    "MilvusKnowledgeStore",
    "rrf_fuse",
    "keyword_rank",
    "hybrid_search_rrf",
    "search_knowledge",
]
