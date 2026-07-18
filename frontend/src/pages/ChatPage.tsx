import { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useChatStore, useAuthStore } from '../store'
import { sessionAPI } from '../services/api'
import ChatWindow from '../components/ChatWindow'
import SessionList from '../components/SessionList'
import { Plus, PanelLeftClose, PanelLeft } from 'lucide-react'
import toast from 'react-hot-toast'

export default function ChatPage() {
  const { sessionId } = useParams()
  const navigate = useNavigate()
  const {
    currentSessionId, setCurrentSession,
    sessions, setSessions,
    messages, setMessages,
  } = useChatStore()
  const [showSidebar, setShowSidebar] = useState(true)
  const [loading, setLoading] = useState(false)

  // 加载会话列表
  const loadSessions = async () => {
    try {
      const res = await sessionAPI.list()
      setSessions(res.data.data.sessions || [])
    } catch (error) {
      toast.error('加载会话列表失败')
    }
  }

  useEffect(() => {
    loadSessions()
  }, [])

  // 根据 URL 参数加载指定会话
  useEffect(() => {
    if (sessionId) {
      setCurrentSession(Number(sessionId))
    } else if (sessions.length > 0 && !currentSessionId) {
      // 自动选择最近会话
      setCurrentSession(sessions[0].id)
      navigate(`/chat/${sessions[0].id}`, { replace: true })
    }
  }, [sessionId, sessions])

  // 创建新会话
  const handleNewSession = async () => {
    try {
      const res = await sessionAPI.create()
      const newId = res.data.data.session_id
      await loadSessions()
      setCurrentSession(newId)
      setMessages([])
      navigate(`/chat/${newId}`)
      toast.success('新对话已创建')
    } catch {
      toast.error('创建会话失败')
    }
  }

  // 选择会话
  const handleSelectSession = (session: any) => {
    setCurrentSession(session.id)
    navigate(`/chat/${session.id}`)
  }

  return (
    <div className="flex h-full">
      {/* 会话列表侧边栏 */}
      <div
        className={`${
          showSidebar ? 'w-72' : 'w-0'
        } border-r border-gray-200 bg-white transition-all duration-200 overflow-hidden flex-shrink-0`}
      >
        <div className="flex items-center justify-between p-4 border-b border-gray-100">
          <h2 className="font-semibold text-gray-800">会话列表</h2>
          <button
            onClick={handleNewSession}
            className="p-2 hover:bg-primary-50 text-primary-600 rounded-lg transition"
            title="新建对话"
          >
            <Plus size={20} />
          </button>
        </div>
        <SessionList
          sessions={sessions}
          currentId={currentSessionId}
          onSelect={handleSelectSession}
          onRefresh={loadSessions}
        />
      </div>

      {/* 对话区域 */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* 顶部栏 */}
        <div className="flex items-center gap-3 px-4 py-3 border-b border-gray-200 bg-white">
          <button
            onClick={() => setShowSidebar(!showSidebar)}
            className="p-2 hover:bg-gray-100 rounded-lg transition"
          >
            {showSidebar ? <PanelLeftClose size={20} /> : <PanelLeft size={20} />}
          </button>
          <h2 className="font-semibold text-gray-800 truncate">
            {currentSessionId
              ? sessions.find((s) => s.id === currentSessionId)?.title || '对话'
              : '选择或创建对话'
            }
          </h2>
        </div>

        {/* 对话窗口 */}
        {currentSessionId ? (
          <ChatWindow sessionId={currentSessionId} onSessionUpdate={loadSessions} />
        ) : (
          <div className="flex-1 flex items-center justify-center text-gray-400">
            <div className="text-center">
              <p className="text-lg mb-2">👋 欢迎使用 AI 智能客服</p>
              <p className="text-sm">请创建新对话或选择已有会话开始</p>
              <button
                onClick={handleNewSession}
                className="mt-4 px-6 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition"
              >
                开始新对话
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
