<script setup>
import {
  Collection,
  DataAnalysis,
  Files,
  Notebook,
  Odometer,
  Setting,
  UserFilled,
  Warning,
} from '@element-plus/icons-vue'
import { computed } from 'vue'
import { useRoute } from 'vue-router'

import { useAuth } from '@/stores/auth'

const emit = defineEmits(['navigate'])
const route = useRoute()
const auth = useAuth()

defineProps({
  collapsed: Boolean,
})

const groups = computed(() => {
  const workspaceItems = [
    { to: '/dashboard', label: '仪表盘', icon: Odometer },
    { to: '/files', label: '文件空间', icon: Files },
    { to: '/logs', label: '我的日志', icon: Notebook },
  ]
  const adminItems = [
    { to: '/admin/system', label: '系统初始化', icon: Setting },
    { to: '/admin/users', label: '用户管理', icon: UserFilled },
    { to: '/admin/revokes', label: '属性撤销与恢复', icon: Warning },
    { to: '/admin/files', label: '全局文件', icon: Collection },
    { to: '/admin/logs', label: '全局审计', icon: DataAnalysis },
  ]

  return [
    { label: '工作空间', items: workspaceItems },
    ...(auth.isAdmin.value
      ? [{ label: '管理控制台', items: adminItems }]
      : []),
  ]
})

function isActive(path) {
  return route.path === path
}
</script>

<template>
  <nav class="n-sidebar-nav" aria-label="主导航">
    <section v-for="group in groups" :key="group.label" class="n-nav-group">
      <span v-if="!collapsed" class="n-nav-label">{{ group.label }}</span>
      <router-link
        v-for="item in group.items"
        :key="item.to"
        :to="item.to"
        class="n-nav-link"
        :class="{ 'is-active': isActive(item.to) }"
        :title="collapsed ? item.label : undefined"
        @click="emit('navigate')"
      >
        <span class="n-nav-icon">
          <el-icon><component :is="item.icon" /></el-icon>
        </span>
        <span v-if="!collapsed" class="n-nav-text">{{ item.label }}</span>
      </router-link>
    </section>
  </nav>
</template>
