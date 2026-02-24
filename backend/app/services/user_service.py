"""用户业务查询：调用 DAO 取数，转 Schema；聚合逻辑可在此扩展。"""
from app.dao import user_dao
from app.schemas.business import UserSchema


def list_users(limit: int = 100) -> list[UserSchema]:
    """查询用户列表。"""
    rows = user_dao.list_users(limit=limit)
    return [UserSchema.model_validate(r) for r in rows]


def get_user_by_id(user_id: int) -> UserSchema | None:
    """按主键查询单个用户。"""
    row = user_dao.get_user_by_id(user_id)
    return UserSchema.model_validate(row) if row else None


def get_user_by_open_id(open_id: str) -> UserSchema | None:
    """按 open_id 查询单个用户。"""
    row = user_dao.get_user_by_open_id(open_id)
    return UserSchema.model_validate(row) if row else None
