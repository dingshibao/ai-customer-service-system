# 数据访问层：仅负责执行 SQL 与结果序列化，返回 dict/list[dict]，不依赖业务 Schema
# 使用方式: from app.dao.merchant_dao import list_merchants as dao_list_merchants, get_merchant_by_id, etc.
