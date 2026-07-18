import ReactMarkdown from 'react-markdown'
import type { Reference } from '../types'

interface Props {
  content: string
  references: Reference[]
}

export default function StreamingText({ content, references }: Props) {
  return (
    <div className="flex gap-3">
      <div className="w-8 h-8 bg-gradient-to-br from-primary-400 to-primary-600 rounded-full flex items-center justify-center flex-shrink-0 mt-1">
        <span className="text-white text-xs font-bold">AI</span>
      </div>
      <div className="max-w-[75%]">
        <div className="px-4 py-3 bg-white border border-gray-100 shadow-sm rounded-2xl rounded-bl-md text-sm leading-relaxed">
          <div className="markdown-body cursor-blink">
            <ReactMarkdown>{content || '...'}</ReactMarkdown>
          </div>
        </div>
      </div>
    </div>
  )
}
