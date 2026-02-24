"""
业务数据查询 API：商家、产品、订单、用户、物流
"""
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.core.logging_config import get_logger
from app.services import merchant_service
from app.services import product_service
from app.services import order_service
from app.services import user_service
from app.services import shipment_service


router = APIRouter()
logger = get_logger(__name__)


# ---------- 商家 ----------
@router.get("/merchants", summary="商家列表")
def api_list_merchants(status: Optional[int] = Query(None, description="1 正常 0 禁用")):
    try:
        return {"data": merchant_service.list_merchants(status=status)}
    except Exception as e:
        logger.exception("GET /api/merchants 500: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/merchants/{merchant_id}", summary="商家详情")
def api_get_merchant(merchant_id: int):
    try:
        row = merchant_service.get_merchant_by_id(merchant_id)
        if not row:
            raise HTTPException(status_code=404, detail="商家不存在")
        return {"data": row}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/merchants/{merchant_id}/products", summary="某商家的产品列表")
def api_list_merchant_products(
    merchant_id: int,
    category: Optional[str] = Query(None),
    status: Optional[int] = Query(None, description="1 上架 0 下架"),
):
    try:
        _ = merchant_service.get_merchant_by_id(merchant_id)
        if not _:
            raise HTTPException(status_code=404, detail="商家不存在")
        return {"data": product_service.list_products(merchant_id=merchant_id, category=category, status=status)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/merchants/{merchant_id}/orders", summary="某商家的订单列表")
def api_list_merchant_orders(
    merchant_id: int,
    status: Optional[str] = Query(None),
    limit: int = Query(50, le=200),
):
    try:
        _ = merchant_service.get_merchant_by_id(merchant_id)
        if not _:
            raise HTTPException(status_code=404, detail="商家不存在")
        return {"data": order_service.list_orders(merchant_id=merchant_id, status=status, limit=limit)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------- 产品 ----------
@router.get("/products", summary="产品列表")
def api_list_products(
    merchant_id: Optional[int] = Query(None),
    category: Optional[str] = Query(None),
    status: Optional[int] = Query(None, description="1 上架 0 下架"),
):
    try:
        return {"data": product_service.list_products(merchant_id=merchant_id, category=category, status=status)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/products/{product_id}", summary="产品详情")
def api_get_product(product_id: int):
    try:
        row = product_service.get_product_by_id(product_id)
        if not row:
            raise HTTPException(status_code=404, detail="产品不存在")
        return {"data": row}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------- 用户 ----------
@router.get("/users", summary="用户列表")
def api_list_users(limit: int = Query(100, le=500)):
    try:
        return {"data": user_service.list_users(limit=limit)}
    except Exception as e:
        logger.exception("GET /api/users 500: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/users/by-id/{user_id}", summary="用户详情（按 id）")
def api_get_user_by_id(user_id: int):
    try:
        row = user_service.get_user_by_id(user_id)
        if not row:
            raise HTTPException(status_code=404, detail="用户不存在")
        return {"data": row}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/users/by-id/{user_id}/orders", summary="某用户的订单列表（按用户 id）")
def api_list_user_orders(
    user_id: int,
    status: Optional[str] = Query(None),
    limit: int = Query(50, le=200),
):
    try:
        _ = user_service.get_user_by_id(user_id)
        if not _:
            raise HTTPException(status_code=404, detail="用户不存在")
        return {"data": order_service.list_orders_by_user_id(user_id=user_id, status=status, limit=limit)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/users/by-openid/{open_id}", summary="用户详情（按 open_id）")
def api_get_user_by_open_id(open_id: str):
    try:
        row = user_service.get_user_by_open_id(open_id)
        if not row:
            raise HTTPException(status_code=404, detail="用户不存在")
        return {"data": row}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------- 订单 ----------
@router.get("/orders", summary="订单列表")
def api_list_orders(
    user_id: Optional[str] = Query(None, description="用户 open_id"),
    merchant_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(50, le=200),
):
    try:
        return {"data": order_service.list_orders(user_id=user_id, merchant_id=merchant_id, status=status, limit=limit)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/orders/by-id/{order_id}", summary="订单详情（含明细）")
def api_get_order_by_id(order_id: int):
    try:
        row = order_service.get_order_with_items(order_id=order_id)
        if not row:
            raise HTTPException(status_code=404, detail="订单不存在")
        return {"data": row}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/orders/by-no/{order_no}", summary="订单详情（按订单号，含明细）")
def api_get_order_by_no(order_no: str):
    try:
        row = order_service.get_order_with_items(order_no=order_no)
        if not row:
            raise HTTPException(status_code=404, detail="订单不存在")
        return {"data": row}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------- 物流 ----------
@router.get("/orders/{order_id}/shipments", summary="订单下的物流单列表")
def api_list_shipments_by_order(order_id: int):
    try:
        return {"data": shipment_service.list_shipments_by_order_id(order_id)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/shipments/by-id/{shipment_id}", summary="物流单详情（含轨迹）")
def api_get_shipment_by_id(shipment_id: int):
    try:
        row = shipment_service.get_shipment_with_tracks(shipment_id=shipment_id)
        if not row:
            raise HTTPException(status_code=404, detail="物流单不存在")
        return {"data": row}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/shipments/by-no/{shipment_no}", summary="物流单详情（按运单号，含轨迹）")
def api_get_shipment_by_no(shipment_no: str):
    try:
        row = shipment_service.get_shipment_with_tracks(shipment_no=shipment_no)
        if not row:
            raise HTTPException(status_code=404, detail="物流单不存在")
        return {"data": row}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
