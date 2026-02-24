"""
物流工具：按订单号/运单号查物流（数据库）+ 物流知识库 RAG（规则、FAQ）。
"""
import json
from langchain_core.tools import tool

from app.core.logging_config import get_logger
from app.dao import order_dao
from app.dao import shipment_dao
from app.rag import search_knowledge

logger = get_logger(__name__)


def _format_shipment(shipment: dict, tracks: list) -> str:
    lines = [json.dumps(shipment, ensure_ascii=False, indent=2)]
    if tracks:
        lines.append("物流轨迹：")
        for t in tracks:
            lines.append(f"  {t.get('occurred_at')} {t.get('status_desc')} {t.get('location') or ''}")
    return "\n".join(lines)


@tool
def get_logistics_by_order_no(order_no: str) -> str:
    """
    根据订单号查询该订单下所有物流单及轨迹。用户提供订单号、问「我的订单物流到哪了」时调用。

    Args:
        order_no: 订单号，如 ORD202412010001。必填。

    Returns:
        该订单下所有物流单信息及轨迹的文本；无物流时返回提示文案。
    """
    logger.info("tool 调用: get_logistics_by_order_no | order_no=%s", order_no)
    order = order_dao.get_order_by_order_no(order_no.strip())
    if not order:
        return "未找到该订单，请确认订单号是否正确。"
    shipments = shipment_dao.list_shipments_by_order_id(order["id"])
    if not shipments:
        return "该订单暂无物流信息，可能尚未发货。"
    parts = []
    for s in shipments:
        tracks = shipment_dao.get_shipment_tracks(s["id"])
        parts.append(_format_shipment(s, tracks))
    return "\n\n".join(parts)


@tool
def get_logistics_by_shipment_no(shipment_no: str) -> str:
    """
    根据运单号查询该包裹的物流状态及轨迹。用户提供快递单号/运单号时调用。

    Args:
        shipment_no: 运单号/快递单号，如 SF1234567890001、YTO9876543210001。必填。

    Returns:
        该运单的物流信息及轨迹的文本；未找到时返回提示文案。
    """
    logger.info("tool 调用: get_logistics_by_shipment_no | shipment_no=%s", shipment_no)
    shipment = shipment_dao.get_shipment_by_shipment_no(shipment_no.strip())
    if not shipment:
        return "未找到该运单号，请确认是否正确。"
    tracks = shipment_dao.get_shipment_tracks(shipment["id"])
    return _format_shipment(shipment, tracks)


@tool
def search_logistics_knowledge(query: str) -> str:
    """
    在物流知识库中检索配送时效、状态说明、常见问题等。用户问配送多久、物流不更新怎么办、状态含义等时调用。

    Args:
        query: 用户问题或关键词，如「一般几天到」「物流不动了」「已揽收什么意思」。必填。

    Returns:
        物流知识库检索得到的相关文本，供组合成回复；无结果时返回提示文案。
    """
    logger.info("tool 调用: search_logistics_knowledge | query=%s", query)
    return search_knowledge(query, domain="logistics", top_k=3)


def get_logistics_tools():
    """
    返回物流 Agent 可用的物流工具列表。

    Returns:
        包含 get_logistics_by_order_no、get_logistics_by_shipment_no、search_logistics_knowledge 的列表。
    """
    return [get_logistics_by_order_no, get_logistics_by_shipment_no, search_logistics_knowledge]
