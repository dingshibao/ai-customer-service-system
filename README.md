# AI 智能客服系统

前后端分离的智能客服系统：前端 React + 后端 FastAPI + LangChain/LangGraph。

## 项目架构概览

```
ai-customer-service-system/
├── backend/                 # 后端 (FastAPI + LangChain + LangGraph)
│   ├── app/
│   │   ├── api/             # 路由与接口
│   │   ├── core/            # 配置等核心逻辑
│   │   ├── graph/           # LangGraph 对话图
│   │   ├── services/        # 业务服务（对话服务等）
│   │   └── main.py          # 应用入口
│   ├── requirements.txt
│   └── .env.example
├── frontend/                # 前端 (React + Vite + TypeScript)
│   ├── src/
│   │   ├── api/             # 请求封装
│   │   ├── components/      # 页面组件（如 Chat）
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   ├── vite.config.ts
│   └── index.html
├── docs/
│   └── ARCHITECTURE.md      # 详细架构说明
└── README.md
```

## 技术栈

| 层级   | 技术 |
|--------|------|
| 前端   | React 18、TypeScript、Vite |
| 后端   | FastAPI、LangChain、LangGraph、LangChain-OpenAI |
| 对话   | 基于 LangGraph 的对话图，可扩展工具/多轮流程 |

## 快速开始

### 1. 后端

```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate
# Linux/Mac: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env 填写 OPENAI_API_KEY（及可选 OPENAI_BASE_URL）
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- API 文档：<http://127.0.0.1:8000/api/docs>

### 2. 前端

```bash
cd frontend
npm install
npm run dev
```

- 页面：<http://localhost:3000>  
- 开发时请求会通过 Vite 代理到后端 `http://127.0.0.1:8000`。

### 3. 使用

在浏览器打开前端地址，在输入框发送消息即可与智能客服对话。

## 环境变量（后端）

在 `backend/.env` 中配置（可参考 `.env.example`）：

- `OPENAI_API_KEY`：OpenAI API 密钥（必填，若使用 OpenAI）
- `OPENAI_BASE_URL`：可选，国内代理 base URL
- `LLM_MODEL`：模型名，默认 `gpt-4o-mini`
- `CORS_ORIGINS`：允许的前端来源，默认含 `http://localhost:3000`

## 后续可扩展

- 在 `backend/app/graph/` 中增加节点：知识库检索、工单、多步流程等
- 前端：流式输出、会话列表、历史记录、多会话
- 持久化：会话与消息存库（如 PostgreSQL + SQLAlchemy）
- 鉴权：JWT 或 OAuth2 保护 `/api` 接口

详细架构与模块说明见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)。
