"""
政策工具：从政策知识库 RAG 检索退货、退款、维修、保修等政策说明。
"""
from langchain_core.tools import tool

from app.core.logging_config import get_logger
from app.rag import search_knowledge

logger = get_logger(__name__)


@tool
def get_policy_info(query: str) -> str:
    """
    从政策知识库检索退货、退款、换货、维修、保修等政策说明。用户问几天内可退、如何退款、保修多久、维修流程等时调用。

    Args:
        query: 用户问题或政策相关关键词，如「7天无理由」「保修期」「维修流程」。必填。

    Returns:
        政策知识库检索得到的相关文本，供组合成回复；无结果时返回提示文案。
    """
    logger.info("tool 调用: get_policy_info | query=%s", query)
    return search_knowledge(query, domain="policy", top_k=4)


def get_policy_tools():
    """
    返回售前/售后 Agent 可用的政策工具列表。

    Returns:
        包含 get_policy_info 的列表。
    """
    return [get_policy_info]
