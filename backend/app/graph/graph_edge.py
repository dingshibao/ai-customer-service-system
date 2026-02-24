from app.graph.graph_state import AiCustomerServiceState
from typing import Literal

def route_by_intent(state: AiCustomerServiceState) -> Literal["pre_sales", "after_sales", "logistics", "customer_service"]:
    """
    根据意图识别结果（意图节点写入的 intent）路由到对应节点
    """
    intent = (getattr(state, "intent", None) or "").strip().lower()
    if intent == "pre_sales":
        return "pre_sales"
    elif intent == "after_sales":
        return "after_sales"
    elif intent == "logistics":
        return "logistics"
    else:
        return "customer_service"
