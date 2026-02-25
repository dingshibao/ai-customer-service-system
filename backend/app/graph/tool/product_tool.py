"""
产品工具：查询产品信息（数据库 + 产品知识库 RAG）。
"""
import json
from langchain_core.tools import tool

from app.core.logging_config import get_logger
from app.dao import product_dao
from app.rag import search_knowledge

logger = get_logger(__name__)


@tool
def get_product_info(product_id_or_sku: str, merchant_id: int | None = None) -> str:
    """
    根据产品 ID 或产品型号（SKU）查询单个产品的详细信息。用户提供具体型号或 ID 时调用。
    必须传入当前商家ID（merchant_id），仅返回该商家下的产品，不可查其他商家产品。

    Args:
        product_id_or_sku: 产品 ID（数字）或产品型号/SKU，如 1、YX-A001、SM-D001。必填。
        merchant_id: 当前咨询所属商家ID，由上下文提供。必填，用于按商家隔离。
    """
    logger.info("tool 调用: get_product_info | product_id_or_sku=%s merchant_id=%s", product_id_or_sku, merchant_id)
    if merchant_id is None:
        return "无法查询产品：缺少当前商家信息，请确认会话所属商家。"
    s = product_id_or_sku.strip()
    if s.isdigit():
        p = product_dao.get_product_by_id(int(s))
        if p and p.get("merchant_id") == merchant_id:
            return json.dumps(p, ensure_ascii=False, indent=2)
        if p:
            return "未找到该产品，请确认产品ID或型号(SKU)是否属于当前商家。"
    p = product_dao.get_product_by_sku(merchant_id, s)
    if p:
        return json.dumps(p, ensure_ascii=False, indent=2)
    return "未找到该产品，请确认产品ID或型号(SKU)是否正确且属于当前商家。"


@tool
def get_product_info_by_name(product_name: str, merchant_id: int | None = None) -> str:
    """
    根据产品名称或关键词模糊查询产品列表。用户按品类或名称搜索时调用。
    必须传入当前商家ID（merchant_id），仅返回该商家下的产品，不可查其他商家产品。

    Args:
        product_name: 产品名称或关键词，如加湿器、保温杯、蓝牙耳机。必填。
        merchant_id: 当前咨询所属商家ID，由上下文提供。必填，用于按商家隔离。
    """
    logger.info("tool 调用: get_product_info_by_name | product_name=%s merchant_id=%s", product_name, merchant_id)
    if merchant_id is None:
        return "无法查询产品：缺少当前商家信息，请确认会话所属商家。"
    products = product_dao.get_products_by_name(product_name.strip(), limit=10, merchant_id=merchant_id)
    if not products:
        return "未找到匹配的产品，可尝试其他关键词或使用「产品知识库」回答通用问题。"
    return json.dumps(products, ensure_ascii=False, indent=2)


@tool
def search_product_knowledge(query: str) -> str:
    """
    在产品知识库中检索与问题相关的说明（规格、使用、保养、价格等）。用户问产品介绍、使用方法、保修等通用问题时调用。

    Args:
        query: 用户问题或检索关键词，如「这款加湿器怎么用」「保修多久」。必填。

    Returns:
        知识库检索得到的相关文本片段，供组合成回复；无结果时返回提示文案。
    """
    logger.info("tool 调用: search_product_knowledge | query=%s", query)
    return search_knowledge(query, domain="product", top_k=3)


def get_product_tools():
    """
    返回售前 Agent 可用的产品工具列表。

    Returns:
        包含 get_product_info、get_product_info_by_name、search_product_knowledge 的列表。
    """
    return [get_product_info, get_product_info_by_name, search_product_knowledge]
