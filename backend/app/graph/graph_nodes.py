from langchain_core.messages import AIMessage

from app.graph.graph_state import AiCustomerServiceState, ContextInfo
from app.graph.agent_define import (
    IntentRecognize,
    PreSalesServiceAgent,
    AfterSalesServiceAgent,
    LogisticsServiceAgent,
    CustomerServiceAgent,
)

# 只保留最近 N 轮对话原文
RECENT_MEMORY_ROUNDS = 2
MESSAGES_PER_ROUND = 2  # 1 用户 + 1 助手
RECENT_MESSAGE_COUNT = RECENT_MEMORY_ROUNDS * MESSAGES_PER_ROUND  # 4


def _format_messages(msgs) -> str:
    """将消息列表格式化为「用户：... / 助手：...」文本。"""
    lines = []
    for m in msgs:
        content = getattr(m, "content", None) or (m.get("content") if isinstance(m, dict) else "") or ""
        if not content.strip():
            continue
        msg_type = getattr(m, "type", None) or (m.get("type") if isinstance(m, dict) else "")
        if msg_type == "ai":
            lines.append(f"助手：{content.strip()}")
        else:
            lines.append(f"用户：{content.strip()}")
    return "\n".join(lines) if lines else ""


def _get_short_term_memory(conversation_messages) -> str:
    """
    从对话历史拼出 short_term_memory：只保留最近 2 轮原文，不含最后一条当前用户消息。
    """
    if not conversation_messages or len(conversation_messages) <= 1:
        return ""
    prev = conversation_messages[:-1]
    if not prev:
        return ""
    recent = prev[-RECENT_MESSAGE_COUNT:] if len(prev) > RECENT_MESSAGE_COUNT else prev
    return _format_messages(recent)


def _response_content(response) -> str:
    """从 agent 返回结果中取出回复文本。"""
    if response is None:
        return ""
    if isinstance(response, str):
        return response
    if isinstance(response, dict) and "messages" in response:
        ms = response["messages"]
        if ms:
            last = ms[-1]
            return getattr(last, "content", str(last))
    return str(response)


def _save_turn_memory(user_id: str, session_id: str, short_term_memory: str, user_input: str, assistant_content: str) -> None:
    """每轮回复后自动将本段对话摘要写入长期记忆，不依赖模型决策。异常静默忽略。"""
    if not (user_id or "").strip():
        return
    dialogue = (short_term_memory or "").strip()
    if user_input or assistant_content:
        dialogue = f"{dialogue}\n用户：{user_input or ''}\n助手：{assistant_content or ''}".strip()
    if not dialogue:
        return
    try:
        from app.memory.service import save_turn_memory
        save_turn_memory(user_id.strip(), (session_id or "").strip() or None, dialogue)
    except Exception:
        pass


def _get_long_term_memory(
    user_id: str,
    query: str,
    top_k: int = 5,
    compress: bool = False,
    compress_threshold: int = 8,) -> str:
    """按当前问题做相关性检索，返回格式化的用户长期记忆字符串；无 user_id 或异常时返回空。compress 为 True 且召回条数超过 compress_threshold 时用 LLM 摘要压缩。"""
    if not (user_id or "").strip():
        return ""
    try:
        from app.memory.service import get_relevant_memories, format_memories_for_prompt
        memories = get_relevant_memories(
            user_id, query, top_k=top_k,
            compress=compress,
            compress_threshold=compress_threshold,
        )
        return format_memories_for_prompt(memories)
    except Exception:
        return ""


async def intent_recognition_node(state: AiCustomerServiceState):
    """
    意图识别节点：识别用户意图，结果只写入 graph_messages。
    """
    messages = state.context.conversation_messages or []
    if not messages:
        return {
            "intent": "customer_service",
            "context": ContextInfo(
                conversation_messages=[],
                graph_messages=[AIMessage(content="[意图识别] customer_service")],
            ),
        }

    user_input = getattr(messages[-1], "content", str(messages[-1]))
    short_term_memory = _get_short_term_memory(messages)
    long_term = _get_long_term_memory(getattr(state, "user_id", "") or "", user_input)

    intent_recognizer = IntentRecognize()
    intent = await intent_recognizer.recognize(user_input, short_term_memory, long_term_memory=long_term)
    if intent == "unclear":
        intent = "customer_service"

    graph_messages = list(state.context.graph_messages or [])
    graph_messages.append(AIMessage(content=f"[意图识别] {intent}"))

    return {
        "intent": intent,
        "context": ContextInfo(
            conversation_messages=state.context.conversation_messages,
            graph_messages=graph_messages,
        ),
    }


