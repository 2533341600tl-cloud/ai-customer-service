import { useState, useCallback, useRef } from 'react'
import { chatAPI } from '../services/api'
import type { SSEEvent, StreamCallbacks, Reference } from '../types'

/**
 * SSE 流式响应 Hook
 * 处理服务端发送的 SSE 事件流
 */
export function useSSE() {
  const [isStreaming, setIsStreaming] = useState(false)
  const abortRef = useRef<AbortController | null>(null)

  const startStream = useCallback(
    async (sessionId: number, content: string, callbacks: StreamCallbacks) => {
      setIsStreaming(true)
      const abortController = new AbortController()
      abortRef.current = abortController

      try {
        const response = await chatAPI.sendMessage(sessionId, content)
        if (!response.ok) {
          const err = await response.json()
          throw new Error(err.detail || '请求失败')
        }

        const reader = response.body?.getReader()
        if (!reader) throw new Error('无法读取响应流')

        const decoder = new TextDecoder()
        let buffer = ''

        while (true) {
          const { done, value } = await reader.read()
          if (done) break

          buffer += decoder.decode(value, { stream: true })
          const lines = buffer.split('\n')
          buffer = lines.pop() || ''

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const event: SSEEvent = JSON.parse(line.slice(6))

                switch (event.type) {
                  case 'token':
                    callbacks.onToken?.(event.content || '')
                    break
                  case 'references':
                    callbacks.onReferences?.((event.data as Reference[]) || [])
                    break
                  case 'suggestions':
                    callbacks.onSuggestions?.((event.data as string[]) || [])
                    break
                  case 'done':
                    callbacks.onDone?.(event.message_id || 0)
                    break
                  case 'error':
                    callbacks.onError?.(event.message || '未知错误')
                    break
                }
              } catch {
                // 忽略解析错误
              }
            }
          }
        }
      } catch (error: any) {
        if (error.name !== 'AbortError') {
          callbacks.onError?.(error.message || '网络错误')
        }
      } finally {
        setIsStreaming(false)
        abortRef.current = null
      }
    },
    []
  )

  const stopStream = useCallback(() => {
    abortRef.current?.abort()
    setIsStreaming(false)
  }, [])

  return { isStreaming, startStream, stopStream }
}
