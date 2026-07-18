# AI智能客服系统 - 前端

## 技术栈

| 类别 | 技术 | 说明 |
|------|------|------|
| 框架 | React 18 + TypeScript | 类型安全的前端框架 |
| 构建工具 | Vite 5 | 极速开发体验 |
| 路由 | React Router v6 | SPA 路由管理 |
| 状态管理 | Zustand | 轻量级状态管理 |
| 样式 | Tailwind CSS | 原子化CSS框架 |
| 图标 | Lucide React | 简洁图标库 |
| Markdown | react-markdown | AI回复渲染 |
| 通知 | react-hot-toast | 轻量通知提示 |

## 项目结构

```
frontend/
├── src/
│   ├── components/          # 可复用组件
│   │   ├── Layout.tsx       # 页面布局（侧边栏+内容区）
│   │   ├── ChatWindow.tsx   # 对话窗口（消息列表+输入框）
│   │   ├── MessageBubble.tsx # 消息气泡（支持Markdown渲染）
│   │   ├── ChatInput.tsx    # 聊天输入框（Enter发送）
│   │   ├── StreamingText.tsx # 流式文本展示（打字效果）
│   │   └── SessionList.tsx  # 会话列表
│   ├── pages/               # 页面组件
│   │   ├── LoginPage.tsx    # 登录/注册页
│   │   ├── ChatPage.tsx     # 对话主页
│   │   ├── KnowledgePage.tsx # 知识库管理页
│   │   └── AdminPage.tsx    # 管理后台页
│   ├── services/
│   │   └── api.ts           # API 封装（axios + fetch SSE）
│   ├── hooks/
│   │   └── useSSE.ts        # SSE流式响应Hook
│   ├── store/
│   │   └── index.ts         # Zustand 状态管理
│   ├── types/
│   │   └── index.ts         # TypeScript 类型定义
│   ├── App.tsx              # 根组件（路由配置）
│   ├── main.tsx             # 入口文件
│   └── index.css            # 全局样式（Tailwind + 自定义）
├── index.html
├── package.json
├── vite.config.ts
├── tsconfig.json
└── tailwind.config.js
```

## 快速启动

```bash
# 安装依赖
npm install

# 开发模式启动
npm run dev
# 访问 http://localhost:3000

# 构建生产版本
npm run build
```

## 核心功能

### 1. 流式对话（SSE）
- 基于 Fetch API + ReadableStream 实现 SSE 流式接收
- 实时逐字显示 AI 回复（打字效果）
- 流式过程中展示引用来源

### 2. 会话管理
- 创建/删除会话
- 会话列表，显示最后一条消息预览
- 点击切换会话，加载历史消息

### 3. 知识库管理
- 文件拖拽/点击上传（.txt / .md / .pdf）
- 文档状态展示（等待/处理中/完成/失败）
- 统计面板（文档数、分块数）

### 4. 消息反馈
- 点赞/踩 按钮
- 反馈状态持久化

### 5. 管理后台
- 系统概览统计
- 近7天问答趋势图
