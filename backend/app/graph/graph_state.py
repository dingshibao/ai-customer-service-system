from typing import List, Optional

from pydantic import BaseModel, Field
from langchain_core.messages import BaseMessage

class ContextInfo(BaseModel):
    
    # 用户与客服系统之间的消息
    conversation_messages: Optional[List[BaseMessage]] = Field(default=[])

    # 执行图各节点之间的消息
    graph_messages: Optional[List[BaseMessage]] = Field(default=[])


class AiCustomerServiceState(BaseModel):
    
    # 用户ID
    user_id: str = Field(default="")
    
    # 会话ID
    session_id: str = Field(default="")

    # 意图识别结果，供路由使用
    intent: Optional[str] = Field(default=None)

    # 上下文
    context: ContextInfo = Field(default=ContextInfo())
