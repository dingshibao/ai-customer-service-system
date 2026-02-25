"""
用户长期记忆的 Milvus 向量存储：按 user_id 过滤、按相似度检索。
与 RAG 知识库共用同一 Embedding 维度与连接配置。
"""
import os
from typing import List, Optional

from pymilvus import (
    connections,
    db,
    Collection,
    CollectionSchema,
    FieldSchema,
    DataType,
    utility,
)

from app.rag.embedding import BGE_M3_DIM

COLLECTION_NAME = "user_memory"
MAX_USER_ID_LENGTH = 64
MAX_CONTENT_LENGTH = 4096
MAX_SESSION_ID_LENGTH = 64
CONNECT_TIMEOUT = 10


def _get_milvus_uri() -> str:
    host = os.getenv("Milvus_HOST", "localhost")
    port = os.getenv("Milvus_PORT", "19530")
    return f"http://{host}:{port}"


def _get_milvus_db_name() -> str:
    return os.getenv("Milvus_DATABASE", "default")


def _ensure_connection(uri: Optional[str] = None, db_name: Optional[str] = None):
    uri = uri or _get_milvus_uri()
    db_name = db_name if db_name is not None else _get_milvus_db_name()
    try:
        connections.connect(alias="default", uri=uri, timeout=CONNECT_TIMEOUT)
    except Exception:
        connections.connect(alias="default", uri=uri, timeout=CONNECT_TIMEOUT)
    if db_name and db_name != "default":
        db.using_database(db_name)


def _build_schema(dim: int = BGE_M3_DIM) -> CollectionSchema:
    fields = [
        FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=False),
        FieldSchema(name="user_id", dtype=DataType.VARCHAR, max_length=MAX_USER_ID_LENGTH),
        FieldSchema(name="content", dtype=DataType.VARCHAR, max_length=MAX_CONTENT_LENGTH),
        FieldSchema(name="session_id", dtype=DataType.VARCHAR, max_length=MAX_SESSION_ID_LENGTH),
        FieldSchema(name="vector", dtype=DataType.FLOAT_VECTOR, dim=dim),
    ]
    return CollectionSchema(fields=fields, description="User long-term memory by user_id")


class UserMemoryVectorStore:
    """用户长期记忆向量库：按 user_id 过滤检索，id 与 MySQL user_memory.id 一致。"""

    def __init__(self, collection_name: str = COLLECTION_NAME, dim: int = BGE_M3_DIM):
        self.collection_name = collection_name
        self.dim = dim
        self.uri = _get_milvus_uri()
        self.db_name = _get_milvus_db_name()
        _ensure_connection(self.uri, self.db_name)

    def _truncate(self, s: str, max_len: int) -> str:
        if not s:
            return ""
        if len(s) <= max_len:
            return s
        return s[: max_len - 3] + "..."

    def create_collection_if_not_exists(self) -> Collection:
        _ensure_connection(self.uri, self.db_name)
        if utility.has_collection(self.collection_name):
            return Collection(self.collection_name)
        schema = _build_schema(dim=self.dim)
        collection = Collection(
            name=self.collection_name,
            schema=schema,
            using="default",
        )
        collection.create_index(
            field_name="vector",
            index_params={
                "metric_type": "IP",
                "index_type": "IVF_FLAT",
                "params": {"nlist": 128},
            },
        )
        return collection

    def insert(self, memory_id: int, user_id: str, content: str, vector: List[float], session_id: Optional[str] = None) -> None:
        """插入一条记忆向量，memory_id 为 MySQL 主键。"""
        collection = Collection(self.collection_name)
        user_id = self._truncate(user_id, MAX_USER_ID_LENGTH)
        content = self._truncate(content, MAX_CONTENT_LENGTH)
        session_id = self._truncate(session_id or "", MAX_SESSION_ID_LENGTH)
        collection.insert([
            [memory_id],
            [user_id],
            [content],
            [session_id],
            [vector],
        ])
        collection.flush()

    def load_collection(self) -> None:
        collection = Collection(self.collection_name)
        collection.load()

    def search(
        self,
        query_vector: List[float],
        user_id: str,
        top_k: int = 10,
        output_fields: Optional[List[str]] = None,
    ) -> List[dict]:
        """按 user_id 过滤的向量检索，返回 id、content、distance 等。"""
        collection = Collection(self.collection_name)
        collection.load()
        output_fields = output_fields or ["id", "content", "session_id"]
        search_params = {"metric_type": "IP", "params": {"nprobe": 16}}
        # 避免 user_id 中含双引号导致 expr 错误
        safe_uid = user_id.replace('\\', '\\\\').replace('"', '\\"')
        expr = f'user_id == "{safe_uid}"'
        res = collection.search(
            data=[query_vector],
            anns_field="vector",
            param=search_params,
            limit=top_k,
            expr=expr,
            output_fields=output_fields,
        )
        hits = []
        for hits_per_query in res:
            for h in hits_per_query:
                hits.append({"id": h.id, "distance": h.distance, **h.entity})
        return hits