async def pre_sales_service_node(state: AiCustomerServiceState):
    """
    售前咨询节点：回复同时写入 graph_messages 和 conversation_messages。
    """
    messages = state.context.conversation_messages or []
    user_input = getattr(messages[-1], "content", str(messages[-1])) if messages else ""
    short_term_memory = _get_short_term_memory(messages)
    long_term = _get_long_term_memory(getattr(state, "user_id", "") or "", user_input)
    uid = getattr(state, "user_id", "") or ""
    sid = getattr(state, "session_id", "") or ""
    merchant_id = getattr(state, "merchant_id", None)

    agent = PreSalesServiceAgent()
    response = await agent.invoke(user_input, short_term_memory, long_term_memory=long_term, user_id=uid, session_id=sid, merchant_id=merchant_id)
    content = _response_content(response)
    msg = AIMessage(content=content)

    graph_messages = list(state.context.graph_messages or [])
    graph_messages.append(msg)
    conversation_messages = list(state.context.conversation_messages or [])
    conversation_messages.append(msg)

    _save_turn_memory(uid, sid, short_term_memory, user_input, content)

    return {
        "response": response,
        "context": ContextInfo(
            conversation_messages=conversation_messages,
            graph_messages=graph_messages,
        ),
    }


async def after_sales_service_node(state: AiCustomerServiceState):
    """
    售后咨询节点：回复同时写入 graph_messages 和 conversation_messages。
    """
    messages = state.context.conversation_messages or []
    user_input = getattr(messages[-1], "content", str(messages[-1])) if messages else ""
    short_term_memory = _get_short_term_memory(messages)
    long_term = _get_long_term_memory(getattr(state, "user_id", "") or "", user_input)
    uid = getattr(state, "user_id", "") or ""
    sid = getattr(state, "session_id", "") or ""

    agent = AfterSalesServiceAgent()
    response = await agent.invoke(user_input, short_term_memory, long_term_memory=long_term, user_id=uid, session_id=sid)
    content = _response_content(response)
    msg = AIMessage(content=content)

    graph_messages = list(state.context.graph_messages or [])
    graph_messages.append(msg)
    conversation_messages = list(state.context.conversation_messages or [])
    conversation_messages.append(msg)

    _save_turn_memory(uid, sid, short_term_memory, user_input, content)

    return {
        "response": response,
        "context": ContextInfo(
            conversation_messages=conversation_messages,
            graph_messages=graph_messages,
        ),
    }


async def logistics_service_node(state: AiCustomerServiceState):
    """
    物流咨询节点：回复同时写入 graph_messages 和 conversation_messages。
    """
    messages = state.context.conversation_messages or []
    user_input = getattr(messages[-1], "content", str(messages[-1])) if messages else ""
    short_term_memory = _get_short_term_memory(messages)
    long_term = _get_long_term_memory(getattr(state, "user_id", "") or "", user_input)
    uid = getattr(state, "user_id", "") or ""
    sid = getattr(state, "session_id", "") or ""

    agent = LogisticsServiceAgent()
    response = await agent.invoke(user_input, short_term_memory, long_term_memory=long_term, user_id=uid, session_id=sid)
    content = _response_content(response)
    msg = AIMessage(content=content)

    graph_messages = list(state.context.graph_messages or [])
    graph_messages.append(msg)
    conversation_messages = list(state.context.conversation_messages or [])
    conversation_messages.append(msg)

    _save_turn_memory(uid, sid, short_term_memory, user_input, content)

    return {
        "response": response,
        "context": ContextInfo(
            conversation_messages=conversation_messages,
            graph_messages=graph_messages,
        ),
    }


async def customer_service_node(state: AiCustomerServiceState):
    """
    客户服务节点：回复同时写入 graph_messages 和 conversation_messages。
    """
    messages = state.context.conversation_messages or []
    user_input = getattr(messages[-1], "content", str(messages[-1])) if messages else ""
    short_term_memory = _get_short_term_memory(messages)
    long_term = _get_long_term_memory(getattr(state, "user_id", "") or "", user_input)
    uid = getattr(state, "user_id", "") or ""
    sid = getattr(state, "session_id", "") or ""
    merchant_id = getattr(state, "merchant_id", None)

    agent = CustomerServiceAgent()
    response = await agent.invoke(user_input, short_term_memory, long_term_memory=long_term, user_id=uid, session_id=sid, merchant_id=merchant_id)
    content = _response_content(response)
    msg = AIMessage(content=content)

    graph_messages = list(state.context.graph_messages or [])
    graph_messages.append(msg)
    conversation_messages = list(state.context.conversation_messages or [])
    conversation_messages.append(msg)

    _save_turn_memory(uid, sid, short_term_memory, user_input, content)

    return {
        "response": response,
        "context": ContextInfo(
            conversation_messages=conversation_messages,
            graph_messages=graph_messages,
        ),
    }
