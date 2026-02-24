# 智能客服系统 - 数据库表设计说明

## 一、表一览与关联总图

```
                    ┌─────────────┐
                    │   user      │
                    │ (用户)      │
                    └──────┬──────┘
                           │ open_id / user_id
         ┌─────────────────┼─────────────────┐
         │                 │                 │
         ▼                 ▼                 ▼
┌─────────────┐   ┌─────────────┐   ┌─────────────────┐
│  merchant   │   │    order     │   │  chat_session   │
│  (商家)     │   │   (订单)     │   │ (客服会话)       │
└──────┬──────┘   └──────┬──────┘   └────────┬────────┘
       │                 │                    │ session_id
       │ 1               │ 1                  │
       │                  │                    ▼
       ▼ N                ▼ N           ┌─────────────────┐
┌─────────────┐   ┌─────────────┐       │  chat_message   │
│  product    │   │ order_item   │       │ (会话消息)      │
│  (产品)     │   │ (订单明细)   │       └─────────────────┘
└─────────────┘   └──────┬──────┘
       ▲                 │ product_id
       │                 │
       └─────────────────┘
                │
                │ order_id
                ▼
         ┌─────────────┐     1
         │  shipment   │ ──────── N
         │  (物流单)   │         ┌──────────────────┐
         └─────────────┘         │ shipment_track   │
                                 │ (物流轨迹)       │
                                 └──────────────────┘
```

- **merchant** ← product（一对多）、order（一对多）、chat_session（可选多对一）
- **order** ← order_item（一对多）、shipment（一对多）；order.user_id 可对应 user.open_id
- **shipment** ← shipment_track（一对多）
- **chat_session** ← chat_message（一对多，通过 session_id）；chat_session.user_id 可对应 user.open_id

---

## 二、各表字段明细

### 1. merchant（商家表）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT UNSIGNED | PK, 自增 | 主键 |
| name | VARCHAR(128) | NOT NULL | 商家名称 |
| short_name | VARCHAR(64) | | 简称 |
| contact_phone | VARCHAR(32) | | 联系电话 |
| contact_email | VARCHAR(64) | | 联系邮箱 |
| status | TINYINT | NOT NULL, 默认 1 | 0 禁用 / 1 正常 |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |

**索引**：无额外唯一/普通索引（仅 PK）。

---

### 2. product（产品表）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT UNSIGNED | PK, 自增 | 主键 |
| merchant_id | BIGINT UNSIGNED | NOT NULL | 所属商家 → merchant.id |
| sku | VARCHAR(64) | NOT NULL | SKU/货号 |
| name | VARCHAR(256) | NOT NULL | 产品名称 |
| category | VARCHAR(64) | | 分类 |
| price | DECIMAL(12,2) | NOT NULL, 默认 0 | 单价 |
| stock | INT | NOT NULL, 默认 0 | 库存 |
| unit | VARCHAR(16) | 默认 '件' | 单位 |
| description | TEXT | | 产品描述 |
| status | TINYINT | NOT NULL, 默认 1 | 0 下架 / 1 上架 |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |

**唯一键**：uk_merchant_sku (merchant_id, sku)。  
**索引**：idx_merchant, idx_category, idx_status。

**关联**：N → 1 merchant（product.merchant_id = merchant.id）。

---

### 3. order（订单表）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT UNSIGNED | PK, 自增 | 主键 |
| order_no | VARCHAR(32) | NOT NULL | 订单号 |
| merchant_id | BIGINT UNSIGNED | NOT NULL | 商家 → merchant.id |
| user_id | VARCHAR(64) | NOT NULL | 用户标识（open_id/手机等） |
| total_amount | DECIMAL(12,2) | NOT NULL, 默认 0 | 订单金额 |
| status | VARCHAR(24) | NOT NULL, 默认 pending | pending/paid/shipped/completed/cancelled/refunding/refunded |
| pay_time | DATETIME | | 支付时间 |
| receiver_name | VARCHAR(64) | | 收货人 |
| receiver_phone | VARCHAR(32) | | 收货电话 |
| receiver_addr | VARCHAR(256) | | 收货地址 |
| remark | VARCHAR(256) | | 订单备注 |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |

**唯一键**：uk_order_no (order_no)。  
**索引**：idx_merchant, idx_user, idx_status, idx_created。

**关联**：N → 1 merchant（order.merchant_id = merchant.id）；user_id 可与 user.open_id 对应（逻辑关联）。

---

### 4. order_item（订单明细表）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT UNSIGNED | PK, 自增 | 主键 |
| order_id | BIGINT UNSIGNED | NOT NULL | 订单 → order.id |
| product_id | BIGINT UNSIGNED | NOT NULL | 产品 → product.id |
| sku | VARCHAR(64) | NOT NULL | SKU（冗余） |
| product_name | VARCHAR(256) | NOT NULL | 商品名称（冗余） |
| quantity | INT | NOT NULL, 默认 1 | 数量 |
| price | DECIMAL(12,2) | NOT NULL | 单价 |
| amount | DECIMAL(12,2) | NOT NULL | 小计 |
| created_at | DATETIME | NOT NULL | 创建时间 |

