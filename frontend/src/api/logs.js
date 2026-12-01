import http from './http'

export function listMyLogs() {
  return http.get('/log/me')
}

export function listAllLogs() {
  return http.get('/log/all')
}
