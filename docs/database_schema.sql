-- ============================================================
-- 智能客服系统 - 数据库表设计（MySQL 示例）
-- 包含：商家、产品、订单、物流
-- 执行：mysql> source database_schema.sql  或逐条复制执行
-- ============================================================
use ai_customer_service_system;

-- -------------------- 商家 --------------------
CREATE TABLE merchant (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    name            VARCHAR(128)   NOT NULL COMMENT "商家名称",
    short_name      VARCHAR(64)    DEFAULT NULL COMMENT "简称",
    contact_phone   VARCHAR(32)    DEFAULT NULL COMMENT "联系电话",
    contact_email   VARCHAR(64)    DEFAULT NULL COMMENT "联系邮箱",
    status          TINYINT        NOT NULL DEFAULT 1 COMMENT "状态: 0禁用 1正常",
    created_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT "商家表";

-- -------------------- 产品 --------------------
CREATE TABLE product (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    merchant_id     BIGINT UNSIGNED NOT NULL COMMENT "所属商家",
    sku             VARCHAR(64)    NOT NULL COMMENT "SKU/货号",
    name            VARCHAR(256)   NOT NULL COMMENT "产品名称",
    category        VARCHAR(64)    DEFAULT NULL COMMENT "分类",
    price           DECIMAL(12,2)  NOT NULL DEFAULT 0.00 COMMENT "单价",
    stock           INT            NOT NULL DEFAULT 0 COMMENT "库存",
    unit            VARCHAR(16)    DEFAULT "件" COMMENT "单位",
    description     TEXT           DEFAULT NULL COMMENT "产品描述",
    status          TINYINT        NOT NULL DEFAULT 1 COMMENT "状态: 0下架 1上架",
    created_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_merchant_sku (merchant_id, sku),
    KEY idx_merchant (merchant_id),
    KEY idx_category (category),
    KEY idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT "产品表";


-- -------------------- 订单 --------------------
CREATE TABLE `order` (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    order_no        VARCHAR(32)    NOT NULL COMMENT "订单号",
    merchant_id     BIGINT UNSIGNED NOT NULL COMMENT "商家",
    user_id         VARCHAR(64)    NOT NULL COMMENT "用户标识(开放ID/手机等)",
    total_amount    DECIMAL(12,2)  NOT NULL DEFAULT 0.00 COMMENT "订单金额",
    status          VARCHAR(24)    NOT NULL DEFAULT "pending" COMMENT "pending/paid/shipped/completed/cancelled/refunding/refunded",
    pay_time        DATETIME       DEFAULT NULL COMMENT "支付时间",
    receiver_name   VARCHAR(64)    DEFAULT NULL COMMENT "收货人",
    receiver_phone  VARCHAR(32)    DEFAULT NULL COMMENT "收货电话",
    receiver_addr   VARCHAR(256)   DEFAULT NULL COMMENT "收货地址",
    remark          VARCHAR(256)   DEFAULT NULL COMMENT "订单备注",
    created_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_order_no (order_no),
    KEY idx_merchant (merchant_id),
    KEY idx_user (user_id),
    KEY idx_status (status),
    KEY idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT "订单表";


-- -------------------- 订单明细 --------------------
CREATE TABLE order_item (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    order_id        BIGINT UNSIGNED NOT NULL COMMENT "订单ID",
    product_id      BIGINT UNSIGNED NOT NULL COMMENT "产品ID",
    sku             VARCHAR(64)    NOT NULL COMMENT "SKU",
    product_name    VARCHAR(256)   NOT NULL COMMENT "商品名称",
    quantity        INT            NOT NULL DEFAULT 1 COMMENT "数量",
    price           DECIMAL(12,2)  NOT NULL COMMENT "单价",
    amount          DECIMAL(12,2)  NOT NULL COMMENT "小计",
    created_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    KEY idx_order (order_id),
    KEY idx_product (product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT "订单明细表";


-- -------------------- 物流单（与订单关联，一单多包裹时多条） --------------------
CREATE TABLE shipment (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    order_id        BIGINT UNSIGNED NOT NULL COMMENT "订单ID",
    shipment_no     VARCHAR(64)    NOT NULL COMMENT "运单号",
    carrier         VARCHAR(32)    NOT NULL COMMENT "承运商: SF/YTO/ZTO等",
    carrier_name    VARCHAR(64)    DEFAULT NULL COMMENT "承运商名称",
    status          VARCHAR(24)    NOT NULL DEFAULT "created" COMMENT "created/picked/transit/delivered/exception",
    shipped_at      DATETIME       DEFAULT NULL COMMENT "发货时间",
    delivered_at    DATETIME       DEFAULT NULL COMMENT "签收时间",
    receiver_addr   VARCHAR(256)   DEFAULT NULL COMMENT "投递地址",
    created_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_shipment_no (shipment_no),
    KEY idx_order (order_id),
    KEY idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT "物流单表";


-- -------------------- 物流轨迹 --------------------
CREATE TABLE shipment_track (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    shipment_id     BIGINT UNSIGNED NOT NULL COMMENT "物流单ID",
    status_desc     VARCHAR(64)    NOT NULL COMMENT "状态描述",
    location        VARCHAR(128)   DEFAULT NULL COMMENT "地点",
    occurred_at     DATETIME       NOT NULL COMMENT "发生时间",
    created_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    KEY idx_shipment (shipment_id),
    KEY idx_occurred (occurred_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT "物流轨迹表";


-- -------------------- 用户（可选：若需区分多端用户） --------------------
CREATE TABLE user (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    open_id         VARCHAR(64)    NOT NULL COMMENT "开放ID/唯一标识",
    phone           VARCHAR(32)    DEFAULT NULL,
    nickname        VARCHAR(64)    DEFAULT NULL,
    created_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_open_id (open_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT "用户表";


-- ============================================================
-- 用户会话相关（智能客服对话）
-- ============================================================

-- -------------------- 客服对话会话 --------------------
CREATE TABLE chat_session (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    session_id      VARCHAR(64)    NOT NULL COMMENT "业务会话ID，与前端/API 一致",
    user_id         VARCHAR(64)    DEFAULT NULL COMMENT "用户标识，对应 user.open_id 或匿名标识",
    merchant_id     BIGINT UNSIGNED DEFAULT NULL COMMENT "所属商家，可选",
    title           VARCHAR(256)   DEFAULT NULL COMMENT "会话摘要/首句，可选",
    status          TINYINT        NOT NULL DEFAULT 1 COMMENT "状态: 0已结束 1进行中",
    message_count   INT            NOT NULL DEFAULT 0 COMMENT "消息条数（冗余，便于列表展示）",
    created_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_session_id (session_id),
    KEY idx_user (user_id),
    KEY idx_merchant (merchant_id),
    KEY idx_status (status),
    KEY idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT "客服对话会话表";


-- -------------------- 会话消息 --------------------
CREATE TABLE chat_message (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    session_id      VARCHAR(64)    NOT NULL COMMENT "关联 chat_session.session_id",
    role            VARCHAR(16)    NOT NULL COMMENT "角色: user / assistant / system",
    content         TEXT           NOT NULL COMMENT "消息内容",
    meta            JSON           DEFAULT NULL COMMENT "扩展：意图、节点名、引用等",
    created_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    KEY idx_session (session_id),
    KEY idx_created (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT "会话消息表";


-- ============================================================
-- 关系简要说明
-- ============================================================
-- merchant       : 商家
-- product        : 产品，归属 merchant
-- order          : 订单，归属 merchant，关联 user_id
-- order_item     : 订单明细，归属 order，关联 product
-- shipment       : 物流单，归属 order，一个订单可有多条（多包裹）
-- shipment_track : 物流轨迹，归属 shipment
-- user           : 用户（可选）
-- chat_session   : 客服对话会话，可选关联 user、merchant
-- chat_message   : 会话消息，归属 chat_session（通过 session_id）
-- ============================================================
