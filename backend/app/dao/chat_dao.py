"""智能客服会话与消息的数据访问。表结构见 docs/database_design.md、docs/database_schema.sql。
chat_session.user_id 存 user.open_id（VARCHAR）；API 层将前端传入的 user_id（数字）转为 open_id 再调本层。
"""
from app.core.database import run_query, run_execute
from app.core.serialize import serialize_row


def list_sessions(open_id: str) -> list[dict]:
    """按 user_id（open_id）查询会话列表，按 updated_at 倒序；含商家名称 merchant_name。"""
    rows = run_query(
        """SELECT s.session_id, s.user_id, s.merchant_id, s.title, m.name AS merchant_name,
                  s.status, s.message_count, s.created_at, s.updated_at
           FROM chat_session s
           LEFT JOIN merchant m ON m.id = s.merchant_id
           WHERE s.user_id = :user_id ORDER BY s.updated_at DESC""",
        {"user_id": open_id},
    )
    return [serialize_row(r) for r in rows]


def get_session_by_session_id(session_id: str, open_id: str) -> dict | None:
    """按 session_id 和 user_id（open_id）查询单条会话；含商家名称 merchant_name。"""
    rows = run_query(
        """SELECT s.session_id, s.user_id, s.merchant_id, s.title, m.name AS merchant_name,
                  s.status, s.message_count, s.created_at, s.updated_at
           FROM chat_session s
           LEFT JOIN merchant m ON m.id = s.merchant_id
           WHERE s.session_id = :session_id AND s.user_id = :user_id""",
        {"session_id": session_id, "user_id": open_id},
    )
    return serialize_row(rows[0]) if rows else None


def find_session_by_merchant(open_id: str, merchant_id: int) -> dict | None:
    """按 open_id 和 merchant_id 查找已有会话；含商家名称 merchant_name。"""
    rows = run_query(
        """SELECT s.session_id, s.user_id, s.merchant_id, s.title, m.name AS merchant_name,
                  s.status, s.message_count, s.created_at, s.updated_at
           FROM chat_session s
           LEFT JOIN merchant m ON m.id = s.merchant_id
           WHERE s.user_id = :user_id AND s.merchant_id = :merchant_id
           ORDER BY s.updated_at DESC LIMIT 1""",
        {"user_id": open_id, "merchant_id": merchant_id},
    )
    return serialize_row(rows[0]) if rows else None


def create_session(
    session_id: str,
    open_id: str,
    merchant_id: int | None = None,
    title: str | None = None,
) -> None:
    """插入一条会话。user_id 存 open_id；title 可为「与 XX 的对话」等。"""
    run_execute(
        """INSERT INTO chat_session (session_id, user_id, merchant_id, title, status, message_count)
           VALUES (:session_id, :user_id, :merchant_id, :title, 1, 0)""",
        {
            "session_id": session_id,
            "user_id": open_id,
            "merchant_id": merchant_id,
            "title": title or None,
        },
    )


def list_messages(session_id: str, open_id: str) -> list[dict]:
    """查询某会话的消息列表（校验该会话属于该 open_id）。"""
    rows = run_query(
        """SELECT m.id, m.session_id, m.role, m.content, m.meta, m.created_at
           FROM chat_message m
           INNER JOIN chat_session s ON s.session_id = m.session_id AND s.user_id = :user_id
           WHERE m.session_id = :session_id ORDER BY m.created_at ASC""",
        {"session_id": session_id, "user_id": open_id},
    )
    return [serialize_row(r) for r in rows]


def append_message(session_id: str, role: str, content: str, meta: dict | None = None) -> None:
    """向会话追加一条消息，并将会话 message_count+1、updated_at 更新。"""
    import json
    meta_json = json.dumps(meta) if meta else None
    run_execute(
        """INSERT INTO chat_message (session_id, role, content, meta) VALUES (:session_id, :role, :content, :meta)""",
        {"session_id": session_id, "role": role, "content": content, "meta": meta_json},
    )
    run_execute(
        """UPDATE chat_session SET message_count = message_count + 1, updated_at = CURRENT_TIMESTAMP WHERE session_id = :session_id""",
        {"session_id": session_id},
    )


def clear_session_messages(session_id: str, open_id: str) -> bool:
    """清除该会话下全部消息并将会话 message_count 置 0。仅当会话存在且属于该 open_id 时执行，返回是否成功。"""
    session = get_session_by_session_id(session_id, open_id)
    if not session:
        return False
    run_execute("""DELETE FROM chat_message WHERE session_id = :session_id""", {"session_id": session_id})
    run_execute(
        """UPDATE chat_session SET message_count = 0, updated_at = CURRENT_TIMESTAMP
           WHERE session_id = :session_id AND user_id = :user_id""",
        {"session_id": session_id, "user_id": open_id},
    )
    return True
