"""
知识库构建入口：扫描 docs/rag_knowledge、按 README 策略切块、编码、写入 Milvus。
推荐在 backend 目录下执行: python -m app.knowledge_base_init.build  或  python scripts/build_rag.py
"""
import sys
from pathlib import Path

# 被直接以 python build.py 运行时，将 backend 加入 path，以便绝对导入生效
if __name__ == "__main__":
    _backend = Path(__file__).resolve().parent.parent.parent
    if str(_backend) not in sys.path:
        sys.path.insert(0, str(_backend))

# 项目根目录（backend 的上一级），用于定位 docs/rag_knowledge
_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
_PROJECT_ROOT = _BACKEND_DIR.parent
DEFAULT_KNOWLEDGE_ROOT = _PROJECT_ROOT / "docs" / "rag_knowledge"

# 每批嵌入并插入的 chunk 数量，避免单次请求过大
INSERT_BATCH_SIZE = 32


def build_knowledge_base(
    knowledge_root: Path | None = None,
    collection_name: str = "rag_knowledge",
    drop_before_build: bool = True,
    embedding_model_name: str | None = None,
) -> dict:
    """
    扫描 knowledge_root 下各业务域 Markdown，切块、嵌入、写入 Milvus。
    切块/嵌入/存储实现来自 app.rag（公共组件）。

    :param knowledge_root: 知识库根目录，默认项目下 docs/rag_knowledge。
    :param collection_name: Milvus 集合名。
    :param drop_before_build: 是否在构建前删除已有集合（重建）。
    :param embedding_model_name: 嵌入模型名，默认使用 config 中的 EMBEDDING_MODEL。
    :return: 统计信息 {"files": N, "chunks": M, "inserted": K, "errors": [...]}。
    """
    from app.rag.chunker import chunk_markdown_file, collect_markdown_files
    from app.rag.embedding import EmbeddingModel
    from app.rag.milvus_store import MilvusKnowledgeStore

    root = knowledge_root or DEFAULT_KNOWLEDGE_ROOT
    if not root.is_dir():
        return {"files": 0, "chunks": 0, "inserted": 0, "errors": [f"知识库目录不存在: {root}"]}

    if embedding_model_name is None:
        try:
            from app.core.config import settings
            embedding_model_name = getattr(settings, "EMBEDDING_MODEL", "BAAI/bge-m3")
        except Exception:
            embedding_model_name = "BAAI/bge-m3"

    store = MilvusKnowledgeStore(collection_name=collection_name)
    if drop_before_build:
        store.drop_collection()
    store.create_collection_if_not_exists()

    embed_model = EmbeddingModel(model_name=embedding_model_name)
    files = collect_markdown_files(root)
    all_chunks: list = []
    errors: list = []
    for file_path, domain in files:
        try:
            chunks = chunk_markdown_file(file_path, base_dir=root, domain=domain)
            all_chunks.extend(chunks)
        except Exception as e:
            errors.append(f"{file_path}: {e}")
    inserted_total = 0
    for i in range(0, len(all_chunks), INSERT_BATCH_SIZE):
        batch = all_chunks[i : i + INSERT_BATCH_SIZE]
        try:
            vectors = embed_model.encode([c.content for c in batch])
            inserted_total += store.insert_chunks(batch, vectors)
        except Exception as e:
            errors.append(f"batch {i // INSERT_BATCH_SIZE}: {e}")

    store.load_collection()
    return {
        "files": len(files),
        "chunks": len(all_chunks),
        "inserted": inserted_total,
        "errors": errors,
    }


def main() -> int:
    """命令行入口：执行构建并打印统计。"""
    import argparse
    parser = argparse.ArgumentParser(description="构建 RAG 知识库并写入 Milvus")
    parser.add_argument("--knowledge-root", type=Path, default=None, help="知识库根目录（默认 docs/rag_knowledge）")
    parser.add_argument("--collection", type=str, default="rag_knowledge", help="Milvus 集合名")
    parser.add_argument("--no-drop", action="store_true", help="不删除已有集合，追加写入")
    parser.add_argument("--embedding-model", type=str, default=None, help="嵌入模型名，默认 BAAI/bge-m3")
    args = parser.parse_args()

    result = build_knowledge_base(
        knowledge_root=args.knowledge_root,
        collection_name=args.collection,
        drop_before_build=not args.no_drop,
        embedding_model_name=args.embedding_model,
    )
    print(f"文件数: {result['files']}, chunk 数: {result['chunks']}, 已插入: {result['inserted']}")
    if result.get("errors"):
        for e in result["errors"]:
            print(f"错误: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
