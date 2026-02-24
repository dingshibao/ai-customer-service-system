"""物流单与轨迹表数据访问：仅执行查询并返回序列化后的 dict。"""
from app.core.database import run_query
from app.core.serialize import serialize_row


def list_shipments_by_order_id(order_id: int) -> list[dict]:
    """按订单 ID 查询该订单下所有物流单。"""
    rows = run_query(
        """SELECT id, order_id, shipment_no, carrier, carrier_name, status, shipped_at, delivered_at, receiver_addr, created_at, updated_at
           FROM shipment WHERE order_id = :order_id ORDER BY id""",
        {"order_id": order_id},
    )
    return [serialize_row(r) for r in rows]


def get_shipment_by_id(shipment_id: int) -> dict | None:
    """按主键查询单个物流单。"""
    rows = run_query(
        """SELECT id, order_id, shipment_no, carrier, carrier_name, status, shipped_at, delivered_at, receiver_addr, created_at, updated_at
           FROM shipment WHERE id = :id""",
        {"id": shipment_id},
    )
    return serialize_row(rows[0]) if rows else None


def get_shipment_by_shipment_no(shipment_no: str) -> dict | None:
    """按运单号查询单个物流单。"""
    rows = run_query(
        """SELECT id, order_id, shipment_no, carrier, carrier_name, status, shipped_at, delivered_at, receiver_addr, created_at, updated_at
           FROM shipment WHERE shipment_no = :shipment_no""",
        {"shipment_no": shipment_no},
    )
    return serialize_row(rows[0]) if rows else None


def get_shipment_tracks(shipment_id: int) -> list[dict]:
    """查询某物流单的轨迹列表（按时间正序）。"""
    rows = run_query(
        "SELECT id, shipment_id, status_desc, location, occurred_at, created_at FROM shipment_track WHERE shipment_id = :shipment_id ORDER BY occurred_at ASC",
        {"shipment_id": shipment_id},
    )
    return [serialize_row(r) for r in rows]
