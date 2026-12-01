import http from './http'

export function getSystemInfo() {
  return http.get('/admin/system/init')
}

export function getMasterKey() {
  return http.get('/admin/system/master-key')
}

export function listSystemAttributes() {
  return http.get('/admin/system/attributes')
}

export function getEnabledAttributes() {
  return http.get('/attributes/options')
}

export function createSystemAttribute(payload) {
  return http.post('/admin/system/attributes', payload)
}

export function updateSystemAttributeStatus(attributeId, isEnabled) {
  return http.patch(`/admin/system/attributes/${attributeId}/status`, {
    is_enabled: isEnabled,
  })
}

export function deleteSystemAttribute(attributeId) {
  return http.delete(`/admin/system/attributes/${attributeId}`)
}
