"""
智能客服对话图：意图识别 -> 按意图/不明 分支 -> 澄清或业务节点。
当用户意图不清晰时路由到客服节点，回复澄清话术并结束本轮。
"""
from typing import TypedDict, Annotated, Sequence, Optional, Literal
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, AIMessage
from app.graph.graph_state import AiCustomerServiceState
from app.graph.graph_nodes import intent_recognition_node, pre_sales_service_node, after_sales_service_node, logistics_service_node, customer_service_node
from app.graph.graph_edge import route_by_intent

# ---------- 建图 ----------
# 使用graph.ainvoke() 来执行图
def build_customer_service_graph():
    builder = StateGraph(AiCustomerServiceState)

    builder.add_node("intent_recognize", intent_recognition_node)
    builder.add_node("pre_sales", pre_sales_service_node)
    builder.add_node("after_sales", after_sales_service_node)
    builder.add_node("logistics", logistics_service_node)
    builder.add_node("customer_service", customer_service_node)

    builder.add_conditional_edges(
        "intent_recognize",
        route_by_intent,
        {
            "pre_sales": "pre_sales",
            "after_sales": "after_sales",
            "logistics": "logistics",
            "customer_service": "customer_service",
        },
    )
    builder.add_edge("pre_sales", END)
    builder.add_edge("after_sales", END)
    builder.add_edge("logistics", END)
    builder.add_edge("customer_service", END)

    builder.set_entry_point("intent_recognize")
    return builder.compile()
