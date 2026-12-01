import http from './http'

export function listUsers() {
  return http.get('/admin/user/list')
}

export function getUserDetail(userId) {
  return http.get(`/admin/user/${userId}/detail`)
}

export function updateUserAttributes(payload) {
  return http.put('/admin/user/attr', payload)
}

export function updateUserStatus(userId, isEnabled) {
  return http.patch(`/admin/user/${userId}/status`, { is_enabled: isEnabled })
}

export function deleteUser(userId) {
  return http.delete(`/admin/user/${userId}`)
}

export function listAllFiles() {
  return http.get('/admin/file/list')
}

export function deleteFile(fileId) {
  return http.delete(`/admin/file/${fileId}`)
}
