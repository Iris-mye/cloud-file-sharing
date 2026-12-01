<script setup>
import {
  Collection,
  DataAnalysis,
  Files,
  Notebook,
  Odometer,
  Setting,
  Warning,
  UserFilled,
} from '@element-plus/icons-vue'
import { computed, watch } from 'vue'
import { useRoute } from 'vue-router'

import { useAuth } from '@/stores/auth'

const emit = defineEmits(['navigate'])
const route = useRoute()
const auth = useAuth()
const activePath = computed(() => route.path)

defineProps({
  collapsed: Boolean,
})

watch(
  () => route.path,
  () => emit('navigate'),
)
</script>

<template>
  <el-menu
    :default-active="activePath"
    :collapse="collapsed"
    :collapse-transition="false"
    router
    class="side-menu"
    @select="emit('navigate')"
  >
    <el-menu-item index="/dashboard">
      <el-icon><Odometer /></el-icon>
      <template #title>仪表盘</template>
    </el-menu-item>
    <el-menu-item index="/files">
      <el-icon><Files /></el-icon>
      <template #title>文件空间</template>
    </el-menu-item>
    <el-menu-item index="/logs">
      <el-icon><Notebook /></el-icon>
      <template #title>我的日志</template>
    </el-menu-item>

    <template v-if="auth.isAdmin.value">
      <div v-if="!collapsed" class="menu-section-label">管理员</div>
      <el-menu-item index="/admin/system">
        <el-icon><Setting /></el-icon>
        <template #title>系统初始化</template>
      </el-menu-item>
      <el-menu-item index="/admin/users">
        <el-icon><UserFilled /></el-icon>
        <template #title>用户管理</template>
      </el-menu-item>
      <el-menu-item index="/admin/revokes">
        <el-icon><Warning /></el-icon>
        <template #title>属性撤销</template>
      </el-menu-item>
      <el-menu-item index="/admin/files">
        <el-icon><Collection /></el-icon>
        <template #title>全局文件</template>
      </el-menu-item>
      <el-menu-item index="/admin/logs">
        <el-icon><DataAnalysis /></el-icon>
        <template #title>全局审计</template>
      </el-menu-item>
    </template>
  </el-menu>
</template>
