# AI智能客服系统 - 后端服务

## 技术栈

| 层级 | 技术选型 | 说明 |
|------|---------|------|
| Web框架 | FastAPI | 高性能异步框架，原生支持SSE |
| ORM | SQLAlchemy | Python最成熟的ORM |
| 数据库 | MySQL 8.0 | 结构化数据存储 |
| 向量数据库 | Chroma | 轻量级向量数据库，支持本地持久化 |
| LLM | OpenAI API / 通义千问 / Ollama | 可灵活切换 |
| Embedding | OpenAI text-embedding-3-small | 可选本地 bge-m3 |

## 项目结构

```
backend/
├── app/
│   ├── main.py              # FastAPI入口，路由注册
│   ├── config.py            # 全局配置（pydantic-settings）
│   ├── models/              # SQLAlchemy数据模型
│   │   └── __init__.py      # User, Session, Message, KnowledgeDoc
│   ├── schemas/             # Pydantic请求/响应模型
│   │   └── __init__.py
│   ├── api/                 # API路由层
│   │   ├── auth.py          # 认证接口（注册/登录）
│   │   ├── sessions.py      # 会话管理接口
│   │   ├── chat.py          # AI对话接口（SSE流式）
│   │   ├── knowledge.py     # 知识库管理接口
│   │   └── admin.py         # 管理后台接口
│   ├── services/            # 业务逻辑层
│   │   ├── auth_service.py  # JWT认证服务
│   │   ├── session_service.py # 会话管理服务
│   │   ├── rag_service.py   # RAG核心服务（检索+生成）
│   │   ├── llm_service.py   # LLM调用服务
│   │   └── knowledge_service.py # 知识库服务
│   ├── core/                # 核心组件
│   │   ├── embedding.py     # 向量化服务
│   │   ├── vector_store.py  # 向量数据库操作
│   │   ├── document_parser.py # 文档解析+分块
│   │   ├── prompt_templates.py # Prompt模板
│   │   └── streaming.py     # SSE流式服务
│   └── middleware/
│       └── rate_limit.py    # 限流中间件
├── migrations/
│   └── init.sql             # 数据库建表脚本
├── data/                    # 示例知识库文档
│   ├── product_intro.txt
│   ├── after_sales_faq.md
│   └── return_policy.txt
├── requirements.txt
├── .env.example
└── README.md
```

## 快速启动

### 1. 环境准备
```bash
# Python >= 3.10
python --version

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置环境变量
```bash
cp .env.example .env
# 编辑 .env 文件，填入实际的 API Key 等配置
```

### 3. 初始化数据库
```bash
# 确保 MySQL 已启动，创建数据库
mysql -u root -p < migrations/init.sql
```

### 4. 启动服务
```bash
# 开发模式
python -m app.main

# 或使用 uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 5. 访问API文档
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## LLM 配置说明

### 方式一：OpenAI API
```env
LLM_PROVIDER=openai
OPENAI_API_KEY=********
OPENAI_API_BASE=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini
```

### 方式二：通义千问（阿里云）
```env
LLM_PROVIDER=qwen
DASHSCOPE_API_KEY=********
QWEN_MODEL=qwen-turbo
```

### 方式三：本地 Ollama（免费）
```bash
# 先安装并启动 Ollama
ollama pull qwen2:7b
```
```env
LLM_PROVIDER=ollama
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=qwen2:7b
```

## 核心接口说明

| 接口 | 方法 | 说明 |
|------|------|------|
| /api/auth/register | POST | 用户注册 |
| /api/auth/login | POST | 用户登录 |
| /api/sessions | POST/GET | 创建/获取会话 |
| /api/sessions/{id} | GET | 获取会话消息 |
| /api/chat/send | POST | AI对话（SSE流式） |
| /api/chat/feedback | POST | 消息反馈 |
| /api/knowledge/upload | POST | 上传知识文档 |
| /api/knowledge/docs | GET | 文档列表 |
| /api/knowledge/docs/{id} | DELETE | 删除文档 |
| /api/admin/dashboard | GET | 管理仪表盘 |
