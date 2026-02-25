"""
长期记忆服务：写入（含事实冲突处理、可选分类）、相关性查询（含可选压缩）。
"""
from typing import List, Optional

from app.rag.embedding import BGE_M3_DIM
from app.rag.search import _get_embedding_model

from . import memory_dao
from .conflict import find_potential_conflicts, resolve_conflicts
from .memory_vector_store import UserMemoryVectorStore
from .summarizer import classify_memory, compress_memories_llm, summarize_dialogue_for_memory

_vector_store: Optional[UserMemoryVectorStore] = None


def _get_vector_store() -> UserMemoryVectorStore:
    global _vector_store
    if _vector_store is None:
        _vector_store = UserMemoryVectorStore(dim=BGE_M3_DIM)
        _vector_store.create_collection_if_not_exists()
    return _vector_store


def add_memory(
    user_id: str,
    content: str,
    session_id: Optional[str] = None,
    category: Optional[str] = None,
    resolve_conflict: bool = True,
    auto_classify: bool = False,
) -> Optional[int]:
    """
    写入一条长期记忆。若开启 resolve_conflict，会先检索高相似度旧记忆并标记为已取代。
    user_id 为 open_id。category 可传 preference/fact/event/other；若为 None 且 auto_classify=True 则用 LLM 自动分类。
    返回新记忆的 id，失败返回 None。
    """
    if not user_id or not (content or "").strip():
        return None
    content = content.strip()
    if category is None and auto_classify:
        category = classify_memory(content)
    model = _get_embedding_model()
    vectors = model.encode(content)
    if not vectors:
        return None
    vec = vectors[0]
    store = _get_vector_store()

    if resolve_conflict:
        old_ids = find_potential_conflicts(user_id, vec, store)
        if old_ids:
            new_id = memory_dao.insert(user_id, content, session_id, category)
            if new_id is not None:
                store.insert(new_id, user_id, content, vec, session_id)
                resolve_conflicts(user_id, new_id, old_ids)
            return new_id
    new_id = memory_dao.insert(user_id, content, session_id, category)
    if new_id is not None:
        store.insert(new_id, user_id, content, vec, session_id)
    return new_id


def save_turn_memory(
    user_id: str,
    session_id: Optional[str],
    dialogue_text: str,
) -> None:
    """
    将本段多轮对话摘要后写入长期记忆。由对话图在每轮回复后自动调用，不依赖模型决策。
    若 user_id 为空或摘要为空则跳过；异常时静默忽略，不影响主流程。
    """
    if not (user_id or "").strip() or not (dialogue_text or "").strip():
        return
    try:
        summary = summarize_dialogue_for_memory(dialogue_text)
        if summary:
            add_memory(user_id.strip(), summary, (session_id or "").strip() or None, resolve_conflict=True)
    except Exception:
        pass


def get_relevant_memories(
    user_id: str,
    query: str,
    top_k: int = 5,
    category: Optional[str] = None,
    compress: bool = False,
    compress_threshold: int = 8,
    compress_max_bullets: int = 5,
) -> List[dict]:
    """
    按查询文本做相关性检索，只返回未失效的记忆。返回项含 id、content、category、created_at 等。
    category: 可选，只返回该分类的记忆。
    compress: 当召回条数超过 compress_threshold 时，用 LLM 压缩成一段摘要再返回（返回单条含压缩内容）。
    """
    if not user_id:
        return []
    query = (query or "").strip() or "用户"
    model = _get_embedding_model()
    vectors = model.encode(query)
    if not vectors:
        return []
    store = _get_vector_store()
    store.load_collection()
    candidate_k = max(top_k * 2, 10) if compress else max(top_k * 2, 10)
    hits = store.search(vectors[0], user_id=user_id, top_k=candidate_k)
    ids = [h["id"] for h in hits]
    rows = memory_dao.get_by_ids(ids, user_id, category=category)
    id_to_row = {r["id"]: r for r in rows}
    ordered = [id_to_row[id_] for id_ in ids if id_ in id_to_row]

    if compress and len(ordered) > compress_threshold:
        summary = compress_memories_llm(ordered, max_bullets=compress_max_bullets)
        return [{"content": summary, "compressed": True}]
    return ordered[:top_k]


def format_memories_for_prompt(memories: List[dict]) -> str:
    """将记忆列表格式化为可注入 prompt 的字符串。"""
    if not memories:
        return ""
    lines = [m.get("content", "").strip() for m in memories if m.get("content")]
    return "\n".join(lines) if lines else ""


class LongTermMemoryService:
    """长期记忆服务门面，便于依赖注入或单例使用。"""

    def add(
        self,
        user_id: str,
        content: str,
        session_id: Optional[str] = None,
        category: Optional[str] = None,
        resolve_conflict: bool = True,
        auto_classify: bool = False,
    ) -> Optional[int]:
        return add_memory(user_id, content, session_id, category, resolve_conflict, auto_classify)

    def get_relevant(
        self,
        user_id: str,
        query: str,
        top_k: int = 5,
        category: Optional[str] = None,
        compress: bool = False,
        compress_threshold: int = 8,
        compress_max_bullets: int = 5,
    ) -> List[dict]:
        return get_relevant_memories(
            user_id, query, top_k,
            category=category,
            compress=compress,
            compress_threshold=compress_threshold,
            compress_max_bullets=compress_max_bullets,
        )

    def format_for_prompt(self, memories: List[dict]) -> str:
        return format_memories_for_prompt(memories)


long_term_memory_service = LongTermMemoryService()