**索引**：idx_order (order_id), idx_product (product_id)。

**关联**：N → 1 order（order_item.order_id = order.id），N → 1 product（order_item.product_id = product.id）。

---

### 5. shipment（物流单表）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT UNSIGNED | PK, 自增 | 主键 |
| order_id | BIGINT UNSIGNED | NOT NULL | 订单 → order.id |
| shipment_no | VARCHAR(64) | NOT NULL | 运单号 |
| carrier | VARCHAR(32) | NOT NULL | 承运商（SF/YTO/ZTO 等） |
| carrier_name | VARCHAR(64) | | 承运商名称 |
| status | VARCHAR(24) | NOT NULL, 默认 created | created/picked/transit/delivered/exception |
| shipped_at | DATETIME | | 发货时间 |
| delivered_at | DATETIME | | 签收时间 |
| receiver_addr | VARCHAR(256) | | 投递地址 |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |

**唯一键**：uk_shipment_no (shipment_no)。  
**索引**：idx_order (order_id), idx_status。

**关联**：N → 1 order（shipment.order_id = order.id）；一单多包裹时同一订单可有多条 shipment。

---

### 6. shipment_track（物流轨迹表）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT UNSIGNED | PK, 自增 | 主键 |
| shipment_id | BIGINT UNSIGNED | NOT NULL | 物流单 → shipment.id |
| status_desc | VARCHAR(64) | NOT NULL | 状态描述 |
| location | VARCHAR(128) | | 地点 |
| occurred_at | DATETIME | NOT NULL | 发生时间 |
| created_at | DATETIME | NOT NULL | 创建时间 |

**索引**：idx_shipment (shipment_id), idx_occurred (occurred_at)。

**关联**：N → 1 shipment（shipment_track.shipment_id = shipment.id）。

---

### 7. user（用户表，可选）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT UNSIGNED | PK, 自增 | 主键 |
| open_id | VARCHAR(64) | NOT NULL | 开放ID/唯一标识 |
| phone | VARCHAR(32) | | 手机号 |
| nickname | VARCHAR(64) | | 昵称 |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |

**唯一键**：uk_open_id (open_id)。

**关联**：order.user_id、chat_session.user_id 可逻辑关联 user.open_id。

---

### 8. chat_session（客服对话会话表）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT UNSIGNED | PK, 自增 | 主键 |
| session_id | VARCHAR(64) | NOT NULL | 业务会话ID，与前端/API 一致 |
| user_id | VARCHAR(64) | | 用户标识（user.open_id 或匿名） |
| merchant_id | BIGINT UNSIGNED | | 所属商家 → merchant.id（可选） |
| title | VARCHAR(256) | | 会话摘要/首句 |
| status | TINYINT | NOT NULL, 默认 1 | 0 已结束 / 1 进行中 |
| message_count | INT | NOT NULL, 默认 0 | 消息条数（冗余） |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 更新时间 |

**唯一键**：uk_session_id (session_id)。  
**索引**：idx_user, idx_merchant, idx_status, idx_created。

**关联**：user_id 可对应 user.open_id；merchant_id 可对应 merchant.id；与 chat_message 通过 session_id 一对多。

---

### 9. chat_message（会话消息表）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | BIGINT UNSIGNED | PK, 自增 | 主键 |
| session_id | VARCHAR(64) | NOT NULL | 关联 chat_session.session_id |
| role | VARCHAR(16) | NOT NULL | user / assistant / system |
| content | TEXT | NOT NULL | 消息内容 |
| meta | JSON | | 扩展：意图、节点名、引用等 |
| created_at | DATETIME | NOT NULL | 发送时间 |

**索引**：idx_session (session_id), idx_created。

**关联**：N → 1 chat_session（chat_message.session_id = chat_session.session_id）。

---

## 三、关联关系汇总

| 父表 | 子表 | 关联字段 | 关系 |
|------|------|----------|------|
| merchant | product | product.merchant_id → merchant.id | 1 : N |
| merchant | order | order.merchant_id → merchant.id | 1 : N |
| merchant | chat_session | chat_session.merchant_id → merchant.id | 1 : N（可选） |
| order | order_item | order_item.order_id → order.id | 1 : N |
| product | order_item | order_item.product_id → product.id | 1 : N |
| order | shipment | shipment.order_id → order.id | 1 : N |
| shipment | shipment_track | shipment_track.shipment_id → shipment.id | 1 : N |
| user | order | order.user_id ↔ user.open_id | 逻辑 N : 1 |
| user | chat_session | chat_session.user_id ↔ user.open_id | 逻辑 N : 1 |
| chat_session | chat_message | chat_message.session_id → chat_session.session_id | 1 : N |

---

## 四、建表脚本

见同目录 **`database_schema.sql`**，在 MySQL 中按需执行并调整字段/索引。
