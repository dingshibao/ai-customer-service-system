# 智能客服系统 - 项目架构说明

## 1. 整体架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        浏览器 (用户)                              │
└─────────────────────────────┬───────────────────────────────────┘
                              │ HTTP / 代理
┌─────────────────────────────▼───────────────────────────────────┐
│  前端 (React + Vite)                                              │
│  - 页面与路由                                                     │
│  - 聊天组件、会话状态                                             │
│  - 调用 /api/chat 等接口                                          │
└─────────────────────────────┬───────────────────────────────────┘
                              │ REST API
┌─────────────────────────────▼───────────────────────────────────┐
│  后端 (FastAPI)                                                   │
│  - CORS、路由、请求校验                                            │
│  - API 层: /api/health, /api/chat/                                │
└─────────────────────────────┬───────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────┐
│  服务层 (Services)                                                │
│  - ChatService: 会话管理、消息格式转换、调用图                     │
└─────────────────────────────┬───────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────┐
│  对话图 (LangGraph)                                               │
│  - State: messages (LangChain BaseMessage)                        │
│  - 节点: chat (LLM 调用)                                          │
│  - 可扩展: 检索、工具、人工接管、多步流程                          │
└─────────────────────────────┬───────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────┐
│  LangChain + LLM (如 OpenAI)                                      │
└─────────────────────────────────────────────────────────────────┘
```

## 2. 后端目录与职责

| 路径 | 职责 |
|------|------|
| `app/main.py` | FastAPI 应用、CORS、挂载路由 |
| `app/core/config.py` | Pydantic Settings 配置（环境变量） |
| `app/api/health.py` | 健康检查 `/api/health` |
| `app/api/chat.py` | 对话接口 `/api/chat/`，请求/响应模型 |
| `app/services/chat_service.py` | 对话业务：消息转 LangChain、调用图、取最后一条 AI 回复 |
| `app/graph/agent.py` | LangGraph 图定义：状态、chat 节点、条件边、入口 |

### 2.1 对话流程（后端）

1. 前端 POST `/api/chat/`，Body: `{ session_id?, messages: [{ role, content }] }`。
2. `chat.py` 校验请求，调用 `chat_service.invoke(session_id, messages)`。
3. `ChatService` 将 `messages` 转为 LangChain `HumanMessage`/`AIMessage`，构造 `initial_state`。
4. `graph.invoke(initial_state, config)` 执行图；当前图仅一个 `chat` 节点，调用 LLM 生成回复。
5. 从图返回的 `state.messages` 中取最后一条 AI 消息，封装为 `ChatResponse` 返回。

### 2.2 LangGraph 扩展点

- **状态**：在 `AgentState` 中增加字段（如 `context`、`pending_tools`）。
- **节点**：在 `graph/` 下新增节点（如 `retrieve`、`tool`、`human_handoff`），在 `agent.py` 里 `add_node` 并连边。
- **边**：用 `add_conditional_edges` 实现多步、工具调用、转人工等分支。

## 3. 前端目录与职责

| 路径 | 职责 |
|------|------|
| `src/main.tsx` | React 入口，挂载根组件 |
| `src/App.tsx` | 根布局、Header、会话 ID 状态、Chat 容器 |
| `src/App.css` | 根布局样式 |
| `src/components/Chat.tsx` | 聊天 UI：消息列表、输入框、发送、loading |
| `src/components/Chat.css` | 聊天气泡与输入区样式 |
| `src/api/chat.ts` | `chatApi(sessionId, messages)` 封装 POST `/api/chat/` |

### 3.1 前端数据流

- 用户输入 → `Chat` 的 `input` 状态 → 发送时拼成 `messages`（含历史）→ `chatApi()`。
- 返回的 `session_id` 用于后续请求同一会话；`message.content` 追加到 `messages` 并展示。

### 3.2 开发代理

`vite.config.ts` 中将 `/api` 代理到 `http://127.0.0.1:8000`，前端只需请求相对路径 `/api/...`。

## 4. 接口约定

### 4.1 POST /api/chat/

- **请求体**  
  - `session_id`: string | null，首次可为 null，后续用服务端返回的 id。  
  - `messages`: Array<{ role: "user" | "assistant" | "system", content: string }>。

- **响应体**  
  - `session_id`: string  
  - `message`: { role: "assistant", content: string }  
  - `done`: boolean  

### 4.2 GET /api/health

- **响应**：`{ status: "ok", service: "ai-customer-service-backend" }`，用于存活探测。

## 5. 部署与扩展建议

- **后端**：生产可用 gunicorn + uvicorn worker，或 Docker 部署；环境变量统一用 `.env` 或平台配置。
- **前端**：`npm run build` 后把 `dist` 交给 Nginx/静态托管；需配置 Nginx 将 `/api` 反向代理到后端。
- **扩展**：知识库（RAG）、工单、多轮表单、流式 SSE、登录鉴权、会话持久化等，均可按上述模块边界在对应层实现。
