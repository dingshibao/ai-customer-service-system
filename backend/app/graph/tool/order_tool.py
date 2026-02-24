"""
订单工具：查询、更新、取消订单（数据库）。
"""
import json
from langchain_core.tools import tool

from app.core.logging_config import get_logger
from app.dao import order_dao

logger = get_logger(__name__)


def _order_summary(order: dict | None, items: list | None = None) -> str:
    if not order:
        return "未找到该订单，请确认订单号是否正确。"
    out = json.dumps(order, ensure_ascii=False, indent=2)
    if items is not None:
        out += "\n\n订单明细：\n" + json.dumps(items, ensure_ascii=False, indent=2)
    return out


@tool
def get_order_info(order_no: str) -> str:
    """
    根据订单号查询订单详情及订单明细。当用户提供订单号、询问订单状态或订单内容时调用。

    Args:
        order_no: 订单号，如 ORD202412010001。必填。

    Returns:
        订单基本信息与订单明细的 JSON 文本；未找到时返回提示文案。
    """
    logger.info("tool 调用: get_order_info | order_no=%s", order_no)
    order = order_dao.get_order_by_order_no(order_no.strip())
    if not order:
        return "未找到该订单，请确认订单号是否正确。"
    items = order_dao.get_order_items(order["id"])
    return _order_summary(order, items)


@tool
def update_order_info(
    order_no: str,
    receiver_name: str = "",
    receiver_phone: str = "",
    receiver_addr: str = "",
    remark: str = "",
) -> str:
    """
    修改订单的收货人、电话、地址或备注。仅未发货的订单可修改；空字符串表示该项不修改。

    Args:
        order_no: 订单号，如 ORD202412010001。必填。
        receiver_name: 新收货人姓名。不修改则传空字符串。
        receiver_phone: 新收货人电话。不修改则传空字符串。
        receiver_addr: 新收货地址。不修改则传空字符串。
        remark: 新订单备注。不修改则传空字符串。

    Returns:
        修改成功时返回确认及订单信息；失败时返回原因（如订单不存在或已发货）。
    """
    logger.info(
        "tool 调用: update_order_info | order_no=%s, receiver_name=%s, receiver_phone=%s, receiver_addr=%s, remark=%s",
        order_no, receiver_name, receiver_phone, receiver_addr, remark,
    )
    kwargs = {}
    if receiver_name:
        kwargs["receiver_name"] = receiver_name
    if receiver_phone:
        kwargs["receiver_phone"] = receiver_phone
    if receiver_addr:
        kwargs["receiver_addr"] = receiver_addr
    if remark:
        kwargs["remark"] = remark
    if not kwargs:
        return "请至少提供一项要修改的内容（收货人、电话、地址或备注）。"
    order = order_dao.update_order_by_order_no(order_no.strip(), **kwargs)
    if not order:
        return "订单不存在或已发货，无法修改。仅未发货的订单可修改收货信息。"
    return "修改成功。\n" + json.dumps(order, ensure_ascii=False, indent=2)


@tool
def cancel_order(order_no: str) -> str:
    """
    取消订单。仅未发货的订单可取消；已发货需走退货流程。用户明确要求取消订单时调用。

    Args:
        order_no: 订单号，如 ORD202412010001。必填。

    Returns:
        取消成功时返回确认及订单信息；失败时返回原因（如订单不存在或已发货不可取消）。
    """
    logger.info("tool 调用: cancel_order | order_no=%s", order_no)
    order = order_dao.cancel_order_by_order_no(order_no.strip())
    if not order:
        return "订单不存在或当前状态不可取消（仅未发货的订单可取消）。"
    return "订单已取消。\n" + json.dumps(order, ensure_ascii=False, indent=2)


def get_order_tools():
    """
    返回客服/售后 Agent 可用的订单工具列表。

    Returns:
        包含 get_order_info、update_order_info、cancel_order 的列表。
    """
    return [get_order_info, update_order_info, cancel_order]
