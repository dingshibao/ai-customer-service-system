"""
事实冲突检测与解决：新记忆与已有记忆语义相近时，将旧记忆标记为已被取代（新事实优先）。
"""
from typing import List

from . import memory_dao
from .memory_vector_store import UserMemoryVectorStore

# 相似度阈值：内积（归一化向量即余弦），高于此值视为同主题/可能冲突
CONFLICT_SIMILARITY_THRESHOLD = 0.85


def find_potential_conflicts(
    user_id: str,
    new_vector: List[float],
    vector_store: UserMemoryVectorStore,
    top_k: int = 5,
    threshold: float = CONFLICT_SIMILARITY_THRESHOLD,
) -> List[int]:
    """
    在已有记忆中检索与 new_vector 相似度 >= threshold 的项，返回其 id 列表（可能冲突）。
    """
    if not user_id or not new_vector:
        return []
    vector_store.load_collection()
    hits = vector_store.search(new_vector, user_id=user_id, top_k=top_k)
    return [h["id"] for h in hits if h.get("distance", 0) >= threshold]


def resolve_conflicts(
    user_id: str,
    new_memory_id: int,
    old_memory_ids: List[int],
) -> None:
    """将 old_memory_ids 中的记忆标记为已被 new_memory_id 取代。"""
    for mid in old_memory_ids:
        if mid != new_memory_id:
            memory_dao.mark_superseded(mid, new_memory_id, user_id)
