// ========== 通用类型定义 ==========

export interface User {
  id: number
  phone?: string
  email?: string
  nickname: string
  avatar_url?: string
}

export interface AuthResponse {
  code: number
  message: string
  data: {
    access_token: string
    token_type: string
    user: User
  }
}

export interface Session {
  id: number
  title: string
  created_at: string
  updated_at: string
  message_count: number
  last_message?: string
}

export interface Message {
  id: number
  role: 'user' | 'assistant'
  content: string
  intent?: string
  references?: Reference[]
  feedback?: 'like' | 'dislike'
  feedback_text?: string
  created_at: string
}

export interface Reference {
  doc_name: string
  chunk_summary: string
  score: number
}

export interface KnowledgeDoc {
  id: number
  original_filename: string
  file_type: string
  file_size: number
  chunk_count: number
  status: 'pending' | 'processing' | 'completed' | 'failed'
  error_msg?: string
  created_at: string
}

export interface APIResponse<T = unknown> {
  code: number
  message: string
  data: T
}

// SSE 事件类型
export interface SSEEvent {
  type: 'token' | 'references' | 'done' | 'error' | 'thinking' | 'suggestions'
  content?: string
  data?: Reference[] | string[]
  message_id?: number
  message?: string
}

// 流式响应回调
export interface StreamCallbacks {
  onToken?: (token: string) => void
  onReferences?: (refs: Reference[]) => void
  onSuggestions?: (questions: string[]) => void
  onDone?: (messageId: number) => void
  onError?: (error: string) => void
}
