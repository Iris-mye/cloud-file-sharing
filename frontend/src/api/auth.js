import http from './http'

export function login(payload) {
  return http.post('/users/login', payload)
}

export function register(payload) {
  return http.post('/users/register', payload)
}

export function getCurrentUser() {
  return http.get('/users/me')
}
