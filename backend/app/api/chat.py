"""
智能客服对话 API：对话接口 + 会话/消息的增删查（后端为主，前端 localStorage 仅作缓存）
表结构见 docs/database_design.md，chat_session.user_id 为 user.open_id。
"""
import uuid
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.services.chat_service import chat_service
from app.dao import chat_dao
from app.dao import user_dao
from app.core.logging_config import get_logger

router = APIRouter()
logger = get_logger(__name__)


def _open_id_for_user(user_id: int) -> str | None:
    """将用户数字 id 转为 open_id，供 chat_session 使用。"""
    u = user_dao.get_user_by_id(user_id)
    return (u.get("open_id") if u else None) if isinstance(u, dict) else getattr(u, "open_id", None)


class Message(BaseModel):
    role: str  # "user" | "assistant" | "system"
    content: str


class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    user_id: Optional[int] = None  # 用户表 id，落库时转为 open_id
    merchant_id: Optional[int] = None
    messages: List[Message]


class ChatResponse(BaseModel):
    session_id: str
    message: Message
    done: bool = True


def _generate_session_id() -> str:
    return f"sess_{uuid.uuid4().hex[:16]}"


# ---------- 会话 CRUD ----------


@router.get("/sessions", summary="会话列表")
def list_sessions(user_id: int = Query(..., description="用户 ID（user 表主键）")):
    """按用户返回会话列表，按 updated_at 倒序。内部按 open_id 查 chat_session。"""
    try:
        open_id = _open_id_for_user(user_id)
        if not open_id:
            raise HTTPException(status_code=400, detail="用户不存在或无 open_id")
        rows = chat_dao.list_sessions(open_id=open_id)
        return {"data": rows}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("list_sessions 失败: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}", summary="会话详情（含消息列表）")
def get_session(session_id: str, user_id: int = Query(..., description="用户 ID")):
    """返回单条会话及其消息列表，会话详情以后端为准。"""
    try:
        open_id = _open_id_for_user(user_id)
        if not open_id:
            raise HTTPException(status_code=400, detail="用户不存在或无 open_id")
        session = chat_dao.get_session_by_session_id(session_id, open_id=open_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")
        messages = chat_dao.list_messages(session_id, open_id=open_id)
        return {"data": {**session, "messages": messages}}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("get_session 失败: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


class CreateSessionBody(BaseModel):
    user_id: int
    merchant_id: Optional[int] = None
    title: Optional[str] = None


@router.post("/sessions", summary="新建会话")
def create_session(body: CreateSessionBody):
    """新建会话，返回 session_id。"""
    try:
        open_id = _open_id_for_user(body.user_id)
        if not open_id:
            raise HTTPException(status_code=400, detail="用户不存在或无 open_id")
        session_id = _generate_session_id()
        chat_dao.create_session(
            session_id=session_id,
            open_id=open_id,
            merchant_id=body.merchant_id,
            title=body.title,
        )
        return {"data": {"session_id": session_id}}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("create_session 失败: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


# ---------- 对话（写库） ----------


@router.post("/sessions/{session_id}/clear-context", summary="清除会话历史上下文")
def clear_session_context(
    session_id: str,
    user_id: int = Query(..., description="用户 ID（user 表主键）"),
):
    """清除该会话下的全部消息，下次对话将不带历史上下文。仅会话所属用户可操作。"""
    try:
        open_id = _open_id_for_user(user_id)
        if not open_id:
            raise HTTPException(status_code=400, detail="用户不存在或无 open_id")
        ok = chat_dao.clear_session_messages(session_id, open_id=open_id)
        if not ok:
            raise HTTPException(status_code=404, detail="会话不存在或无权操作")
        return {"data": {"ok": True, "message": "已清除历史上下文"}}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("clear_session_context 失败: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """发送用户消息，返回 AI 回复；若提供 user_id，则将会话与消息写入数据库。"""
    try:
        session_id = request.session_id or _generate_session_id()
        open_id = _open_id_for_user(request.user_id) if request.user_id is not None else None
        merchant_id = request.merchant_id
        if merchant_id is None and session_id and open_id:
            existing = chat_dao.get_session_by_session_id(session_id, open_id=open_id)
            if existing and existing.get("merchant_id") is not None:
                merchant_id = existing["merchant_id"]
        result = await chat_service.invoke(
            session_id=session_id,
            messages=[{"role": m.role, "content": m.content} for m in request.messages],
            open_id=open_id,
            merchant_id=merchant_id,
        )
        result["session_id"] = session_id
        result["message"] = Message(**result["message"])

        if request.user_id is not None and request.messages and open_id:
                existing = chat_dao.get_session_by_session_id(session_id, open_id=open_id)
                if not existing:
                    chat_dao.create_session(
                        session_id=session_id,
                        open_id=open_id,
                        merchant_id=request.merchant_id,
                        title=None,
                    )
                last_user = next((m for m in reversed(request.messages) if m.role == "user"), None)
                if last_user:
                    chat_dao.append_message(session_id, "user", last_user.content)
                chat_dao.append_message(session_id, "assistant", result["message"].content)

        return result
    except Exception as e:
        logger.exception("chat 请求失败: %s", e)
        raise HTTPException(status_code=500, detail=str(e))
