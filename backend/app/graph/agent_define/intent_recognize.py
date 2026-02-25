from typing import Literal

from langchain_deepseek import ChatDeepSeek
from app.core.config import settings
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, ValidationError

# 意图识别模块，主要负责识别用户的问题意图，并返回意图的类型，不需要调用工具，不需要用到reAct模式
class IntentRecognize:
    def __init__(self):
        self.llm = ChatDeepSeek(
            api_key=settings.DEEPSEEK_API_KEY,
            model=settings.LLM_MODEL,
            temperature=0.0).with_structured_output(IntentType)


    async def recognize(self, user_input: str, short_term_memory: str, long_term_memory: str = "") -> str:
        """根据对话消息与用户长期记忆识别意图，返回 intent 字符串（如 pre_sales / unclear）。供图节点调用。"""

        prompt_template = ChatPromptTemplate.from_messages([
            ("system", self._get_system_prompt()),
            ("human", """
{long_term_memory_block}
对话历史：{short_term_memory}
用户的问题：{user_input}
结合用户长期记忆、对话历史和用户的问题，识别用户的意图。
            """),
        ])

        long_term_block = ""
        if (long_term_memory or "").strip():
            long_term_block = f"【用户长期记忆】\n{long_term_memory.strip()}\n\n"
        try:
            chain = prompt_template | self.llm
            result = await chain.ainvoke({
                "user_input": user_input,
                "short_term_memory": short_term_memory or "",
                "long_term_memory_block": long_term_block,
            })
            return result.intent
        except ValidationError as e:
            print(f"意图识别失败：{e}")
            return "unclear"
        finally:
            print(f"意图识别结果：{result}")

    def _get_system_prompt(self) -> str:
        return """
        你是一个智能客服系统的意图识别助手，你的任务是根据用户的问题识别出用户的意图，并返回意图的类型。
        意图的类型包括：
        - CUSTOMER_SERVICE：客户服务
        - PRE_SALES：售前咨询
        - AFTER_SALES：售后咨询
        - LOGISTICS：物流咨询

        根据以下规则识别意图：
        1.PRE_SALES 售前咨询：产品信息、价格、优惠、购买流程、产品使用方法、产品保养/清洁/日常维护、产品常见问题（使用类）。例如：加湿器怎么用、加湿器怎么保养、如何清洁滤网 → PRE_SALES。
        2.AFTER_SALES 售后咨询：退货、退款、换货、故障维修、保修（在保期内报修）、维修申请等。注意：产品「保养方法」是售前；产品「坏了要修、报修」才是售后。
        3.LOGISTICS 物流咨询：物流信息、物流状态、物流跟踪、配送时效、运单查询等 → LOGISTICS。
        4.CUSTOMER_SERVICE 客户服务：订单状态、订单查询、订单取消、订单修改等 → CUSTOMER_SERVICE。
        5.如果用户的提问模糊、无法归入以上任一类型，或同时涉及多类时，返回 UNCLEAR。

        你只能返回意图的类型，不能返回任何其他内容。
        """


class IntentType(BaseModel):
    intent: Literal["customer_service", "pre_sales", "after_sales", "logistics", "unclear"]
