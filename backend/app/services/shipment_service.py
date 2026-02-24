"""物流业务查询：调用 DAO 取数，转 Schema；聚合多表数据在此完成。"""
from app.dao import shipment_dao
from app.schemas.business import ShipmentSchema, ShipmentTrackSchema, ShipmentWithTracksSchema


def list_shipments_by_order_id(order_id: int) -> list[ShipmentSchema]:
    """按订单 ID 查询该订单下所有物流单。"""
    rows = shipment_dao.list_shipments_by_order_id(order_id)
    return [ShipmentSchema.model_validate(r) for r in rows]


def get_shipment_by_id(shipment_id: int) -> ShipmentSchema | None:
    """按主键查询单个物流单。"""
    row = shipment_dao.get_shipment_by_id(shipment_id)
    return ShipmentSchema.model_validate(row) if row else None


def get_shipment_by_shipment_no(shipment_no: str) -> ShipmentSchema | None:
    """按运单号查询单个物流单。"""
    row = shipment_dao.get_shipment_by_shipment_no(shipment_no)
    return ShipmentSchema.model_validate(row) if row else None


def get_shipment_tracks(shipment_id: int) -> list[ShipmentTrackSchema]:
    """查询某物流单的轨迹列表。"""
    rows = shipment_dao.get_shipment_tracks(shipment_id)
    return [ShipmentTrackSchema.model_validate(r) for r in rows]


def get_shipment_with_tracks(shipment_id: int | None = None, shipment_no: str | None = None) -> ShipmentWithTracksSchema | None:
    """聚合：物流单 + 轨迹。shipment_id 与 shipment_no 二选一。"""
    if shipment_id is not None:
        shipment_row = shipment_dao.get_shipment_by_id(shipment_id)
    elif shipment_no is not None:
        shipment_row = shipment_dao.get_shipment_by_shipment_no(shipment_no)
    else:
        return None
    if shipment_row is None:
        return None
    shipment = ShipmentSchema.model_validate(shipment_row)
    track_rows = shipment_dao.get_shipment_tracks(shipment.id)
    tracks = [ShipmentTrackSchema.model_validate(r) for r in track_rows]
    return ShipmentWithTracksSchema.model_validate({**shipment.model_dump(), "tracks": [t.model_dump() for t in tracks]})
