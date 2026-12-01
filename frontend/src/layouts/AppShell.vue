<script setup>
import { Expand, Fold, Menu, SwitchButton } from '@element-plus/icons-vue'
import { ElMessageBox } from 'element-plus'
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import BrandMark from '@/components/BrandMark.vue'
import NavMenu from '@/components/NavMenu.vue'
import { useAuth } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuth()
const collapsed = ref(false)
const drawerVisible = ref(false)
const currentTitle = computed(() => route.meta.title || '密享云')

async function logout() {
  try {
    await ElMessageBox.confirm('确定退出当前账号？', '退出登录', {
      confirmButtonText: '退出',
      cancelButtonText: '取消',
      type: 'warning',
    })
    auth.clearSession()
    await router.replace({ name: 'login' })
  } catch {
    // The user cancelled logout.
  }
}
</script>

<template>
  <div class="app-shell" :class="{ 'sidebar-collapsed': collapsed }">
    <aside class="app-sidebar">
      <BrandMark :compact="collapsed" class="sidebar-brand" />
      <NavMenu :collapsed="collapsed" class="sidebar-nav" />
      <button
        class="collapse-button"
        type="button"
        :aria-label="collapsed ? '展开侧栏' : '收起侧栏'"
        @click="collapsed = !collapsed"
      >
        <el-icon><Expand v-if="collapsed" /><Fold v-else /></el-icon>
        <span v-if="!collapsed">收起导航</span>
      </button>
    </aside>

    <div class="app-main">
      <header class="topbar">
        <div class="topbar-title">
          <el-button
            class="mobile-menu-button"
            text
            :icon="Menu"
            aria-label="打开导航"
            @click="drawerVisible = true"
          />
          <div>
            <span class="topbar-kicker">密享云工作台</span>
            <strong>{{ currentTitle }}</strong>
          </div>
        </div>
        <div class="topbar-user">
          <el-tag v-if="auth.isAdmin.value" type="warning" effect="plain">管理员</el-tag>
          <div class="user-monogram">{{ auth.user.value?.username?.slice(0, 1) }}</div>
          <div class="user-copy">
            <strong>{{ auth.user.value?.username }}</strong>
            <span>{{ auth.user.value?.department }} · {{ auth.user.value?.rank }}</span>
          </div>
          <el-button
            text
            :icon="SwitchButton"
            aria-label="退出登录"
            title="退出登录"
            @click="logout"
          />
        </div>
      </header>

      <main class="content-area">
        <router-view v-slot="{ Component }">
          <transition name="page-fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>
    </div>

    <el-drawer
      v-model="drawerVisible"
      direction="ltr"
      size="280px"
      :with-header="false"
      class="mobile-drawer"
    >
      <BrandMark />
      <NavMenu @navigate="drawerVisible = false" />
    </el-drawer>
  </div>
</template>
