"""产品表数据访问：仅执行查询并返回序列化后的 dict。"""
from app.core.database import run_query
from app.core.serialize import serialize_row


def list_products(merchant_id: int | None = None, category: str | None = None, status: int | None = None) -> list[dict]:
    """查询产品列表，可选按 merchant_id、category、status 筛选。"""
    sql = "SELECT id, merchant_id, sku, name, category, price, stock, unit, description, status, created_at, updated_at FROM product WHERE 1=1"
    params: dict = {}
    if merchant_id is not None:
        sql += " AND merchant_id = :merchant_id"
        params["merchant_id"] = merchant_id
    if category is not None:
        sql += " AND category = :category"
        params["category"] = category
    if status is not None:
        sql += " AND status = :status"
        params["status"] = status
    sql += " ORDER BY id"
    rows = run_query(sql, params if params else None)
    return [serialize_row(r) for r in rows]


def get_product_by_id(product_id: int) -> dict | None:
    """按主键查询单个产品。"""
    rows = run_query(
        "SELECT id, merchant_id, sku, name, category, price, stock, unit, description, status, created_at, updated_at FROM product WHERE id = :id",
        {"id": product_id},
    )
    return serialize_row(rows[0]) if rows else None


def get_product_by_sku(merchant_id: int, sku: str) -> dict | None:
    """按商家 + SKU 查询单个产品。"""
    rows = run_query(
        "SELECT id, merchant_id, sku, name, category, price, stock, unit, description, status, created_at, updated_at FROM product WHERE merchant_id = :merchant_id AND sku = :sku",
        {"merchant_id": merchant_id, "sku": sku},
    )
    return serialize_row(rows[0]) if rows else None


def get_product_by_sku_any(sku: str) -> dict | None:
    """按 SKU 查询单个产品（任意商家）。"""
    rows = run_query(
        "SELECT id, merchant_id, sku, name, category, price, stock, unit, description, status, created_at, updated_at FROM product WHERE sku = :sku LIMIT 1",
        {"sku": sku.strip()},
    )
    return serialize_row(rows[0]) if rows else None


def get_products_by_name(name: str, limit: int = 10, merchant_id: int | None = None) -> list[dict]:
    """按产品名称模糊查询（LIKE），用于售前产品检索。传入 merchant_id 时仅返回该商家产品。"""
    sql = """SELECT id, merchant_id, sku, name, category, price, stock, unit, description, status, created_at, updated_at
             FROM product WHERE status = 1 AND name LIKE :name"""
    params: dict = {"name": f"%{name}%", "limit": limit}
    if merchant_id is not None:
        sql += " AND merchant_id = :merchant_id"
        params["merchant_id"] = merchant_id
    sql += " ORDER BY id LIMIT :limit"
    rows = run_query(sql, params)
    return [serialize_row(r) for r in rows]
