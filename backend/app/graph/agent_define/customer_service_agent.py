from langchain_deepseek import ChatDeepSeek
from app.core.config import settings
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage

from app.graph.tool.order_tool import get_order_tools
from app.graph.tool.process_faq_tool import get_process_faq_tools

# 客服模块，主要负责订单的查询、修改、取消。即在未发货之前对订单信息的操作
class CustomerServiceAgent:
    def __init__(self):
        llm = ChatDeepSeek(
            api_key=settings.DEEPSEEK_API_KEY,
            model=settings.LLM_MODEL,
        )

        tools = get_order_tools() + get_process_faq_tools()
        self.agent = create_agent(
            name="customer_service_agent",
            model=llm,
            system_prompt=self._get_system_prompt(),
            tools=tools,
            debug=True,
        )

    async def invoke(self, user_input: str, short_term_memory: str, long_term_memory: str = "", user_id: str = "", session_id: str = "", merchant_id: int | None = None) -> dict:
        parts = []
        if (long_term_memory or "").strip():
            parts.append(f"【用户长期记忆】\n{long_term_memory.strip()}\n")
        parts.append(f"对话历史：{short_term_memory}\n用户的问题：{user_input}")
        if merchant_id is not None:
            parts.append(f"当前商家ID（调用订单相关工具时必传 merchant_id）：{merchant_id}")
        input_messages = HumanMessage(content="\n".join(parts))
        return await self.agent.ainvoke({"messages": [input_messages]})


    def _get_system_prompt(self) -> str:
        return """
        你是一个智能客服系统的客服助手，你的任务是根据用户的问题提供相应的服务。
        主要负责以下几个方面：
        1.订单的查询
        2.订单的修改
        3.订单的取消

        如果用户没有提供订单号，则需要询问用户订单号。
        和订单相关的操作，都需要调用工具来完成，不要自己进行操作。

        当前会话属于某商家时，会提供「当前商家ID」；调用 get_order_info、update_order_info、cancel_order 时必须传入该 merchant_id，仅可操作本商家订单，不可操作其他商家订单。
        """