"""将查询结果中的 Decimal、datetime 等转为 JSON 可序列化类型（复用于 core）。"""
from app.core.serialize import serialize_row, serialize_rows, serialize_value

__all__ = ["serialize_row", "serialize_rows", "serialize_value"]
