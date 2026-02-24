"""用户表数据访问：仅执行查询并返回序列化后的 dict。"""
from app.core.database import run_query
from app.core.serialize import serialize_row


def list_users(limit: int = 100) -> list[dict]:
    """查询用户列表。"""
    rows = run_query(
        "SELECT id, open_id, phone, nickname, created_at, updated_at FROM `user` ORDER BY id LIMIT :limit",
        {"limit": limit},
    )
    return [serialize_row(r) for r in rows]


def get_user_by_id(user_id: int) -> dict | None:
    """按主键查询单个用户。"""
    rows = run_query(
        "SELECT id, open_id, phone, nickname, created_at, updated_at FROM `user` WHERE id = :id",
        {"id": user_id},
    )
    return serialize_row(rows[0]) if rows else None


def get_user_by_open_id(open_id: str) -> dict | None:
    """按 open_id 查询单个用户。"""
    rows = run_query(
        "SELECT id, open_id, phone, nickname, created_at, updated_at FROM `user` WHERE open_id = :open_id",
        {"open_id": open_id},
    )
    return serialize_row(rows[0]) if rows else None
