import { ArrowRight } from 'lucide-react'

interface Props {
  questions: string[]
  onSelect: (question: string) => void
  disabled?: boolean
}

export default function FollowupSuggestions({ questions, onSelect, disabled }: Props) {
  if (!questions.length) return null

  return (
    <div className="px-4 pb-3">
      <p className="text-xs text-gray-400 mb-2">💡 你可能还想问：</p>
      <div className="flex flex-wrap gap-2">
        {questions.map((q, i) => (
          <button
            key={i}
            onClick={() => onSelect(q)}
            disabled={disabled}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-gray-50 hover:bg-primary-50 
                       text-gray-600 hover:text-primary-700 text-sm rounded-full border border-gray-200
                       hover:border-primary-200 transition disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {q}
            <ArrowRight size={14} />
          </button>
        ))}
      </div>
    </div>
  )
}
