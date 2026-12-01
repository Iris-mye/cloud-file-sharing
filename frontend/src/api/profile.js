import http from './http'

export function getMyAttributes() {
  return http.get('/users/me/attributes')
}
