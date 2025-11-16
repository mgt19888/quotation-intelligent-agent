import axios from 'axios'

// 创建axios实例
const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 请求拦截器
api.interceptors.request.use(
  config => {
    // 可以在这里添加token等认证信息
    return config
  },
  error => {
    return Promise.reject(error)
  }
)

// 响应拦截器
api.interceptors.response.use(
  response => {
    return response.data
  },
  error => {
    console.error('API请求错误:', error)
    return Promise.reject(error)
  }
)

// 处理流式响应
const fetchStream = async (url, data, onChunk, onStart, onEnd, onError) => {
  try {
    console.log('开始流式请求:', url, data)
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(data)
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    // 通知开始
    if (onStart) onStart()

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    console.log('开始读取流数据...')

    while (true) {
      const { value, done } = await reader.read()
      
      if (done) {
        console.log('流数据读取完成')
        break
      }
      
      // 解码新数据
      const chunk = decoder.decode(value, { stream: true })
      buffer += chunk
      
      console.log('收到原始数据块:', chunk.substring(0, 100) + (chunk.length > 100 ? '...' : ''))
      
      // 处理缓冲区中的所有完整行
      let lineEnd
      while ((lineEnd = buffer.indexOf('\n')) !== -1) {
        const line = buffer.slice(0, lineEnd).trim()
        buffer = buffer.slice(lineEnd + 1)
        
        if (line) {
          try {
            // 尝试解析为JSON
            const jsonData = JSON.parse(line)
            console.log('解析JSON数据:', jsonData)
            
            // 处理不同类型的JSON消息
            if (jsonData.type === 'chunk' && jsonData.content) {
              if (onChunk) onChunk(jsonData.content)
            } else if (jsonData.type === 'error') {
              if (onError) onError(new Error(jsonData.error || '未知错误'))
            }
            // 忽略其他类型的消息
          } catch (e) {
            console.error('解析JSON失败，作为普通文本处理:', line)
            // 非JSON格式，当作普通文本处理
            if (onChunk) onChunk(line)
          }
        }
      }
    }

    // 处理可能剩余的缓冲区内容
    if (buffer.trim()) {
      try {
        const jsonData = JSON.parse(buffer.trim())
        if (jsonData.type === 'chunk' && jsonData.content) {
          if (onChunk) onChunk(jsonData.content)
        }
      } catch (e) {
        if (onChunk) onChunk(buffer.trim())
      }
    }

    // 通知结束
    console.log('流式请求完成')
    if (onEnd) onEnd()
  } catch (error) {
    console.error('流式请求失败:', error)
    if (onError) onError(error)
  }
}

// 聊天服务API
export const chatService = {
  // 发送消息
  sendMessage: (data) => {
    return api.post('/chat/message/', data)
  },

  // 上传文档
  uploadDocument: (formData) => {
    return api.post('/document/upload/', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
  },

  // 需求分析
  analyzeRequirement: (data) => {
    return api.post('/ai/analyze/', data)
  },

  // 需求分析（流式）
  analyzeRequirementStream: (data, onChunk, onStart, onEnd, onError) => {
    return fetchStream('/api/ai/analyze/stream', data, onChunk, onStart, onEnd, onError)
  },

  // 代码生成
  generateCode: (data) => {
    return api.post('/ai/generate/', data)
  },

  // 代码生成（流式）
  generateCodeStream: (data, onChunk, onStart, onEnd, onError) => {
    return fetchStream('/api/ai/generate/stream', data, onChunk, onStart, onEnd, onError)
  },

  // 获取聊天历史
  getChatHistory: () => {
    return api.get('/chat/history/')
  },

  // 创建新会话
  createSession: (data) => {
    return api.post('/chat/session/', data)
  }
}

export default api 