import { sessionAPI } from '../services/api'
import { MessageSquare, Trash2 } from 'lucide-react'
import clsx from 'clsx'
import toast from 'react-hot-toast'

interface Session {
  id: number
  title: string
  updated_at: string
  message_count: number
  last_message?: string
}

interface Props {
  sessions: Session[]
  currentId: number | null
  onSelect: (session: Session) => void
  onRefresh: () => void
}

export default function SessionList({ sessions, currentId, onSelect, onRefresh }: Props) {
  const handleDelete = async (e: React.MouseEvent, sessionId: number) => {
    e.stopPropagation()
    if (!confirm('确定删除该会话吗？')) return
    try {
      await sessionAPI.delete(sessionId)
      toast.success('会话已删除')
      onRefresh()
    } catch {
      toast.error('删除失败')
    }
  }

  if (sessions.length === 0) {
    return (
      <div className="p-8 text-center text-gray-400">
        <MessageSquare size={40} className="mx-auto mb-3 opacity-30" />
        <p className="text-sm">暂无对话</p>
      </div>
    )
  }

  return (
    <div className="overflow-y-auto h-[calc(100%-60px)]">
      {sessions.map((session) => (
        <div
          key={session.id}
          onClick={() => onSelect(session)}
          className={clsx(
            'group flex items-start gap-3 px-4 py-3 cursor-pointer transition border-l-2',
            currentId === session.id
              ? 'bg-primary-50 border-l-primary-500'
              : 'border-l-transparent hover:bg-gray-50'
          )}
        >
          <MessageSquare
            size={18}
            className={clsx(
              'mt-0.5 flex-shrink-0',
              currentId === session.id ? 'text-primary-500' : 'text-gray-400'
            )}
          />
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-gray-800 truncate">
              {session.title || '新对话'}
            </p>
            {session.last_message && (
              <p className="text-xs text-gray-400 truncate mt-0.5">
                {session.last_message}
              </p>
            )}
            <p className="text-xs text-gray-300 mt-1">
              {session.message_count} 条消息
            </p>
          </div>
          <button
            onClick={(e) => handleDelete(e, session.id)}
            className="p-1 text-gray-300 hover:text-red-500 opacity-0 group-hover:opacity-100 transition"
          >
            <Trash2 size={14} />
          </button>
        </div>
      ))}
    </div>
  )
}
