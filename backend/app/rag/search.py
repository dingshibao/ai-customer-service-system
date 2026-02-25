"""
知识库检索入口：按业务域做混合检索 + RRF 重排，返回拼接文本供 LLM 使用。
使用本包内 EmbeddingModel、MilvusKnowledgeStore（仅读）。
"""
# 混合检索：稠密路召回候选数 = top_k * CANDIDATE_MULTIPLE，经 RRF 后取 top_k
CANDIDATE_MULTIPLE = 4

_embedding_model = None
_milvus_store = None


def _get_embedding_model():
    global _embedding_model
    if _embedding_model is None:
        from app.rag.embedding import EmbeddingModel
        from app.core.config import settings
        model_name = getattr(settings, "EMBEDDING_MODEL", "BAAI/bge-m3")
        _embedding_model = EmbeddingModel(model_name=model_name)
    return _embedding_model


def _get_milvus_store():
    global _milvus_store
    if _milvus_store is None:
        from app.rag.milvus_store import MilvusKnowledgeStore
        _milvus_store = MilvusKnowledgeStore()
    return _milvus_store


def search_knowledge(query: str, domain: str, top_k: int = 3) -> str:
    """
    在指定业务域知识库中做混合检索（稠密 + 关键词）+ RRF 重排，返回拼接后的文本供 LLM 参考。
    domain: product / policy / process_faq / logistics
    """
    try:
        from app.rag.retrieval import hybrid_search_rrf

        model = _get_embedding_model()
        store = _get_milvus_store()
        q = query.strip() or "通用"
        vecs = model.encode(q)
        if not vecs:
            return "未检索到相关内容。"
        # 稠密路：多召回候选，供后续与关键词路做 RRF
        candidate_limit = max(top_k * CANDIDATE_MULTIPLE, top_k + 4)
        dense_hits = store.search(vecs[0], top_k=candidate_limit, domain=domain)
        if not dense_hits:
            return "未检索到相关内容。"
        # 混合检索 + RRF 重排后取 top_k
        hits = hybrid_search_rrf(dense_hits, query=q, top_k=top_k)
        if not hits:
            return "未检索到相关内容。"
        parts = []
        for h in hits:
            text = (h.get("content") if isinstance(h, dict) else getattr(h, "content", None)) or ""
            if isinstance(text, str) and text.strip():
                parts.append(text.strip())
        return "\n\n---\n\n".join(parts) if parts else "未检索到相关内容。"
    except Exception as e:
        return f"知识库检索暂时不可用：{e}"
