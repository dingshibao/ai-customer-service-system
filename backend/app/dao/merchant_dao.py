"""商家表数据访问：仅执行查询并返回序列化后的 dict。"""
from app.core.database import run_query
from app.core.serialize import serialize_row


def list_merchants(status: int | None = None) -> list[dict]:
    """查询商家列表，可选按 status 筛选（1 正常 0 禁用）。"""
    if status is not None:
        rows = run_query(
            "SELECT id, name, short_name, contact_phone, contact_email, status, created_at, updated_at FROM merchant WHERE status = :status ORDER BY id",
            {"status": status},
        )
    else:
        rows = run_query(
            "SELECT id, name, short_name, contact_phone, contact_email, status, created_at, updated_at FROM merchant ORDER BY id"
        )
    return [serialize_row(r) for r in rows]


def get_merchant_by_id(merchant_id: int) -> dict | None:
    """按主键查询单个商家。"""
    rows = run_query(
        "SELECT id, name, short_name, contact_phone, contact_email, status, created_at, updated_at FROM merchant WHERE id = :id",
        {"id": merchant_id},
    )
    return serialize_row(rows[0]) if rows else None
