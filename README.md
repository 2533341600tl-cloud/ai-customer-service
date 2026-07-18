# AI 智能客服平台个人 Demo

这是一个基于 FastAPI、React、MySQL、Chroma 和大语言模型的智能客服平台个人 Demo。项目实现了用户提问、意图识别、知识库检索、Prompt 组装、大模型生成、SSE 流式输出和引用来源展示的完整 RAG 问答链路。

当前本地演示模式使用 Ollama，不需要真实大模型 API Key。仓库中的大模型 Key 示例均已使用 `********` 脱敏。

## 核心能力

| 模块 | 能力 |
| --- | --- |
| 用户系统 | 手机号/邮箱注册登录、JWT 鉴权 |
| 会话系统 | 新建会话、会话列表、历史消息、多轮上下文 |
| AI 问答 | 意图识别、RAG 检索、Prompt 组装、LLM 回答 |
| 流式输出 | 后端 SSE，前端逐段展示 |
| 知识库 | 上传 `.txt` / `.md` / `.pdf`，解析、分块、向量化、删除 |
| 引用来源 | AI 回答展示参考文档和片段 |
| 反馈机制 | 点赞/踩和文本反馈 |
| 管理后台 | 用户、会话、消息、知识库等统计 |

## 技术栈

| 方向 | 技术 |
| --- | --- |
| 前端 | React 18、TypeScript、Vite、Tailwind CSS、Zustand、React Router |
| 后端 | FastAPI、SQLAlchemy、Pydantic、JWT、PyMySQL |
| 数据库 | MySQL |
| 向量数据库 | Chroma |
| 大模型 | Ollama，本地 Demo；OpenAI / Qwen 预留 |
| Embedding | OpenAI / Qwen / 本地 bge-m3 预留 |
| 文档解析 | `.txt`、`.md`、`.pdf`，PDF 使用 PyMuPDF |
| 流式协议 | `StreamingResponse` + SSE |

## 项目目录

```text
ai-customer-service/
├── README.md
├── 项目说明.md
├── 运行指南.md
├── backend/
│   ├── app/
│   │   ├── api/              # API 路由
│   │   ├── core/             # RAG、向量库、文档解析、流式输出
│   │   ├── models/           # 数据模型
│   │   ├── schemas/          # 请求/响应模型
│   │   └── services/         # 业务服务
│   ├── data/                 # 预置知识库文档
│   ├── migrations/init.sql   # MySQL 初始化脚本
│   └── requirements.txt
├── frontend/
│   ├── src/components/
│   ├── src/hooks/
│   ├── src/pages/
│   ├── src/services/
│   └── package.json
└── docs/
    ├── API文档.md
    ├── AI架构设计.md
    ├── 数据库设计.md
    └── 业务流程说明.md
```

## 开发节奏

| 时间 | 主要工作 |
| --- | --- |
| 第 1 天 | AI 架构设计、技术选型、数据库设计、LLM/向量库环境搭建 |
| 第 2-3 天 | 核心功能开发，重点完成 RAG 链路、流式输出、知识库上传 |
| 第 4 天 | 前端界面、测试与调优，包括 Prompt 优化和检索阈值调整 |
| 第 5 天 | 文档编写、最终检查和提交 |

## 当前测试结论

项目已经达到个人级 Demo 的核心要求：

- 可以注册、登录、创建会话和查看历史消息。
- AI 问答接口支持 SSE 流式输出。
- 预置知识库问题可以命中资料并返回引用来源。
- 知识库外问题有兜底回答，避免明显幻觉。
- 支持每日 100 次限制、单问题 500 字限制和消息反馈。

需要注意：当前本地默认配置为 `EMBEDDING_PROVIDER=none`，主要用于无外部 API Key 的本地演示。上传文档后的正式向量化检索需要配置有效 Embedding 服务，例如 OpenAI Embedding、Qwen Embedding 或本地 bge-m3。

## AI 工具与人工修改说明

本项目开发过程中使用了 Codex 和 Claude Code 辅助生成、审查和调试代码。AI 生成代码经过了人工修改和验证，主要调整包括：

- 修复 SSE 流式响应格式，避免前端回答重复。
- 修复会话命名乱码问题。
- 增加 Ollama 本地模型支持和关键词检索兜底。
- 调整依赖版本，保证本地环境可运行。
- 优化 Prompt 约束和知识库外问题兜底策略。
- 统一脱敏大模型 API Key 示例，避免泄露或误提交。

## 评估标准

| 评估项 | 比例 | 对应实现 |
| --- | --- | --- |
| AI 链路完整性 | 40% | 意图识别、RAG、LLM、流式输出、引用来源 |
| AI 工程思维 | 25% | 可替换模型、Embedding、检索阈值、兜底策略、Prompt 优化 |
| 代码质量 | 20% | 前后端分层、配置集中、模块职责清晰 |
| 数据库与 API | 15% | MySQL 表结构、认证、会话、知识库、反馈、管理接口 |

更详细的项目总结见 `项目说明.md`，本地启动方法见 `运行指南.md`。
