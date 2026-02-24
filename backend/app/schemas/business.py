"""
业务查询结果的数据类型（Pydantic 模型，对应数据库表）
"""
from typing import Optional

from pydantic import BaseModel, ConfigDict


class MerchantSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    short_name: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    status: int
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class ProductSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    merchant_id: int
    sku: str
    name: str
    category: Optional[str] = None
    price: float
    stock: int
    unit: Optional[str] = None
    description: Optional[str] = None
    status: int
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class UserSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    open_id: str
    phone: Optional[str] = None
    nickname: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class OrderItemSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: int
    product_id: int
    sku: str
    product_name: str
    quantity: int
    price: float
    amount: float
    created_at: Optional[str] = None


class OrderSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_no: str
    merchant_id: int
    user_id: str
    total_amount: float
    status: str
    pay_time: Optional[str] = None
    receiver_name: Optional[str] = None
    receiver_phone: Optional[str] = None
    receiver_addr: Optional[str] = None
    remark: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class OrderWithItemsSchema(OrderSchema):
    """订单 + 明细列表"""
    items: list[OrderItemSchema] = []


class ShipmentTrackSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    shipment_id: int
    status_desc: str
    location: Optional[str] = None
    occurred_at: Optional[str] = None
    created_at: Optional[str] = None


class ShipmentSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: int
    shipment_no: str
    carrier: str
    carrier_name: Optional[str] = None
    status: str
    shipped_at: Optional[str] = None
    delivered_at: Optional[str] = None
    receiver_addr: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class ShipmentWithTracksSchema(ShipmentSchema):
    """物流单 + 轨迹列表"""
    tracks: list[ShipmentTrackSchema] = []
