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
def get_product_info(product_id_or_sku: str) -> str:
    """
    根据产品 ID 或产品型号（SKU）查询单个产品的详细信息。用户提供具体型号或 ID 时调用。

    Args:
        product_id_or_sku: 产品 ID（数字）或产品型号/SKU，如 1、YX-A001、SM-D001。必填。

    Returns:
        产品详情的 JSON 文本（含名称、价格、规格等）；未找到时返回提示文案。
    """
    logger.info("tool 调用: get_product_info | product_id_or_sku=%s", product_id_or_sku)
    s = product_id_or_sku.strip()
    # 尝试按数字 ID 查询
    if s.isdigit():
        p = product_dao.get_product_by_id(int(s))
        if p:
            return json.dumps(p, ensure_ascii=False, indent=2)
    # 按 SKU 查询
    p = product_dao.get_product_by_sku_any(s)
    if p:
        return json.dumps(p, ensure_ascii=False, indent=2)
    return "未找到该产品，请确认产品ID或型号(SKU)是否正确。"


@tool
def get_product_info_by_name(product_name: str) -> str:
    """
    根据产品名称或关键词模糊查询产品列表。用户按品类或名称搜索时调用。

    Args:
        product_name: 产品名称或关键词，如加湿器、保温杯、蓝牙耳机。必填。

    Returns:
        匹配产品列表的 JSON 文本（最多 10 条）；无匹配时返回提示文案。
    """
    logger.info("tool 调用: get_product_info_by_name | product_name=%s", product_name)
    products = product_dao.get_products_by_name(product_name.strip(), limit=10)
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
