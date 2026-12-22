<script setup>
import {
  Expand,
  Fold,
  SwitchButton,
  UploadFilled,
} from '@element-plus/icons-vue'
import { ElMessageBox } from 'element-plus'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import BrandMark from '@/components/BrandMark.vue'
import NavMenu from '@/components/NavMenu.vue'
import { useAuth } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuth()
const collapsed = ref(false)
const drawerVisible = ref(false)
const isNarrow = ref(false)
let narrowQuery = null
const currentTitle = computed(() => route.meta.title || '密享云')
const currentSection = computed(() =>
  route.path.startsWith('/admin') ? '管理控制台' : '工作空间',
)
const navigationLabel = computed(() => {
  if (isNarrow.value) return '打开导航'
  return collapsed.value ? '展开侧栏' : '收起侧栏'
})
const userInitial = computed(
  () => auth.user.value?.username?.slice(0, 1) || 'U',
)

function handleNarrowChange(event) {
  isNarrow.value = event.matches
}

function toggleNavigation() {
  if (isNarrow.value) {
    drawerVisible.value = true
    return
  }
  collapsed.value = !collapsed.value
}

onMounted(() => {
  narrowQuery = window.matchMedia('(max-width: 980px)')
  isNarrow.value = narrowQuery.matches
  narrowQuery.addEventListener('change', handleNarrowChange)
})

onBeforeUnmount(() => {
  narrowQuery?.removeEventListener('change', handleNarrowChange)
})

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
  <div class="n-app-shell" :class="{ 'is-collapsed': collapsed }">
    <aside class="n-sidebar" :class="{ 'is-compact': collapsed }">
      <div class="n-sidebar-head">
        <BrandMark :compact="collapsed" />
      </div>

      <NavMenu :collapsed="collapsed" />

      <div v-if="!collapsed" class="n-sidebar-footer">
        <div class="n-sidebar-user">
          <span class="n-user-avatar">{{ userInitial }}</span>
          <span class="n-sidebar-user-copy">
            <strong>{{ auth.user.value?.username }}</strong>
            <span>{{ auth.isAdmin.value ? '系统管理员' : '普通成员' }}</span>
          </span>
        </div>
      </div>
    </aside>

    <div class="n-app-main">
      <header class="n-topbar">
        <div class="n-topbar-left">
          <button
            class="n-icon-button n-sidebar-toggle"
            type="button"
            :aria-label="navigationLabel"
            :title="navigationLabel"
            @click="toggleNavigation"
          >
            <el-icon>
              <Expand v-if="isNarrow || collapsed" /><Fold v-else />
            </el-icon>
          </button>
          <span class="n-mobile-brand">密享云</span>
          <nav class="n-breadcrumb" aria-label="面包屑">
            <span>{{ currentSection }}</span>
            <i>/</i>
            <strong>{{ currentTitle }}</strong>
          </nav>
        </div>
        <div class="n-topbar-right">
          <el-button
            type="primary"
            :icon="UploadFilled"
            @click="router.push('/files')"
          >
            上传文件
          </el-button>
          <el-tag v-if="auth.isAdmin.value" type="primary" effect="light">
            管理员
          </el-tag>
          <span class="n-topbar-divider" />
          <div class="n-topbar-user">
            <span class="n-user-avatar">{{ userInitial }}</span>
            <span class="n-user-copy">
              <strong>{{ auth.user.value?.username }}</strong>
              <span>{{ auth.user.value?.department }} · {{ auth.user.value?.rank }}</span>
            </span>
          </div>
          <button
            class="n-icon-button"
            type="button"
            aria-label="退出登录"
            title="退出登录"
            @click="logout"
          >
            <el-icon><SwitchButton /></el-icon>
          </button>
        </div>
      </header>

      <main class="n-content-area">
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
      class="n-mobile-drawer"
    >
      <BrandMark />
      <NavMenu @navigate="drawerVisible = false" />
      <div class="n-drawer-identity">
        <span>{{ auth.isAdmin.value ? '管理员账号' : '普通用户' }}</span>
        <strong>{{ auth.user.value?.username }}</strong>
      </div>
    </el-drawer>
  </div>
</template>
