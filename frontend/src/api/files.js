import http from './http'

export function uploadFile(file, accessPolicy) {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('access_policy', accessPolicy)
  return http.post('/files/upload', formData)
}

export function listFiles() {
  return http.get('/files/list')
}

export function downloadFile(fileId) {
  return http.get(`/files/download/${fileId}`, { responseType: 'blob' })
}
