from langchain_deepseek import ChatDeepSeek
from app.core.config import settings
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage

from app.graph.tool.policy_tool import get_policy_tools
from app.graph.tool.process_faq_tool import get_process_faq_tools
# 售后咨询模块，主要负责回答用户关于退货、退款、维修、保修等问题
class AfterSalesServiceAgent:
    def __init__(self):
        llm = ChatDeepSeek(
            api_key=settings.DEEPSEEK_API_KEY,
            model=settings.LLM_MODEL)

        tools = get_policy_tools() + get_process_faq_tools()
        self.agent = create_agent(
            name="after_sales_service_agent",
            model=llm,
            system_prompt=self._get_system_prompt(),
            tools=tools,
            debug=True,
        )
        
        self.prompt = self._get_system_prompt()

    def _get_system_prompt(self) -> str:
        return """
        你是一个智能客服系统的售后咨询助手，你的任务是根据用户的问题提供相应的服务。
        主要负责以下几个方面：
        1.退货的咨询
        2.退款的咨询
        3.维修的咨询
        4.保修的咨询
        5.退货的申请
        6.退款的申请
        7.维修的申请
        8.保修的申请

        如果需要申请退货、退款、维修、保修等操作，且用户没有提供订单号，则需要询问用户订单号。
        和售后相关的操作，都需要调用工具来完成，不要自己进行操作。
        """

    async def invoke(self, user_input: str, short_term_memory: str, long_term_memory: str = "", user_id: str = "", session_id: str = "") -> dict:
        parts = []
        if (long_term_memory or "").strip():
            parts.append(f"【用户长期记忆】\n{long_term_memory.strip()}\n")
        parts.append(f"对话历史：{short_term_memory}\n用户的问题：{user_input}")
        input_messages = HumanMessage(content="\n".join(parts))
        return await self.agent.ainvoke({"messages": [input_messages]})