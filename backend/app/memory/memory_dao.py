"""用户长期记忆表的数据访问。表结构见 docs/database_design.md、docs/database_schema.sql。"""
from typing import List, Optional

from app.core.database import run_query, run_execute
from app.core.serialize import serialize_row


def insert(
    user_id: str,
    content: str,
    session_id: Optional[str] = None,
    category: Optional[str] = None,
) -> Optional[int]:
    """插入一条记忆，返回自增 id。user_id 为 open_id。category 可选：preference/fact/event/other。"""
    row_id = run_execute(
        """INSERT INTO user_memory (user_id, content, session_id, category, is_superseded)
           VALUES (:user_id, :content, :session_id, :category, 0)""",
        {
            "user_id": user_id,
            "content": content[:65535],
            "session_id": session_id,
            "category": (category or "").strip() or None,
        },
    )
    return row_id


def get_by_ids(
    ids: List[int],
    user_id: str,
    category: Optional[str] = None,
) -> List[dict]:
    """按 id 列表且属于该 user_id、未失效的记忆；可选按 category 过滤。"""
    if not ids:
        return []
    placeholders = ",".join([":id_" + str(i) for i in range(len(ids))])
    params = {"user_id": user_id, **{f"id_{i}": id_ for i, id_ in enumerate(ids)}}
    sql = f"""SELECT id, user_id, content, category, session_id, is_superseded, superseded_by_id, created_at
              FROM user_memory WHERE id IN ({placeholders}) AND user_id = :user_id AND is_superseded = 0"""
    if category:
        params["category"] = category
        sql += " AND category = :category"
    sql += " ORDER BY created_at DESC"
    rows = run_query(sql, params)
    return [serialize_row(r) for r in rows] if rows else []


def mark_superseded(memory_id: int, superseded_by_id: int, user_id: str) -> None:
    """将一条记忆标记为已被新记忆取代。"""
    run_execute(
        """UPDATE user_memory SET is_superseded = 1, superseded_by_id = :by_id
           WHERE id = :id AND user_id = :user_id""",
        {"id": memory_id, "by_id": superseded_by_id, "user_id": user_id},
    )


def list_active_ids_by_user(user_id: str, limit: int = 500) -> List[int]:
    """返回某用户未失效的记忆 id 列表（按创建时间倒序），用于向量库与 MySQL 对齐。"""
    rows = run_query(
        """SELECT id FROM user_memory WHERE user_id = :user_id AND is_superseded = 0
           ORDER BY created_at DESC LIMIT :limit""",
        {"user_id": user_id, "limit": limit},
    )
    return [r["id"] for r in rows] if rows else []
