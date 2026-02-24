"""
SQLAlchemy 数据库连接与表信息查询
"""
from typing import Any

from sqlalchemy import create_engine, text, inspect
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, Session

from app.core.config import settings


# 全局引擎与 Session 工厂（懒加载）
_engine: Engine | None = None
_SessionLocal: type[Session] | None = None


def get_engine() -> Engine:
    """创建并返回 SQLAlchemy 引擎（单例复用）。"""
    global _engine
    if _engine is None:
        _engine = create_engine(
            settings.DATABASE_URL,
            pool_pre_ping=True,
            pool_recycle=300,
            echo=False,
        )
    return _engine


def get_session_factory() -> type[Session]:
    """获取 Session 工厂，用于生成会话。"""
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=get_engine())
    return _SessionLocal


def get_session() -> Session:
    """获取一个数据库会话（调用方负责 close 或使用 with）。"""
    return get_session_factory()()


def get_table_names() -> list[str]:
    """查询当前库下所有表名。"""
    inspector = inspect(get_engine())
    return inspector.get_table_names()


def get_table_columns(table_name: str) -> list[dict[str, Any]]:
    """
    查询指定表的列信息。
    返回列表，每项为 dict：name, type, nullable, default, comment 等。
    """
    inspector = inspect(get_engine())
    columns = inspector.get_columns(table_name)
    return [
        {
            "name": c["name"],
            "type": str(c["type"]),
            "nullable": c.get("nullable", True),
            "default": c.get("default"),
            "comment": c.get("comment"),
        }
        for c in columns
    ]


def get_table_info(table_name: str) -> dict[str, Any]:
    """
    查询单张表的完整信息：列、主键、索引等。
    """
    inspector = inspect(get_engine())
    return {
        "name": table_name,
        "columns": get_table_columns(table_name),
        "primary_key": (inspector.get_pk_constraint(table_name) or {}).get("constrained_columns") or [],
        "indexes": [
            {"name": idx["name"], "columns": idx["column_names"], "unique": idx.get("unique", False)}
            for idx in (inspector.get_indexes(table_name) or [])
        ],
        "foreign_keys": [
            {
                "constrained_columns": fk["constrained_columns"],
                "referred_table": fk["referred_table"],
                "referred_columns": fk["referred_columns"],
            }
            for fk in (inspector.get_foreign_keys(table_name) or [])
        ],
    }


def get_all_tables_info() -> list[dict[str, Any]]:
    """查询当前库下所有表的基础信息（表名 + 列列表）。"""
    tables = get_table_names()
    return [get_table_info(t) for t in tables]


def run_query(sql: str, params: dict | None = None) -> list[dict[str, Any]]:
    """
    执行只读查询，返回字典列表。
    params: 命名参数，用于防注入，如 {"id": 1}。
    """
    engine = get_engine()
    with engine.connect() as conn:
        result = conn.execute(text(sql), params or {})
        rows = result.fetchall()
        keys = result.keys()
        return [dict(zip(keys, row)) for row in rows]


def run_execute(sql: str, params: dict | None = None) -> int | None:
    """
    执行写操作（INSERT/UPDATE/DELETE），提交后返回 lastrowid（INSERT 时），否则返回 None。
    """
    engine = get_engine()
    with engine.begin() as conn:
        result = conn.execute(text(sql), params or {})
        return getattr(result, "lastrowid", None)
