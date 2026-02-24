"""订单与订单明细表数据访问：查询与更新、取消。"""
from app.core.database import run_query, run_execute
from app.core.serialize import serialize_row


def list_orders(
    user_id: str | None = None,
    merchant_id: int | None = None,
    status: str | None = None,
    limit: int = 50,
) -> list[dict]:
    """查询订单列表，可选按 user_id、merchant_id、status 筛选。"""
    sql = """SELECT id, order_no, merchant_id, user_id, total_amount, status, pay_time,
             receiver_name, receiver_phone, receiver_addr, remark, created_at, updated_at
             FROM `order` WHERE 1=1"""
    params: dict = {"limit": limit}
    if user_id is not None:
        sql += " AND user_id = :user_id"
        params["user_id"] = user_id
    if merchant_id is not None:
        sql += " AND merchant_id = :merchant_id"
        params["merchant_id"] = merchant_id
    if status is not None:
        sql += " AND status = :status"
        params["status"] = status
    sql += " ORDER BY created_at DESC LIMIT :limit"
    rows = run_query(sql, params)
    return [serialize_row(r) for r in rows]


def get_order_by_id(order_id: int) -> dict | None:
    """按主键查询单个订单。"""
    rows = run_query(
        """SELECT id, order_no, merchant_id, user_id, total_amount, status, pay_time,
           receiver_name, receiver_phone, receiver_addr, remark, created_at, updated_at
           FROM `order` WHERE id = :id""",
        {"id": order_id},
    )
    return serialize_row(rows[0]) if rows else None


def get_order_by_order_no(order_no: str) -> dict | None:
    """按订单号查询单个订单。"""
    rows = run_query(
        """SELECT id, order_no, merchant_id, user_id, total_amount, status, pay_time,
           receiver_name, receiver_phone, receiver_addr, remark, created_at, updated_at
           FROM `order` WHERE order_no = :order_no""",
        {"order_no": order_no},
    )
    return serialize_row(rows[0]) if rows else None


def get_order_items(order_id: int) -> list[dict]:
    """查询某订单的明细。"""
    rows = run_query(
        "SELECT id, order_id, product_id, sku, product_name, quantity, price, amount, created_at FROM order_item WHERE order_id = :order_id ORDER BY id",
        {"order_id": order_id},
    )
    return [serialize_row(r) for r in rows]


# 仅允许未发货的订单修改或取消（status 为 pending / paid）
_ALLOW_UPDATE_STATUS = ("pending", "paid")


def update_order_by_order_no(
    order_no: str,
    *,
    receiver_name: str | None = None,
    receiver_phone: str | None = None,
    receiver_addr: str | None = None,
    remark: str | None = None,
) -> dict | None:
    """
    按订单号更新订单（收货人、电话、地址、备注）。仅当订单状态为 pending/paid 时可更新。
    返回更新后的订单信息，若订单不存在或状态不允许则返回 None。
    """
    order = get_order_by_order_no(order_no)
    if not order or order.get("status") not in _ALLOW_UPDATE_STATUS:
        return None
    parts = []
    params: dict = {"order_no": order_no}
    if receiver_name is not None:
        parts.append("receiver_name = :receiver_name")
        params["receiver_name"] = receiver_name
    if receiver_phone is not None:
        parts.append("receiver_phone = :receiver_phone")
        params["receiver_phone"] = receiver_phone
    if receiver_addr is not None:
        parts.append("receiver_addr = :receiver_addr")
        params["receiver_addr"] = receiver_addr
    if remark is not None:
        parts.append("remark = :remark")
        params["remark"] = remark
    if not parts:
        return order
    sql = "UPDATE `order` SET " + ", ".join(parts) + " WHERE order_no = :order_no AND status IN (:s0, :s1)"
    params["s0"], params["s1"] = _ALLOW_UPDATE_STATUS[0], _ALLOW_UPDATE_STATUS[1]
    run_execute(sql, params)
    return get_order_by_order_no(order_no)


def cancel_order_by_order_no(order_no: str) -> dict | None:
    """
    按订单号取消订单。仅当订单状态为 pending/paid 时可取消。
    返回取消后的订单信息，若订单不存在或状态不允许则返回 None。
    """
    order = get_order_by_order_no(order_no)
    if not order or order.get("status") not in _ALLOW_UPDATE_STATUS:
        return None
    run_execute(
        "UPDATE `order` SET status = 'cancelled' WHERE order_no = :order_no AND status IN (:s0, :s1)",
        {"order_no": order_no, "s0": _ALLOW_UPDATE_STATUS[0], "s1": _ALLOW_UPDATE_STATUS[1]},
    )
    return get_order_by_order_no(order_no)
