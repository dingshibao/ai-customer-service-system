from langchain_core.messages import AIMessage
from langchain_deepseek import ChatDeepSeek
from langchain_core.prompts import ChatPromptTemplate

from app.core.config import settings
from app.graph.graph_state import AiCustomerServiceState, ContextInfo
from app.graph.agent_define import (
    IntentRecognize,
    PreSalesServiceAgent,
    AfterSalesServiceAgent,
    LogisticsServiceAgent,
    CustomerServiceAgent,
)

# 保留最近 N 轮对话原文，更早的用 LLM 总结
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


async def _summarize_dialogue(dialogue_text: str) -> str:
    """使用大模型对更早的对话做摘要，只保留提炼结果。"""
    if not dialogue_text or not dialogue_text.strip():
        return ""
    llm = ChatDeepSeek(
        api_key=settings.DEEPSEEK_API_KEY,
        model=settings.LLM_MODEL,
        temperature=0.2,
    )
    prompt = ChatPromptTemplate.from_messages([
        ("system", "你是客服对话摘要助手。请对以下对话历史做简要总结，只保留关键信息：用户主要诉求、已解决的点、未解决或待跟进事项。用一两段话概括，不要照抄原文。"),
        ("human", "对话内容：\n\n{dialogue}"),
    ])
    chain = prompt | llm
    try:
        msg = await chain.ainvoke({"dialogue": dialogue_text.strip()})
        return (getattr(msg, "content", None) or str(msg) or "").strip()
    except Exception:
        return dialogue_text[:500] + "..." if len(dialogue_text) > 500 else dialogue_text


async def _get_memory(conversation_messages) -> str:
    """
    从对话历史拼出 memory：保留最近 2 轮原文，更早的对话用大模型总结后只保留提炼结果。
    不含最后一条当前用户消息。
    """
    if not conversation_messages or len(conversation_messages) <= 1:
        return ""
    prev = conversation_messages[:-1]
    if not prev:
        return ""

    if len(prev) <= RECENT_MESSAGE_COUNT:
        return _format_messages(prev)

    older = prev[:-RECENT_MESSAGE_COUNT]
    recent = prev[-RECENT_MESSAGE_COUNT:]
    older_text = _format_messages(older)
    recent_text = _format_messages(recent)

    summary = await _summarize_dialogue(older_text)
    if not summary:
        return recent_text
    return f"【此前对话摘要】\n{summary}\n\n【最近对话】\n{recent_text}"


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
    memory = await _get_memory(messages)

    intent_recognizer = IntentRecognize()
    intent = await intent_recognizer.recognize(user_input, memory)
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
    memory = await _get_memory(messages)

    agent = PreSalesServiceAgent()
    response = await agent.invoke(user_input, memory)
    content = _response_content(response)
    msg = AIMessage(content=content)

    graph_messages = list(state.context.graph_messages or [])
    graph_messages.append(msg)
    conversation_messages = list(state.context.conversation_messages or [])
    conversation_messages.append(msg)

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
    memory = await _get_memory(messages)

    agent = AfterSalesServiceAgent()
    response = await agent.invoke(user_input, memory)
    content = _response_content(response)
    msg = AIMessage(content=content)

    graph_messages = list(state.context.graph_messages or [])
    graph_messages.append(msg)
    conversation_messages = list(state.context.conversation_messages or [])
    conversation_messages.append(msg)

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
    memory = await _get_memory(messages)

    agent = LogisticsServiceAgent()
    response = await agent.invoke(user_input, memory)
    content = _response_content(response)
    msg = AIMessage(content=content)

    graph_messages = list(state.context.graph_messages or [])
    graph_messages.append(msg)
    conversation_messages = list(state.context.conversation_messages or [])
    conversation_messages.append(msg)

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
    memory = await _get_memory(messages)

    agent = CustomerServiceAgent()
    response = await agent.invoke(user_input, memory)
    content = _response_content(response)
    msg = AIMessage(content=content)

    graph_messages = list(state.context.graph_messages or [])
    graph_messages.append(msg)
    conversation_messages = list(state.context.conversation_messages or [])
    conversation_messages.append(msg)

    return {
        "response": response,
        "context": ContextInfo(
            conversation_messages=conversation_messages,
            graph_messages=graph_messages,
        ),
    }
