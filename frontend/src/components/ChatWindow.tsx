import { useState, useEffect, useRef } from 'react'
import { useChatStore } from '../store'
import { sessionAPI } from '../services/api'
import MessageBubble from './MessageBubble'
import ChatInput from './ChatInput'
import StreamingText from './StreamingText'
import FollowupSuggestions from './FollowupSuggestions'
import { useSSE } from '../hooks/useSSE'
import type { Message, Reference } from '../types'
import toast from 'react-hot-toast'

interface Props {
  sessionId: number
  onSessionUpdate?: () => void
}

export default function ChatWindow({ sessionId, onSessionUpdate }: Props) {
  const { messages, setMessages, addMessage } = useChatStore()
  const [loading, setLoading] = useState(true)
  const [streamingContent, setStreamingContent] = useState('')
  const [streamingRefs, setStreamingRefs] = useState<Reference[]>([])
  const [followups, setFollowups] = useState<string[]>([])
  const [isStreaming, setIsStreaming] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const refsRef = useRef<Reference[]>([])
  const streamingContentRef = useRef('')
  const { startStream } = useSSE()

  // 加载历史消息
  useEffect(() => {
    const loadMessages = async () => {
      setLoading(true)
      try {
        const res = await sessionAPI.getDetail(sessionId)
        setMessages(res.data.data.messages || [])
      } catch {
        toast.error('加载消息失败')
      } finally {
        setLoading(false)
      }
    }
    loadMessages()
  }, [sessionId])

  // 自动滚动到底部
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, streamingContent])

  // 发送消息
  const handleSend = async (content: string) => {
    if (!content.trim() || isStreaming) return

    const userMsg: Message = {
      id: Date.now(),
      role: 'user',
      content,
      created_at: new Date().toISOString(),
    }
    addMessage(userMsg)

    setStreamingContent('')
    setStreamingRefs([])
    setFollowups([])
    refsRef.current = []
    streamingContentRef.current = ''
    setIsStreaming(true)

    await startStream(sessionId, content, {
      onToken: (token) => {
        streamingContentRef.current += token
        setStreamingContent((prev) => prev + token)
      },
      onReferences: (refs) => {
        setStreamingRefs(refs)
        refsRef.current = refs
      },
      onSuggestions: (questions) => {
        setFollowups(questions)
      },
      onDone: (messageId) => {
        const finalContent = streamingContentRef.current
        if (finalContent.trim()) {
          const aiMsg: Message = {
            id: messageId,
            role: 'assistant',
            content: finalContent,
            references: refsRef.current,
            created_at: new Date().toISOString(),
          }
          addMessage(aiMsg)
        }
        streamingContentRef.current = ''
        setStreamingContent('')
        setStreamingRefs([])
        refsRef.current = []
        setIsStreaming(false)
        onSessionUpdate?.()
      },
      onError: (error) => {
        toast.error(error)
        setIsStreaming(false)
        streamingContentRef.current = ''
        setStreamingContent('')
      },
    })
  }

  if (loading) {
    return (
      <div className="flex-1 flex items-center justify-center">
        <div className="animate-spin w-8 h-8 border-2 border-primary-600 border-t-transparent rounded-full" />
      </div>
    )
  }

  return (
    <div className="flex-1 flex flex-col min-h-0">
      {/* 消息列表 */}
      <div className="flex-1 overflow-y-auto px-4 py-6 space-y-4">
        {messages.length === 0 && !isStreaming && (
          <div className="text-center text-gray-400 mt-20">
            <p className="text-lg mb-2">💬 开始你的第一次对话</p>
            <p className="text-sm">在下方输入你的问题，AI 客服将为你解答</p>
          </div>
        )}

        {messages.map((msg) => (
          <MessageBubble key={msg.id} message={msg} />
        ))}

        {/* 流式输出中的消息 */}
        {isStreaming && streamingContent && (
          <div className="message-enter">
            <StreamingText
              content={streamingContent}
              references={streamingRefs}
            />
          </div>
        )}

        {/* 流式加载中但还没有内容 */}
        {isStreaming && !streamingContent && (
          <div className="flex items-center gap-2 text-gray-400 pl-4">
            <div className="flex gap-1">
              <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
              <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
              <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
            </div>
            <span className="text-sm">AI 正在思考...</span>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* 追问推荐 */}
      <FollowupSuggestions
        questions={followups}
        onSelect={(q) => handleSend(q)}
        disabled={isStreaming}
      />

      {/* 输入框 */}
      <ChatInput
        onSend={handleSend}
        disabled={isStreaming}
        placeholder={isStreaming ? 'AI 正在回复中...' : '输入你的问题，按 Enter 发送'}
      />
    </div>
  )
}
