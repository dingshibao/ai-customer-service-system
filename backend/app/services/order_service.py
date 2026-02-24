"""订单业务查询：调用 DAO 取数，转 Schema；聚合多表数据在此完成。"""
from app.dao import order_dao, user_dao
from app.schemas.business import OrderSchema, OrderItemSchema, OrderWithItemsSchema


def list_orders(user_id: str | None = None, merchant_id: int | None = None, status: str | None = None, limit: int = 50) -> list[OrderSchema]:
    """查询订单列表，可选按 user_id、merchant_id、status 筛选。"""
    rows = order_dao.list_orders(user_id=user_id, merchant_id=merchant_id, status=status, limit=limit)
    return [OrderSchema.model_validate(r) for r in rows]


def get_order_by_id(order_id: int) -> OrderSchema | None:
    """按主键查询单个订单。"""
    row = order_dao.get_order_by_id(order_id)
    return OrderSchema.model_validate(row) if row else None


def get_order_by_order_no(order_no: str) -> OrderSchema | None:
    """按订单号查询单个订单。"""
    row = order_dao.get_order_by_order_no(order_no)
    return OrderSchema.model_validate(row) if row else None


def get_order_items(order_id: int) -> list[OrderItemSchema]:
    """查询某订单的明细。"""
    rows = order_dao.get_order_items(order_id)
    return [OrderItemSchema.model_validate(r) for r in rows]


def list_orders_by_user_id(user_id: int, status: str | None = None, limit: int = 50) -> list[OrderSchema]:
    """按用户主键 id 查询该用户的订单列表（内部通过 open_id 查 order 表）。"""
    user_row = user_dao.get_user_by_id(user_id)
    if not user_row:
        return []
    open_id = user_row["open_id"]
    return list_orders(user_id=open_id, status=status, limit=limit)


def get_order_with_items(order_id: int | None = None, order_no: str | None = None) -> OrderWithItemsSchema | None:
    """聚合：订单 + 明细。order_id 与 order_no 二选一。"""
    if order_id is not None:
        order_row = order_dao.get_order_by_id(order_id)
    elif order_no is not None:
        order_row = order_dao.get_order_by_order_no(order_no)
    else:
        return None
    if order_row is None:
        return None
    order = OrderSchema.model_validate(order_row)
    item_rows = order_dao.get_order_items(order.id)
    items = [OrderItemSchema.model_validate(r) for r in item_rows]
    return OrderWithItemsSchema.model_validate({**order.model_dump(), "items": [i.model_dump() for i in items]})
