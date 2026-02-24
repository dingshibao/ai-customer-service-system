"""商家业务查询：调用 DAO 取数，转 Schema；聚合逻辑可在此扩展。"""
from app.dao import merchant_dao
from app.schemas.business import MerchantSchema


def list_merchants(status: int | None = None) -> list[MerchantSchema]:
    """查询商家列表，可选按 status 筛选（1 正常 0 禁用）。"""
    rows = merchant_dao.list_merchants(status=status)
    return [MerchantSchema.model_validate(r) for r in rows]


def get_merchant_by_id(merchant_id: int) -> MerchantSchema | None:
    """按主键查询单个商家。"""
    row = merchant_dao.get_merchant_by_id(merchant_id)
    return MerchantSchema.model_validate(row) if row else None
