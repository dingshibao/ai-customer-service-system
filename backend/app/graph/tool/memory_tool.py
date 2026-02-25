"""
长期记忆工具：供各 agent 在对话中主动记录用户事实/偏好（会做事实冲突检测）。
"""
from langchain_core.tools import tool

from app.core.logging_config import get_logger
from app.memory.service import add_memory

logger = get_logger(__name__)


@tool
def save_user_memory(user_id: str, content: str, session_id: str = "") -> str:
    """
    将一条关于该用户的长期记忆写入系统（如偏好、曾提及的事实）。若与已有记忆冲突，旧记忆会被新事实取代。
    仅在用户明确表达希望被记住、或你判断有必要跨会话记住时调用。

    Args:
        user_id: 当前用户标识（由系统在上下文中提供）。
        content: 要记住的内容摘要，一句或几句即可，例如「用户偏好顺丰快递」「用户上次反馈订单 ORD001 希望加急」。
        session_id: 当前会话 ID（由系统在上下文中提供），可选。

    Returns:
        成功或失败提示。
    """

    logger.info("tool 调用: save_user_memory | user_id=%s content=%s session_id=%s", user_id, content, session_id)
    
    if not (user_id or "").strip():
        return "无法保存：缺少用户标识。"
    if not (content or "").strip():
        return "无法保存：记忆内容不能为空。"
    try:
        mid = add_memory(user_id.strip(), content.strip(), session_id=(session_id or "").strip() or None, resolve_conflict=True)
        if mid is not None:
            logger.info("长期记忆已写入: user_id=%s memory_id=%s", user_id[:16], mid)
            return "已记住。"
        return "写入失败，请稍后再试。"
    except Exception as e:
        logger.exception("save_user_memory 失败: %s", e)
        return "记忆服务暂时不可用，请稍后再试。"


def get_memory_tools():
    """返回长期记忆工具列表，供各 agent 注册。"""
    return [save_user_memory]
