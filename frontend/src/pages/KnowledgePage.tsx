import { useState, useEffect, useRef } from 'react'
import { knowledgeAPI } from '../services/api'
import type { KnowledgeDoc } from '../types'
import { Upload, Trash2, FileText, CheckCircle, Loader, XCircle, Clock } from 'lucide-react'
import clsx from 'clsx'
import toast from 'react-hot-toast'

export default function KnowledgePage() {
  const [docs, setDocs] = useState<KnowledgeDoc[]>([])
  const [stats, setStats] = useState<any>({})
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const loadData = async () => {
    try {
      const [docsRes, statsRes] = await Promise.all([
        knowledgeAPI.list(),
        knowledgeAPI.stats(),
      ])
      setDocs(docsRes.data.data.docs || [])
      setStats(statsRes.data.data || {})
    } catch {
      toast.error('加载知识库数据失败')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [])

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return

    // 验证文件类型
    const ext = file.name.split('.').pop()?.toLowerCase()
    if (!['txt', 'md', 'pdf'].includes(ext || '')) {
      toast.error('仅支持 .txt / .md / .pdf 格式')
      return
    }

    // 验证文件大小（20MB）
    if (file.size > 20 * 1024 * 1024) {
      toast.error('文件大小不能超过 20MB')
      return
    }

    setUploading(true)
    try {
      const res = await knowledgeAPI.upload(file)
      if (res.code === 0) {
        toast.success('文档上传成功，正在处理中...')
        loadData()
      } else {
        toast.error(res.message || '上传失败')
      }
    } catch {
      toast.error('上传失败，请重试')
    } finally {
      setUploading(false)
      if (fileInputRef.current) {
        fileInputRef.current.value = ''
      }
    }
  }

  const handleDelete = async (docId: number, filename: string) => {
    if (!confirm(`确定删除文档 "${filename}" 吗？此操作不可撤销。`)) return
    try {
      await knowledgeAPI.delete(docId)
      toast.success('文档已删除')
      loadData()
    } catch {
      toast.error('删除失败')
    }
  }

  const statusConfig: Record<string, { icon: React.ReactNode; label: string; color: string }> = {
    pending: { icon: <Clock size={14} />, label: '等待处理', color: 'text-yellow-600 bg-yellow-50' },
    processing: { icon: <Loader size={14} className="animate-spin" />, label: '处理中', color: 'text-blue-600 bg-blue-50' },
    completed: { icon: <CheckCircle size={14} />, label: '已完成', color: 'text-green-600 bg-green-50' },
    failed: { icon: <XCircle size={14} />, label: '失败', color: 'text-red-600 bg-red-50' },
  }

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="animate-spin w-8 h-8 border-2 border-primary-600 border-t-transparent rounded-full" />
      </div>
    )
  }

  return (
    <div className="h-full overflow-y-auto p-6">
      <div className="max-w-4xl mx-auto">
        {/* 头部 */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">知识库管理</h1>
            <p className="text-sm text-gray-500 mt-1">
              上传文档构建知识库，AI 将基于这些内容回答问题
            </p>
          </div>
          <label className={clsx(
            'flex items-center gap-2 px-5 py-2.5 bg-primary-600 text-white rounded-xl cursor-pointer hover:bg-primary-700 transition font-medium',
            uploading && 'opacity-50 pointer-events-none'
          )}>
            <Upload size={18} />
            {uploading ? '上传中...' : '上传文档'}
            <input
              ref={fileInputRef}
              type="file"
              accept=".txt,.md,.pdf"
              onChange={handleUpload}
              className="hidden"
              disabled={uploading}
            />
          </label>
        </div>

        {/* 统计卡片 */}
        <div className="grid grid-cols-3 gap-4 mb-6">
          {[
            { label: '文档总数', value: stats.total_documents || 0 },
            { label: '已处理', value: stats.completed_documents || 0 },
            { label: '向量块数', value: stats.total_chunks || 0 },
          ].map((item) => (
            <div key={item.label} className="bg-white rounded-xl p-4 border border-gray-100 shadow-sm">
              <p className="text-2xl font-bold text-gray-900">{item.value}</p>
              <p className="text-sm text-gray-500">{item.label}</p>
            </div>
          ))}
        </div>

        {/* 文档列表 */}
        <div className="bg-white rounded-xl border border-gray-100 shadow-sm overflow-hidden">
          {docs.length === 0 ? (
            <div className="p-12 text-center text-gray-400">
              <FileText size={48} className="mx-auto mb-3 opacity-30" />
              <p className="text-lg mb-1">还没有文档</p>
              <p className="text-sm">点击"上传文档"开始构建知识库</p>
            </div>
          ) : (
            <div className="divide-y divide-gray-50">
              {docs.map((doc) => {
                const status = statusConfig[doc.status] || statusConfig.pending
                return (
                  <div key={doc.id} className="flex items-center gap-4 px-6 py-4 hover:bg-gray-50 transition">
                    <FileText size={20} className="text-gray-400 flex-shrink-0" />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-gray-800 truncate">
                        {doc.original_filename}
                      </p>
                      <p className="text-xs text-gray-400 mt-0.5">
                        {formatFileSize(doc.file_size)} · {doc.chunk_count} 个分块 · {doc.file_type.toUpperCase()}
                      </p>
                    </div>
                    <span className={clsx('inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium', status.color)}>
                      {status.icon}
                      {status.label}
                    </span>
                    <button
                      onClick={() => handleDelete(doc.id, doc.original_filename)}
                      className="p-2 text-gray-300 hover:text-red-500 transition"
                    >
                      <Trash2 size={16} />
                    </button>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
