# RAG 知识库文档（按业务域划分）

本目录包含智能客服系统 RAG 检索用的知识库文档，数据来源与 `docs/seed_mock_data.sql` 一致，按业务域划分。所有文档已按「便于检索、话术一致、跨库关联」做了统一完善。

## 目录结构

```
rag_knowledge/
├── README.md
├── product/               # 产品知识库
│   └── 产品与商家知识库.md
├── policy/                # 政策知识库
│   └── 退换货与售后政策知识库.md
├── process_faq/           # 流程/通用 FAQ 知识库
│   └── 流程与通用FAQ知识库.md
└── logistics/             # 物流知识库
    └── 物流知识库.md
```

## 各知识库说明

| 业务域 | 目录 | 文档 | 主要支撑 Agent | 对应 mock 数据 |
|--------|------|------|----------------|----------------|
| 产品 | product/ | 产品与商家知识库.md | 售前 | merchant, product |
| 政策 | policy/ | 退换货与售后政策知识库.md | 售前、售后 | 通用政策（与订单/商家一致） |
| 流程/FAQ | process_faq/ | 流程与通用FAQ知识库.md | 售前、售后、客服 | order, order_item, merchant |
| 物流 | logistics/ | 物流知识库.md | 物流 | shipment, shipment_track |

## 文档完善要点（统一扩展内容）

各知识库在现有信息基础上做了以下扩展，便于 RAG 检索与话术统一：

- **适用范围速查**：开篇表格说明适用场景、关键凭证、关联知识库。
- **结构化表格**：条件、时效、流程等用表格呈现，便于按条件/意图命中。
- **FAQ 与常见问法**：补充常见问题与标准答复，与 Agent 需「订单号」等 prompt 一致。
- **速查表/关键词**：文末提供政策速查、流程速查或检索关键词，方便向量检索与多轮追问。
- **跨库关联**：政策/流程/物流中互相引用（如「详见政策知识库」「见物流知识库」），便于多库联合检索。

产品知识库另含：商家详情、产品规格与保养、按价格/品类/商家的推荐参考；政策知识库含换货说明与 7 天计算方式；流程知识库含订单状态与修改/取消规则；物流知识库含合作快递表、轨迹示例与查询逻辑说明。

## 构建与切分建议（Chunk 策略）

知识库在构建向量索引时，建议按**语义边界**切分，避免在表格或问答中间截断，以便检索到完整、可用的片段。

### 切分原则

| 原则 | 说明 |
|------|------|
| 边界优先 | 以 Markdown **标题**（`##`、`###`）为切分边界，每个 chunk 对应一个完整小节或子节。 |
| 不拆表 | 同一张表格整体作为一个 chunk，不在表格行中间切断。 |
| 不拆问答对 | FAQ 中每个「Q + A」整体保留在一个 chunk 内；若某节为多组短 FAQ，可 2–3 组合并为一个 chunk。 |
| 带上下文 | 每个 chunk 尽量带上**上级标题**（如「二、退货政策 > 2.1 适用条件」），便于模型和用户理解来源。 |

### 推荐粒度（按知识库）

| 知识库 | 推荐切分粒度 | 说明 |
|--------|----------------|------|
| **产品** | 按 `###`（每个商家、每个产品一条） | 如「1.1 优选生活」「2.1 家用静音加湿器」各一块；文末「品类与价格汇总」「检索与推荐参考」各一块。 |
| **政策** | 按 `###`，过长时按 `##` | 如「2.1 适用条件」「2.2 退货流程」各一块；「七、政策相关 FAQ」可每 2–3 个 Q&A 一块。 |
| **流程/FAQ** | 按 `##` 或 `###`，FAQ 按组 | 如「二、购买流程」「四、订单修改与取消」各一块；「七、通用 FAQ」每 2–3 问一块。 |
| **物流** | 按 `##` 或 `###` | 如「二、合作物流公司」「五、物流轨迹示例」「八、物流常见问题 FAQ」各一块；FAQ 可 2–3 问一块。 |

### 大小与重叠

- **单 chunk 大小**：建议 **300–600 中文字**（约 150–350 token）。过小易丢失上下文，过大易掺入无关内容、降低命中精度。若某小节超过约 600 字，可按段落再拆，仍以不拆表、不拆问答为限。
- **重叠（overlap）**：相邻 chunk 之间可保留 **50–100 字** 或 1 句重叠，减轻边界信息丢失；若严格按 `###` 切且小节独立，可不做重叠。
- **Embedding 限制**：若模型最大长度为 512 token，单 chunk 控制在 256–384 token 更稳妥，留余量给 query。

### 元数据建议（写入向量库或检索结果）

建索引时建议为每个 chunk 写入以下元数据，便于过滤与展示：

| 字段 | 说明 |
|------|------|
| `source` | 文档路径或知识库名，如 `policy/退换货与售后政策知识库.md` |
| `section` | 节标题，如 `二、退货政策`、`2.1 适用条件` |
| `domain` | 业务域：`product` / `policy` / `process_faq` / `logistics` |

检索返回时可将 `section` 或 `source` 展示给用户（如「以上内容来自：退换货与售后政策 > 退货政策」），便于溯源与多轮追问。

---

## 使用说明

- **构建 RAG**：可按业务域分别建索引（如 4 个 Milvus collection 或 4 组文档），路由时根据用户意图选择对应知识库；必要时可多库联合检索（如先政策再流程）。
- **订单号**：政策、流程、物流文档中均强调「订单号」为关键凭证，与现有 Agent 的 system_prompt（需订单号时询问用户）一致，检索时可优先保留含「订单号」的片段。

## 数据依据

- 产品/商家：`seed_mock_data.sql` 中 merchant、product 表。
- 订单/流程：order、order_item 表及状态（completed/shipped/transit）。
- 物流：shipment（SF/YTO/ZTO）、shipment_track 表及状态描述。

---

## 基于 Milvus 的构建方式

代码位于 **backend/app/rag/**，按本 README 的切块策略实现：解析 Markdown → 按 `##`/`###` 切块并带元数据 → BGE-M3 编码 → 写入 Milvus。

### 依赖

- `pymilvus`、`FlagEmbedding`（见 `backend/pyproject.toml`）。在 backend 目录执行：`uv sync` 或 `pip install pymilvus FlagEmbedding`。
- 本地或远程 Milvus 服务；环境变量 `Milvus_HOST`、`Milvus_PORT`（默认 localhost:19530）。

### 执行构建

在项目根目录或 backend 目录执行：

```bash
cd backend
python -m app.rag.build
```

可选参数：`--knowledge-root`（知识库根目录）、`--collection`（集合名，默认 `rag_knowledge`）、`--no-drop`（不删集合、追加）、`--embedding-model`（模型名）。

或在代码中调用：

```python
from app.rag import build_knowledge_base
result = build_knowledge_base(drop_before_build=True)
# result: {"files": N, "chunks": M, "inserted": K, "errors": [...]}
```

### 检索

写入后可用 `MilvusKnowledgeStore.search(query_vector, top_k=5, domain="product")` 按业务域检索；query_vector 需用同一嵌入模型（如 BGE-M3）对用户问题编码得到。
