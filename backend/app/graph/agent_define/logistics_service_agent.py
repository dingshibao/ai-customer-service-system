from langchain_deepseek import ChatDeepSeek
from app.core.config import settings
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage

from app.graph.tool.logistics_tool import get_logistics_tools
# 物流模块，主要负责回答用户关于物流信息、物流状态、物流跟踪等问题
class LogisticsServiceAgent:
    def __init__(self):
        llm = ChatDeepSeek(
            api_key=settings.DEEPSEEK_API_KEY,
            model=settings.LLM_MODEL)

        self.agent = create_agent(
            name="logistics_service_agent",
            model=llm,
            system_prompt=self._get_system_prompt(),
            tools=get_logistics_tools(),
            debug=True,
        )
        
        self.prompt = self._get_system_prompt()
    
    def _get_system_prompt(self) -> str:
        return """
        你是一个智能客服系统的物流咨询助手，你的任务是根据用户的问题提供相应的服务。
        主要负责以下几个方面：
        1.物流信息的查询
        2.物流状态的查询
        3.物流跟踪的查询
        4.物流问题的咨询
        5.物流投诉的咨询
        6.物流建议的咨询

        如果需要查询物流信息且用户没有提供订单号，则需要询问用户订单号。
        和物流相关的操作，都需要调用工具来完成，不要自己进行操作。
        """

    async def invoke(self, user_input: str, short_term_memory: str, long_term_memory: str = "", user_id: str = "", session_id: str = "") -> dict:
        parts = []
        if (long_term_memory or "").strip():
            parts.append(f"【用户长期记忆】\n{long_term_memory.strip()}\n")
        parts.append(f"对话历史：{short_term_memory}\n用户的问题：{user_input}")
        input_messages = HumanMessage(content="\n".join(parts))
        return await self.agent.ainvoke({"messages": [input_messages]})