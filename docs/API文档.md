# API 接口文档

## 基础信息

- **Base URL**: `http://localhost:8000/api`
- **认证方式**: Bearer Token (JWT)
- **Content-Type**: `application/json`
- **流式接口**: SSE (Server-Sent Events), `text/event-stream`

---

## 一、认证模块

### 1.1 用户注册

**POST** `/api/auth/register`

```json
// 请求体
{
  "phone": "13800138000",   // 手机号（与邮箱二选一）
  "email": "user@test.com",  // 邮箱（与手机号二选一）
  "password": "123456"       // 密码，6-50位
}

// 成功响应
{
  "code": 0,
  "message": "注册成功",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "token_type": "bearer",
    "user": {
      "id": 1,
      "phone": "13800138000",
      "email": null,
      "nickname": "用户",
      "avatar_url": null
    }
  }
}
```

### 1.2 用户登录

**POST** `/api/auth/login`

```json
// 请求体
{
  "account": "13800138000",  // 手机号或邮箱
  "password": "123456"
}

// 成功响应
{
  "code": 0,
  "message": "登录成功",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "token_type": "bearer",
    "user": { "id": 1, "phone": "13800138000", ... }
  }
}
```

### 1.3 获取当前用户

**GET** `/api/auth/me`

Headers: `Authorization: Bearer <token>`

---

## 二、会话模块

### 2.1 创建会话

**POST** `/api/sessions`

```json
{
  "title": "售后服务咨询"
}
```

### 2.2 会话列表

**GET** `/api/sessions`

```json
{
  "code": 0,
  "data": {
    "sessions": [
      {
        "id": 1,
        "title": "售后服务咨询",
        "created_at": "2024-01-15T10:30:00",
        "updated_at": "2024-01-15T11:00:00",
        "message_count": 6,
        "last_message": "感谢您的咨询..."
      }
    ],
    "total": 1
  }
}
```

### 2.3 会话详情（含消息列表）

**GET** `/api/sessions/{session_id}`

```json
{
  "code": 0,
  "data": {
    "session_id": 1,
    "session_title": "售后服务咨询",
    "messages": [
      {
        "id": 1,
        "role": "user",
        "content": "如何退货？",
        "intent": null,
        "references": null,
        "feedback": null,
        "created_at": "2024-01-15T10:30:00"
      },
      {
        "id": 2,
        "role": "assistant",
        "content": "您好！退货流程如下：...",
        "intent": "after_sales",
        "references": [{
          "doc_name": "售后服务FAQ.md",
          "chunk_summary": "退货期限是自商品签收之日起7天内...",
          "score": 0.95
        }],
        "feedback": "like",
        "created_at": "2024-01-15T10:30:05"
      }
    ]
  }
}
```

### 2.4 删除会话

**DELETE** `/api/sessions/{session_id}`

---

## 三、AI 对话模块（核心）

### 3.1 发送消息（SSE 流式）

**POST** `/api/chat/send`

**Content-Type**: `application/json`
**Response**: `text/event-stream`

```json
// 请求体
{
  "session_id": 1,
  "content": "退货流程是怎样的？",
  "use_history": true  // 是否携带历史对话上下文
}
```

#### SSE 事件流格式

```
data: {"type":"references","data":[{"doc_name":"售后服务FAQ.md","chunk_summary":"退货期限是...","score":0.95}]}

data: {"type":"token","content":"您好"}

data: {"type":"token","content":"！"}

data: {"type":"token","content":"退货"}

data: {"type":"token","content":"流程"}

...更多 token...

data: {"type":"suggestions","data":["退货需要多长时间？","怎样查询退货进度？"]}

data: {"type":"done","message_id":42}
```

#### SSE 事件类型说明

| type | 说明 | 字段 |
|------|------|------|
| `references` | 检索到的知识来源 | `data`: Reference[] |
| `token` | LLM 生成的文本片段 | `content`: string |
| `suggestions` | 追问推荐问题列表 | `data`: string[] |
| `done` | 流式生成完成 | `message_id`: int |
| `error` | 错误信息 | `message`: string |

> SSE 事件按顺序推送：`references` → `token` × N → `suggestions` → `done`

### 3.2 消息反馈

**POST** `/api/chat/feedback`

```json
{
  "message_id": 42,
  "feedback": "like",        // "like" | "dislike"
  "feedback_text": "回答很准确" // 可选
}
```

---

## 四、知识库模块

### 4.1 上传文档

**POST** `/api/knowledge/upload`

**Content-Type**: `multipart/form-data`

| 参数 | 类型 | 说明 |
|------|------|------|
| `file` | File | 文档文件 (.txt/.md/.pdf, 最大20MB) |

```json
// 响应
{
  "code": 0,
  "message": "文档上传成功，正在处理中",
  "data": {
    "id": 1,
    "filename": "产品介绍.txt",
    "status": "processing",
    "chunk_count": 0
  }
}
```

### 4.2 文档列表

**GET** `/api/knowledge/docs`

### 4.3 删除文档

**DELETE** `/api/knowledge/docs/{doc_id}`

### 4.4 知识库统计

**GET** `/api/knowledge/stats`

---

## 五、管理后台

### 5.1 仪表盘

**GET** `/api/admin/dashboard`

### 5.2 全部会话

**GET** `/api/admin/sessions?page=1&page_size=20`

---

## 六、系统接口

### 6.1 健康检查

**GET** `/api/health`

### 6.2 LLM 连通性检查

**GET** `/api/health/llm`
