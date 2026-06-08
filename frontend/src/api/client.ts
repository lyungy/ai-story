import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 120000,
})

// 请求拦截器
api.interceptors.request.use(
  (config) => {
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器
api.interceptors.response.use(
  (response) => {
    // blob 响应（如文件导出）返回完整 response，以便前端读取 headers
    if (response.config.responseType === 'blob') {
      return response
    }
    return response.data
  },
  (error) => {
    // 提取后端返回的错误信息
    const message = error.response?.data?.detail
      || error.response?.data?.message
      || error.message
      || '请求失败'
    console.error('API Error:', message, error)
    // 将错误信息包装后抛出，方便前端展示
    return Promise.reject({ message, status: error.response?.status, raw: error })
  }
)

export default api
