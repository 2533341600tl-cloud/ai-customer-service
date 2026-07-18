import axios from 'axios'
import { useAuthStore } from '../store'

// 创建 axios 实例
const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// 请求拦截器 - 添加认证头
api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().token
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截器 - 处理未授权
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      useAuthStore.getState().logout()
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export default api

// ========== 认证 API ==========

export const authAPI = {
  register: (data: {
    phone?: string
    email?: string
    password: string
    code?: string
  }) => api.post('/auth/register', data),

  login: (account: string, password: string) =>
    api.post('/auth/login', { account, password }),

  getMe: () => api.get('/auth/me'),
}

// ========== 会话 API ==========

export const sessionAPI = {
  create: (title?: string) => api.post('/sessions', { title: title || '新对话' }),

  list: () => api.get('/sessions'),

  getDetail: (sessionId: number) => api.get(`/sessions/${sessionId}`),

  delete: (sessionId: number) => api.delete(`/sessions/${sessionId}`),
}

// ========== 聊天 API ==========

export const chatAPI = {
  /** 发送消息并获得 SSE 流式响应 */
  sendMessage: (
    sessionId: number,
    content: string,
    useHistory: boolean = true
  ): Promise<Response> => {
    const token = useAuthStore.getState().token
    return fetch('/api/chat/send', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({
        session_id: sessionId,
        content,
        use_history: useHistory,
      }),
    })
  },

  submitFeedback: (messageId: number, feedback: string, feedbackText?: string) =>
    api.post('/chat/feedback', {
      message_id: messageId,
      feedback,
      feedback_text: feedbackText,
    }),
}

// ========== 知识库 API ==========

export const knowledgeAPI = {
  upload: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    const token = useAuthStore.getState().token
    return fetch('/api/knowledge/upload', {
      method: 'POST',
      headers: { Authorization: `Bearer ${token}` },
      body: formData,
    }).then((r) => r.json())
  },

  list: () => api.get('/knowledge/docs'),

  delete: (docId: number) => api.delete(`/knowledge/docs/${docId}`),

  stats: () => api.get('/knowledge/stats'),
}

// ========== 管理后台 API ==========

export const adminAPI = {
  dashboard: () => api.get('/admin/dashboard'),
  sessions: (page: number = 1, pageSize: number = 20) =>
    api.get('/admin/sessions', { params: { page, page_size: pageSize } }),
}
