"""
流程/通用 FAQ 工具：从流程与通用 FAQ 知识库 RAG 检索购买流程、订单状态、修改取消等说明。
"""
from langchain_core.tools import tool

from app.core.logging_config import get_logger
from app.rag import search_knowledge

logger = get_logger(__name__)


@tool
def search_process_faq_knowledge(query: str) -> str:
    """
    在流程与通用 FAQ 知识库中检索购买流程、订单状态、修改/取消规则、支付方式、联系客服等。用户问怎么下单、订单状态含义、如何取消、支付方式时调用。

    Args:
        query: 用户问题或关键词，如「怎么下单」「待发货什么意思」「如何取消订单」。必填。

    Returns:
        流程/FAQ 知识库检索得到的相关文本，供组合成回复；无结果时返回提示文案。
    """
    logger.info("tool 调用: search_process_faq_knowledge | query=%s", query)
    return search_knowledge(query, domain="process_faq", top_k=3)


def get_process_faq_tools():
    """
    返回可用的流程/FAQ 工具列表，售前、售后、客服等 Agent 均可使用。

    Returns:
        包含 search_process_faq_knowledge 的列表。
    """
    return [search_process_faq_knowledge]
