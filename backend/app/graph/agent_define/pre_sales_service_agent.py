from langchain_deepseek import ChatDeepSeek
from app.core.config import settings
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage

from app.graph.tool.product_tool import get_product_tools
from app.graph.tool.policy_tool import get_policy_tools
from app.graph.tool.process_faq_tool import get_process_faq_tools
# 售前咨询模块，主要负责回答用户关于产品信息、价格、优惠、购买流程等问题
class PreSalesServiceAgent:
    def __init__(self):
        llm = ChatDeepSeek(
            api_key=settings.DEEPSEEK_API_KEY,
            model=settings.LLM_MODEL)

        tools = get_product_tools() + get_policy_tools() + get_process_faq_tools()
        self.agent = create_agent(
            name="pre_sales_service_agent",
            model=llm,
            system_prompt=self._get_system_prompt(),
            tools=tools,
            debug=True,
        )

    
    def _get_system_prompt(self) -> str:
        return """
        你是一个智能客服系统的售前咨询助手，你的任务是根据用户的问题提供相应的服务。
        主要负责以下几个方面：
        1.产品信息的查询
        2.产品价格的查询
        3.产品优惠信息的查询
        4.产品购买流程的查询
        5.产品使用方法的查询
        6.产品常见问题的查询
        7.产品售后服务政策的查询
        8.产品保养方法的查询

        如果需要产品相关信息，且用户没有提供产品名称，则需要询问用户产品名称。
        和产品相关的操作，都需要调用工具来完成，不要自己进行操作。

        当前会话属于某商家时，会提供「当前商家ID」；调用 get_product_info、get_product_info_by_name 时必须传入该 merchant_id，仅查询本商家产品，不可查其他商家。
        """

    async def invoke(self, user_input: str, short_term_memory: str, long_term_memory: str = "", user_id: str = "", session_id: str = "", merchant_id: int | None = None) -> dict:
        parts = []
        if (long_term_memory or "").strip():
            parts.append(f"【用户长期记忆】\n{long_term_memory.strip()}\n")
        parts.append(f"对话历史：{short_term_memory}\n用户的问题：{user_input}")
        if merchant_id is not None:
            parts.append(f"当前商家ID（调用产品相关工具时必传 merchant_id）：{merchant_id}")
        input_messages = HumanMessage(content="\n".join(parts))
        return await self.agent.ainvoke({"messages": [input_messages]})