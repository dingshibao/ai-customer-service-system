"""
基于 LangGraph 的对话服务
"""
from typing import List, Dict, Any, Optional
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from app.graph.graph import build_customer_service_graph
from app.graph.graph_state import ContextInfo


def _to_lc_messages(messages: List[Dict[str, str]]) -> List[BaseMessage]:
    """按 role 转为 LangChain 消息，保留用户/助手角色，便于图内使用历史。"""
    out = []
    for m in messages:
        role = (m.get("role") or "user").lower()
        content = m.get("content") or ""
        if role == "assistant" or role == "ai":
            out.append(AIMessage(content=content))
        else:
            out.append(HumanMessage(content=content))
    return out


class ChatService:
    def __init__(self):
        self._graph = build_customer_service_graph()

    async def invoke(
        self,
        session_id: Optional[str],
        messages: List[Dict[str, str]],
        open_id: Optional[str] = None,
        merchant_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        if not messages:
            return {
                "session_id": session_id or "",
                "message": {"role": "assistant", "content": "请发送一条消息。"},
                "done": True,
            }

        # 按角色转为 LangChain 消息，历史对话可被图内各节点使用
        lc_messages = _to_lc_messages(messages)
        config = {"configurable": {"session_id": session_id or "default"}}
        initial_state = {
            "session_id": session_id or "default",
            "user_id": open_id or "",
            "merchant_id": merchant_id,
            "context": ContextInfo(conversation_messages=lc_messages, graph_messages=[]),
        }

        # 异步执行图
        result = await self._graph.ainvoke(initial_state, config=config)

        # 从图返回的 context.conversation_messages 取最后一条助手回复
        context = result.get("context") or {}
        conv = context.get("conversation_messages") if isinstance(context, dict) else getattr(context, "conversation_messages", []) or []
        def is_ai(m): return (getattr(m, "type", None) or (m if isinstance(m, dict) else {}).get("type")) == "ai"
        assistant_msg = next((m for m in reversed(conv) if is_ai(m)), None)
        content = "抱歉，暂时无法回复。"
        if assistant_msg:
            content = getattr(assistant_msg, "content", None) or (assistant_msg.get("content") if isinstance(assistant_msg, dict) else None) or content

        return {
            "session_id": session_id or "default",
            "message": {"role": "assistant", "content": content},
            "done": True,
        }


chat_service = ChatService()
