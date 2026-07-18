import { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import { Message } from '../types'
import { chatAPI } from '../services/api'
import { ThumbsUp, ThumbsDown, FileText, ChevronDown } from 'lucide-react'
import clsx from 'clsx'
import toast from 'react-hot-toast'

interface Props {
  message: Message
}

export default function MessageBubble({ message }: Props) {
  const [feedback, setFeedback] = useState(message.feedback)
  const [showRefs, setShowRefs] = useState(false)

  const handleFeedback = async (type: 'like' | 'dislike') => {
    if (feedback) return
    try {
      await chatAPI.submitFeedback(message.id, type)
      setFeedback(type)
      toast.success(type === 'like' ? '感谢你的反馈！' : '感谢反馈，我们会继续改进')
    } catch {
      toast.error('反馈提交失败')
    }
  }

  const isUser = message.role === 'user'

  return (
    <div className={clsx('message-enter flex gap-3', isUser ? 'justify-end' : 'justify-start')}>
      {/* AI 头像 */}
      {!isUser && (
        <div className="w-8 h-8 bg-gradient-to-br from-primary-400 to-primary-600 rounded-full flex items-center justify-center flex-shrink-0 mt-1">
          <span className="text-white text-xs font-bold">AI</span>
        </div>
      )}

      <div className={clsx('max-w-[75%]', isUser ? 'order-first' : '')}>
        {/* 消息内容 */}
        <div
          className={clsx(
            'px-4 py-3 rounded-2xl text-sm leading-relaxed',
            isUser
              ? 'bg-primary-600 text-white rounded-br-md'
              : 'bg-white border border-gray-100 shadow-sm rounded-bl-md'
          )}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap">{message.content}</p>
          ) : (
            <div className="markdown-body">
              <ReactMarkdown>{message.content}</ReactMarkdown>
            </div>
          )}

          {/* 引用来源 */}
          {!isUser && message.references && message.references.length > 0 && (
            <div className="mt-2 pt-2 border-t border-gray-100">
              <button
                onClick={() => setShowRefs(!showRefs)}
                className="flex items-center gap-1 text-xs text-gray-400 hover:text-primary-600 transition"
              >
                <FileText size={12} />
                参考来源 ({message.references.length})
                <ChevronDown
                  size={12}
                  className={clsx('transition-transform', showRefs && 'rotate-180')}
                />
              </button>
              {showRefs && (
                <div className="mt-2 space-y-1">
                  {message.references.map((ref, i) => (
                    <div key={i} className="text-xs text-gray-500 bg-gray-50 rounded px-2 py-1">
                      <span className="font-medium text-gray-600">📄 {ref.doc_name}</span>
                      <span className="text-gray-400 ml-2">
                        相关度 {(ref.score * 100).toFixed(0)}%
                      </span>
                      <p className="text-gray-400 mt-0.5 line-clamp-1">{ref.chunk_summary}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* 反馈按钮（仅AI消息） */}
        {!isUser && (
          <div className="flex items-center gap-2 mt-1 px-1">
            <button
              onClick={() => handleFeedback('like')}
              disabled={!!feedback}
              className={clsx(
                'p-1 rounded transition',
                feedback === 'like'
                  ? 'text-green-500'
                  : 'text-gray-300 hover:text-green-500'
              )}
            >
              <ThumbsUp size={14} />
            </button>
            <button
              onClick={() => handleFeedback('dislike')}
              disabled={!!feedback}
              className={clsx(
                'p-1 rounded transition',
                feedback === 'dislike'
                  ? 'text-red-500'
                  : 'text-gray-300 hover:text-red-500'
              )}
            >
              <ThumbsDown size={14} />
            </button>
          </div>
        )}
      </div>

      {/* 用户头像 */}
      {isUser && (
        <div className="w-8 h-8 bg-gray-200 rounded-full flex items-center justify-center flex-shrink-0 mt-1">
          <span className="text-gray-500 text-xs font-bold">我</span>
        </div>
      )}
    </div>
  )
}
