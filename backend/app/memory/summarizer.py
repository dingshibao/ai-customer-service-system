"""
记忆分类与压缩：LLM 对单条记忆打标签、对多条记忆做摘要压缩。
"""
from typing import List, Optional

# 分类标签：偏好 / 事实 / 事件 / 其他
CATEGORY_PREFERENCE = "preference"
CATEGORY_FACT = "fact"
CATEGORY_EVENT = "event"
CATEGORY_OTHER = "other"
VALID_CATEGORIES = (CATEGORY_PREFERENCE, CATEGORY_FACT, CATEGORY_EVENT, CATEGORY_OTHER)


def classify_memory(content: str) -> str:
    """
    用 LLM 对单条记忆内容打分类标签。同步调用。
    返回 preference / fact / event / other 之一。
    """
    if not (content or "").strip():
        return CATEGORY_OTHER
    try:
        from langchain_deepseek import ChatDeepSeek
        from langchain_core.prompts import ChatPromptTemplate
        from app.core.config import settings

        llm = ChatDeepSeek(
            api_key=settings.DEEPSEEK_API_KEY,
            model=settings.LLM_MODEL,
            temperature=0.1,
        )
        prompt = ChatPromptTemplate.from_messages([
            ("system", "你只输出一个英文标签，不要解释。标签必须且只能是以下之一：preference fact event other。"
             "preference=用户偏好/习惯；fact=客观事实描述；event=某次对话或行为事件；other=其他。"),
            ("human", "记忆内容：\n{content}"),
        ])
        chain = prompt | llm
        msg = chain.invoke({"content": content.strip()})
        text = (getattr(msg, "content", None) or str(msg) or "").strip().lower()
        for c in VALID_CATEGORIES:
            if c in text:
                return c
        return CATEGORY_OTHER
    except Exception:
        return CATEGORY_OTHER


def compress_memories_llm(memories: List[dict], max_bullets: int = 5) -> str:
    """
    用 LLM 将多条记忆压缩成一段摘要（若干要点），减少 token 且保留关键信息。
    memories 为含 "content" 的 dict 列表。返回压缩后的单段文本。
    """
    if not memories:
        return ""
    contents = [m.get("content", "").strip() for m in memories if m.get("content")]
    if not contents:
        return ""
    if len(contents) <= 1:
        return contents[0]
    try:
        from langchain_deepseek import ChatDeepSeek
        from langchain_core.prompts import ChatPromptTemplate
        from app.core.config import settings

        llm = ChatDeepSeek(
            api_key=settings.DEEPSEEK_API_KEY,
            model=settings.LLM_MODEL,
            temperature=0.2,
        )
        block = "\n".join(f"- {c}" for c in contents)
        prompt = ChatPromptTemplate.from_messages([
            ("system", f"你是记忆摘要助手。将下面关于同一用户的若干条记忆合并成一段简洁摘要，保留关键信息，用 {max_bullets} 条以内的要点表述，不要遗漏重要事实或偏好。输出直接是摘要内容，不要标题或编号。"),
            ("human", "记忆列表：\n{block}"),
        ])
        chain = prompt | llm
        msg = chain.invoke({"block": block})
        return (getattr(msg, "content", None) or str(msg) or "").strip()
    except Exception:
        return "\n".join(contents[:max_bullets])


def summarize_dialogue_for_memory(dialogue_text: str) -> str:
    """
    将一段对话（多轮）压缩成一句可供长期记忆存储的摘要。仅做摘要，不做是否存储的决策。
    """
    if not (dialogue_text or "").strip():
        return ""
    try:
        from langchain_deepseek import ChatDeepSeek
        from langchain_core.prompts import ChatPromptTemplate
        from app.core.config import settings

        llm = ChatDeepSeek(
            api_key=settings.DEEPSEEK_API_KEY,
            model=settings.LLM_MODEL,
            temperature=0.2,
        )
        prompt = ChatPromptTemplate.from_messages([
            ("system", "你是对话摘要助手。将下面这段客服对话压缩成一句简短摘要，只保留关键信息：用户诉求、偏好、已解决或待跟进事项。输出仅一句摘要，不要标题、不要编号。"),
            ("human", "对话内容：\n{dialogue}"),
        ])
        chain = prompt | llm
        msg = chain.invoke({"dialogue": dialogue_text.strip()})
        return (getattr(msg, "content", None) or str(msg) or "").strip()
    except Exception:
        return dialogue_text[:200] + ("…" if len(dialogue_text) > 200 else "")