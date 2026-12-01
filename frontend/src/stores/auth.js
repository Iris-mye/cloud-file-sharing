import { computed, ref } from 'vue'

const TOKEN_KEY = 'cpabe_access_token'
const USER_KEY = 'cpabe_current_user'

function readStoredUser() {
  try {
    const value = localStorage.getItem(USER_KEY)
    return value ? JSON.parse(value) : null
  } catch {
    localStorage.removeItem(USER_KEY)
    return null
  }
}

const token = ref(localStorage.getItem(TOKEN_KEY) || '')
const user = ref(readStoredUser())
const isAuthenticated = computed(() => Boolean(token.value))
const isAdmin = computed(() => user.value?.system_role === 'ADMIN')

export function setSession(authData) {
  token.value = authData.access_token
  user.value = authData.user
  localStorage.setItem(TOKEN_KEY, authData.access_token)
  localStorage.setItem(USER_KEY, JSON.stringify(authData.user))
}

export function setCurrentUser(nextUser) {
  user.value = nextUser
  localStorage.setItem(USER_KEY, JSON.stringify(nextUser))
}

export function clearSession() {
  token.value = ''
  user.value = null
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

export function useAuth() {
  return {
    token,
    user,
    isAuthenticated,
    isAdmin,
    setSession,
    setCurrentUser,
    clearSession,
  }
}
