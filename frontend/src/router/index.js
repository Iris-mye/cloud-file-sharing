import { createRouter, createWebHistory } from 'vue-router'

import { getCurrentUser } from '@/api/auth'
import { useAuth } from '@/stores/auth'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/LoginView.vue'),
    meta: { guestOnly: true, title: '登录' },
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('@/views/RegisterView.vue'),
    meta: { guestOnly: true, title: '注册' },
  },
  {
    path: '/',
    component: () => import('@/layouts/AppShell.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        redirect: '/dashboard',
      },
      {
        path: 'dashboard',
        name: 'dashboard',
        component: () => import('@/views/DashboardView.vue'),
        meta: { title: '仪表盘', requiresAuth: true },
      },
      {
        path: 'files',
        name: 'files',
        component: () => import('@/views/FilesView.vue'),
        meta: { title: '文件空间', requiresAuth: true },
      },
      {
        path: 'logs',
        name: 'my-logs',
        component: () => import('@/views/MyLogsView.vue'),
        meta: { title: '我的日志', requiresAuth: true },
      },
      {
        path: 'admin/system',
        name: 'admin-system',
        component: () => import('@/views/admin/AdminSystemView.vue'),
        meta: { title: '系统初始化', requiresAuth: true, requiresAdmin: true },
      },
      {
        path: 'admin/users',
        name: 'admin-users',
        component: () => import('@/views/admin/AdminUsersView.vue'),
        meta: { title: '用户管理', requiresAuth: true, requiresAdmin: true },
      },
      {
        path: 'admin/revokes',
        name: 'admin-revokes',
        component: () => import('@/views/admin/AdminRevokesView.vue'),
        meta: { title: '属性撤销与恢复', requiresAuth: true, requiresAdmin: true },
      },
      {
        path: 'admin/files',
        name: 'admin-files',
        component: () => import('@/views/admin/AdminFilesView.vue'),
        meta: { title: '全局文件', requiresAuth: true, requiresAdmin: true },
      },
      {
        path: 'admin/logs',
        name: 'admin-logs',
        component: () => import('@/views/admin/AdminLogsView.vue'),
        meta: { title: '全局审计', requiresAuth: true, requiresAdmin: true },
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/files',
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

router.beforeEach(async (to) => {
  const auth = useAuth()

  if (auth.token.value && !auth.user.value) {
    try {
      auth.setCurrentUser(await getCurrentUser())
    } catch {
      auth.clearSession()
    }
  }

  if (to.meta.requiresAuth && !auth.isAuthenticated.value) {
    return {
      name: 'login',
      query: { redirect: to.fullPath },
    }
  }

  if (to.meta.requiresAdmin && !auth.isAdmin.value) {
    return { name: 'dashboard' }
  }

  if (to.meta.guestOnly && auth.isAuthenticated.value) {
    return { name: 'dashboard' }
  }

  return true
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · 密享云` : '密享云'
})

export default router
