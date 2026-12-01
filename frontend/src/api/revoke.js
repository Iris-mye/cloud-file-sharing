import http from './http'

export function listAttributeRevocations(userId) {
  return http.get('/admin/revoke/list', {
    params: userId ? { user_id: userId } : {},
  })
}

export function revokeUserAttribute(payload) {
  return http.post('/admin/revoke/attr', payload)
}

export function restoreUserAttribute(revokeId) {
  return http.put(`/admin/revoke/restore/${revokeId}`)
}
