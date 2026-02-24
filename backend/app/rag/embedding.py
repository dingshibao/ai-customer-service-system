"""
使用配置的 Embedding 模型（如 BAAI/bge-m3）将文本转为向量。
基于 sentence-transformers，避免 FlagEmbedding 与新版 transformers 的兼容问题。
"""
from typing import List, Union

# BGE-M3 稠密向量维度
BGE_M3_DIM = 1024


class EmbeddingModel:
    """封装 sentence_transformers SentenceTransformer（支持 BAAI/bge-m3），返回稠密向量列表。"""

    def __init__(self, model_name: str = "BAAI/bge-m3"):
        self.model_name = model_name
        self._model = None

    def _lazy_load(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.model_name)

    @property
    def dimension(self) -> int:
        return BGE_M3_DIM

    def encode(
        self,
        texts: Union[str, List[str]],
        batch_size: int = 32,
        max_length: int = 512,
    ) -> List[List[float]]:
        """
        将文本编码为稠密向量。单条或列表均可。
        """
        self._lazy_load()
        if isinstance(texts, str):
            texts = [texts]
        if not texts:
            return []
        # sentence_transformers 返回 numpy (n, dim)，转为 list of list
        emb = self._model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=False,
            normalize_embeddings=True,
        )
        if hasattr(emb, "tolist"):
            if emb.ndim == 1:
                return [emb.tolist()]
            return [row.tolist() for row in emb]
        return list(emb)
