import { useState, useEffect } from 'react'
import { adminAPI } from '../services/api'
import { Users, MessageSquare, FileText, TrendingUp, ThumbsUp, ThumbsDown, BarChart3 } from 'lucide-react'
import toast from 'react-hot-toast'

export default function AdminPage() {
  const [data, setData] = useState<any>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const loadDashboard = async () => {
      try {
        const res = await adminAPI.dashboard()
        setData(res.data.data)
      } catch {
        toast.error('加载管理数据失败')
      } finally {
        setLoading(false)
      }
    }
    loadDashboard()
  }, [])

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="animate-spin w-8 h-8 border-2 border-primary-600 border-t-transparent rounded-full" />
      </div>
    )
  }

  const overview = data?.overview || {}
  const feedback = data?.feedback || {}

  const statsCards = [
    { label: '用户总数', value: overview.total_users || 0, icon: Users, color: 'text-blue-600 bg-blue-50' },
    { label: '活跃会话', value: overview.total_sessions || 0, icon: MessageSquare, color: 'text-green-600 bg-green-50' },
    { label: '消息总数', value: overview.total_messages || 0, icon: TrendingUp, color: 'text-purple-600 bg-purple-50' },
    { label: '知识文档', value: overview.total_documents || 0, icon: FileText, color: 'text-orange-600 bg-orange-50' },
  ]

  return (
    <div className="h-full overflow-y-auto p-6">
      <div className="max-w-5xl mx-auto">
        <h1 className="text-2xl font-bold text-gray-900 mb-6">管理后台</h1>

        {/* 统计卡片 */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          {statsCards.map((card) => (
            <div key={card.label} className="bg-white rounded-xl p-5 border border-gray-100 shadow-sm">
              <div className="flex items-center gap-3 mb-3">
                <div className={`p-2 rounded-lg ${card.color}`}>
                  <card.icon size={20} />
                </div>
                <span className="text-sm text-gray-500">{card.label}</span>
              </div>
              <p className="text-3xl font-bold text-gray-900">{card.value}</p>
            </div>
          ))}
        </div>

        {/* 反馈统计 */}
        <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-4 flex items-center gap-2">
            <BarChart3 size={20} className="text-gray-400" />
            用户反馈统计
          </h2>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-6">
            <div className="text-center">
              <div className="flex items-center justify-center gap-2 text-green-500 mb-2">
                <ThumbsUp size={28} />
              </div>
              <p className="text-3xl font-bold text-gray-900">{feedback.like_count || 0}</p>
              <p className="text-sm text-gray-500 mt-1">点赞数</p>
            </div>
            <div className="text-center">
              <div className="flex items-center justify-center gap-2 text-red-500 mb-2">
                <ThumbsDown size={28} />
              </div>
              <p className="text-3xl font-bold text-gray-900">{feedback.dislike_count || 0}</p>
              <p className="text-sm text-gray-500 mt-1">点踩数</p>
            </div>
            <div className="text-center">
              <div className="text-2xl mb-2">
                {feedback.like_ratio >= 80 ? '🟢' : feedback.like_ratio >= 50 ? '🟡' : '🔴'}
              </div>
              <p className="text-3xl font-bold text-gray-900">{feedback.like_ratio || 0}%</p>
              <p className="text-sm text-gray-500 mt-1">好评率</p>
            </div>
            <div className="text-center">
              <div className="text-2xl mb-2">📊</div>
              <p className="text-3xl font-bold text-gray-900">{feedback.feedback_rate || 0}%</p>
              <p className="text-sm text-gray-500 mt-1">
                反馈率
                <span className="text-xs text-gray-400 ml-1">
                  ({feedback.like_count + feedback.dislike_count || 0}/{feedback.total_ai_messages || 0})
                </span>
              </p>
            </div>
          </div>
        </div>

        {/* 今日统计 + 趋势图 */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* 今日概要 */}
          <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-6">
            <h2 className="text-lg font-semibold text-gray-800 mb-4">今日概览</h2>
            <div className="space-y-3">
              <div className="flex justify-between items-center py-2 border-b border-gray-50">
                <span className="text-gray-500">今日问答次数</span>
                <span className="text-2xl font-bold text-primary-600">
                  {overview.today_queries || 0}
                </span>
              </div>
              <div className="flex justify-between items-center py-2 border-b border-gray-50">
                <span className="text-gray-500">日均问答次数</span>
                <span className="font-semibold">
                  {data?.daily_trend
                    ? Math.round(data.daily_trend.reduce((s: number, d: any) => s + d.count, 0) / Math.max(data.daily_trend.length, 1))
                    : 0}
                </span>
              </div>
            </div>
          </div>

          {/* 7天趋势 */}
          <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-6">
            <h2 className="text-lg font-semibold text-gray-800 mb-4">近7天问答趋势</h2>
            {data?.daily_trend && (
              <div className="flex items-end gap-1 h-40">
                {data.daily_trend.map((item: any, i: number) => {
                  const maxCount = Math.max(...data.daily_trend.map((d: any) => d.count), 1)
                  const height = (item.count / maxCount) * 100
                  return (
                    <div key={i} className="flex-1 flex items-end justify-center h-full">
                      <div className="w-full flex flex-col items-center">
                        <span className="text-xs text-gray-500 mb-1">{item.count}</span>
                        <div
                          className="w-full bg-primary-200 rounded-t hover:bg-primary-300 transition min-h-[4px]"
                          style={{ height: `${Math.max(height, 4)}%` }}
                        />
                        <span className="text-xs text-gray-400 mt-1">
                          {item.date.slice(5)}
                        </span>
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
