import axios from 'axios'
import { ElMessage } from 'element-plus'

import { clearSession, useAuth } from '@/stores/auth'

class ApiError extends Error {
  constructor(message, status = 0, code = 0) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

const http = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 30000,
})

http.interceptors.request.use((config) => {
  const { token } = useAuth()
  if (token.value) {
    config.headers.Authorization = `Bearer ${token.value}`
  }
  return config
})

http.interceptors.response.use(
  (response) => {
    if (response.config.responseType === 'blob') {
      return response
    }
    const result = response.data
    if (result?.code !== 0) {
      const message = result?.message || '请求处理失败'
      ElMessage.error(message)
      return Promise.reject(new ApiError(message, response.status, result?.code))
    }
    return result.data
  },
  async (error) => {
    const status = error.response?.status || 0
    const message = await resolveErrorMessage(error, status)
    const isLoginRequest = error.config?.url?.includes('/users/login')

    if (status === 401) {
      if (isLoginRequest) {
        ElMessage.error(message || '用户名或密码错误')
      } else {
        clearSession()
        ElMessage.error('登录状态已失效，请重新登录')
        if (!window.location.pathname.startsWith('/login')) {
          const redirect = encodeURIComponent(
            `${window.location.pathname}${window.location.search}`,
          )
          window.location.replace(`/login?redirect=${redirect}`)
        }
      }
    } else if (status === 403) {
      ElMessage.error(message || '权限不足')
    } else if (message) {
      ElMessage.error(message)
    }

    return Promise.reject(
      new ApiError(message || '网络请求失败', status, error.response?.data?.code),
    )
  },
)

async function resolveErrorMessage(error, status) {
  const responseData = error.response?.data
  if (responseData instanceof Blob) {
    try {
      const parsed = JSON.parse(await responseData.text())
      return parsed.message || `请求失败（${status}）`
    } catch {
      return `请求失败（${status}）`
    }
  }
  return responseData?.message || error.message || `请求失败（${status}）`
}

export default http
