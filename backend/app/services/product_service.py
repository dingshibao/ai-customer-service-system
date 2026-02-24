"""产品业务查询：调用 DAO 取数，转 Schema；聚合逻辑可在此扩展。"""
from app.dao import product_dao
from app.schemas.business import ProductSchema


def list_products(merchant_id: int | None = None, category: str | None = None, status: int | None = None) -> list[ProductSchema]:
    """查询产品列表，可选按 merchant_id、category、status 筛选。"""
    rows = product_dao.list_products(merchant_id=merchant_id, category=category, status=status)
    return [ProductSchema.model_validate(r) for r in rows]


def get_product_by_id(product_id: int) -> ProductSchema | None:
    """按主键查询单个产品。"""
    row = product_dao.get_product_by_id(product_id)
    return ProductSchema.model_validate(row) if row else None


def get_product_by_sku(merchant_id: int, sku: str) -> ProductSchema | None:
    """按商家 + SKU 查询单个产品。"""
    row = product_dao.get_product_by_sku(merchant_id=merchant_id, sku=sku)
    return ProductSchema.model_validate(row) if row else None
