"""
混合检索与 RRF 重排：稠密向量检索结果 + 关键词排序，经 RRF 融合后取 top_k。
"""
import re
from typing import List, Dict, Any

# RRF 平滑常数，常用 60
RRF_K = 60


def _tokenize_for_keyword(text: str) -> List[str]:
    """简单分词：按非字母数字和连续中文切分，用于关键词匹配。"""
    if not text or not text.strip():
        return []
    # 保留中文、英文、数字，按空白和标点切分
    tokens = re.findall(r"[\u4e00-\u9fff]+|[a-zA-Z0-9]+", text.strip())
    return [t for t in tokens if len(t) > 0]


def rrf_fuse(ranked_lists: List[List[Any]], k: int = RRF_K) -> List[tuple[Any, float]]:
    """
    RRF（Reciprocal Rank Fusion）融合多路排序结果。
    每路 ranked_list 为有序的 id 列表（rank 1 在前）。
    返回 [(id, rrf_score), ...]，按 rrf_score 降序。
    """
    scores: Dict[Any, float] = {}
    for lst in ranked_lists:
        for rank_one_based, id_ in enumerate(lst, start=1):
            rrf_inc = 1.0 / (k + rank_one_based)
            scores[id_] = scores.get(id_, 0.0) + rrf_inc
    sorted_items = sorted(scores.items(), key=lambda x: -x[1])
    return sorted_items


def keyword_rank(hits: List[dict], query: str) -> List[dict]:
    """
    对 hits 按关键词匹配度重排（关键词出现次数之和，高者在前）。
    hits 需含 "id" 与 "content"。
    """
    if not query or not query.strip():
        return hits
    q_tokens = set(_tokenize_for_keyword(query))
    if not q_tokens:
        return hits

    def score(h: dict) -> int:
        content = (h.get("content") or "").strip()
        if not content:
            return 0
        tokens = _tokenize_for_keyword(content)
        return sum(1 for t in tokens if t in q_tokens)

    scored = [(h, score(h)) for h in hits]
    scored.sort(key=lambda x: -x[1])
    return [h for h, _ in scored]


def hybrid_search_rrf(
    dense_hits: List[dict],
    query: str,
    top_k: int,
    rrf_k: int = RRF_K,
) -> List[dict]:
    """
    混合检索 + RRF：稠密检索结果 dense_hits 与关键词排序结果融合后取 top_k。
    dense_hits 为向量检索得到的列表（含 id、content 等），按相似度已排序。
    """
    if not dense_hits:
        return []
    # 第一路：稠密检索顺序（按已有顺序的 id 列表）
    list_dense_ids = [h["id"] for h in dense_hits]
    # 第二路：按关键词重排后的 id 列表
    keyword_ordered = keyword_rank(dense_hits, query)
    list_keyword_ids = [h["id"] for h in keyword_ordered]
    # RRF 融合
    fused = rrf_fuse([list_dense_ids, list_keyword_ids], k=rrf_k)
    top_ids = [id_ for id_, _ in fused[:top_k]]
    # 按融合后的顺序返回 hit，保留完整内容
    id_to_hit = {h["id"]: h for h in dense_hits}
    return [id_to_hit[id_] for id_ in top_ids if id_ in id_to_hit]
