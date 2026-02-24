"""
数据库表信息查询 API（基于 SQLAlchemy Inspector）
"""
from fastapi import APIRouter, HTTPException

from app.core.database import (
    get_table_names,
    get_table_info,
    get_all_tables_info,
)

router = APIRouter()


@router.get("/tables", summary="获取所有表名")
def list_tables():
    """返回当前数据库下所有表名。"""
    try:
        names = get_table_names()
        return {"tables": names}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tables/info", summary="获取所有表详细信息")
def list_tables_info():
    """返回所有表的列、主键、索引等信息。"""
    try:
        return {"tables": get_all_tables_info()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/tables/{table_name}", summary="获取单表详细信息")
def table_detail(table_name: str):
    """返回指定表的列、主键、索引、外键等信息。"""
    try:
        tables = get_table_names()
        if table_name not in tables:
            raise HTTPException(status_code=404, detail=f"表不存在: {table_name}")
        return get_table_info(table_name)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
