"""
基于 Milvus 的向量存储：创建/删除集合、插入 chunk 向量与元数据、按 domain 过滤检索。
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

from .chunker import ChunkResult
from .embedding import BGE_M3_DIM


# 集合名（与 README 中「按业务域建索引」一致，此处用单集合 + domain 过滤，便于扩展为多集合）
DEFAULT_COLLECTION_NAME = "rag_knowledge"

# 标量字段最大长度
MAX_CONTENT_LENGTH = 65535
MAX_SOURCE_LENGTH = 512
MAX_SECTION_LENGTH = 1024
MAX_DOMAIN_LENGTH = 64


def _get_milvus_uri() -> str:
    host = os.getenv("Milvus_HOST", "localhost")
    port = os.getenv("Milvus_PORT", "19530")
    return f"http://{host}:{port}"


def _get_milvus_db_name() -> str:
    """知识库构建/检索使用的 Milvus 数据库名，来自环境变量 Milvus_DATABASE，默认 default。"""
    return os.getenv("Milvus_DATABASE", "default")


# 连接超时（秒），避免 Milvus 未启动时长时间挂起
CONNECT_TIMEOUT = 10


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
        FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
        FieldSchema(name="content", dtype=DataType.VARCHAR, max_length=MAX_CONTENT_LENGTH),
        FieldSchema(name="source", dtype=DataType.VARCHAR, max_length=MAX_SOURCE_LENGTH),
        FieldSchema(name="section", dtype=DataType.VARCHAR, max_length=MAX_SECTION_LENGTH),
        FieldSchema(name="domain", dtype=DataType.VARCHAR, max_length=MAX_DOMAIN_LENGTH),
        FieldSchema(name="vector", dtype=DataType.FLOAT_VECTOR, dim=dim),
    ]
    return CollectionSchema(fields=fields, description="RAG knowledge chunks by domain")


class MilvusKnowledgeStore:
    """
    知识库向量存储：连接 Milvus，创建/删除集合，插入 chunk，支持按 domain 检索。
    使用的数据库名由环境变量 Milvus_DATABASE 指定，未设置时为 default。
    """

    def __init__(
        self,
        collection_name: str = DEFAULT_COLLECTION_NAME,
        dim: int = BGE_M3_DIM,
        uri: Optional[str] = None,
        db_name: Optional[str] = None,
    ):
        self.collection_name = collection_name
        self.dim = dim
        self.uri = uri or _get_milvus_uri()
        self.db_name = db_name if db_name is not None else _get_milvus_db_name()
        _ensure_connection(self.uri, self.db_name)

    def _truncate(self, s: str, max_len: int) -> str:
        if len(s) <= max_len:
            return s
        return s[: max_len - 3] + "..."

    def drop_collection(self) -> None:
        """删除当前集合（重建前可调用）。"""
        _ensure_connection(self.uri)
        if utility.has_collection(self.collection_name):
            utility.drop_collection(self.collection_name)

    def create_collection_if_not_exists(self) -> Collection:
        """若集合不存在则创建，并创建向量索引。"""
        _ensure_connection(self.uri)
        if utility.has_collection(self.collection_name):
            return Collection(self.collection_name)
        schema = _build_schema(dim=self.dim)
        collection = Collection(
            name=self.collection_name,
            schema=schema,
            using="default",
        )
        # 向量索引：IVF_FLAT 适合中小规模；生产可改为 HNSW
        collection.create_index(
            field_name="vector",
            index_params={
                "metric_type": "IP",  # 内积，bge-m3 向量已归一化，等价余弦
                "index_type": "IVF_FLAT",
                "params": {"nlist": 128},
            },
        )
        return collection

    def insert_chunks(
        self,
        chunks: List[ChunkResult],
        vectors: List[List[float]],
    ) -> int:
        """
        将 chunk 与对应向量插入集合。content/source/section 超长会截断。
        """
        if not chunks or len(chunks) != len(vectors):
            return 0
        collection = Collection(self.collection_name)
        data = [
            [
                self._truncate(c.content, MAX_CONTENT_LENGTH)
                for c in chunks
            ],
            [self._truncate(c.source, MAX_SOURCE_LENGTH) for c in chunks],
            [self._truncate(c.section, MAX_SECTION_LENGTH) for c in chunks],
            [self._truncate(c.domain, MAX_DOMAIN_LENGTH) for c in chunks],
            vectors,
        ]
        res = collection.insert(data)
        collection.flush()
        return res.insert_count

    def load_collection(self) -> None:
        """将集合加载到内存以便检索。"""
        collection = Collection(self.collection_name)
        collection.load()

    def search(
        self,
        query_vector: List[float],
        top_k: int = 5,
        domain: Optional[str] = None,
        output_fields: Optional[List[str]] = None,
    ) -> List[dict]:
        """
        向量检索。可按 domain 过滤（如 product / policy / process_faq / logistics）。
        返回命中项的 content、source、section、domain 等。
        """
        collection = Collection(self.collection_name)
        collection.load()
        output_fields = output_fields or ["content", "source", "section", "domain"]
        search_params = {"metric_type": "IP", "params": {"nprobe": 16}}
        expr = f'domain == "{domain}"' if domain else None
        res = collection.search(
            data=[query_vector],
            anns_field="vector",
            param=search_params,
            limit=top_k,
            expr=expr,
            output_fields=output_fields,
        )
        def _entity_field(entity, name: str, default: str = ""):
            if hasattr(entity, "get"):
                v = entity.get(name, default)
            else:
                v = getattr(entity, name, default)
            return v if v is not None else default

        hits = []
        for hits_per_query in res:
            for h in hits_per_query:
                ent = h.entity
                hits.append({
                    "id": h.id,
                    "distance": h.distance,
                    "content": _entity_field(ent, "content"),
                    "source": _entity_field(ent, "source"),
                    "section": _entity_field(ent, "section"),
                    "domain": _entity_field(ent, "domain"),
                })
        return hits
