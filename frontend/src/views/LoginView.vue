<script setup>
import { ArrowRight, Lock, User } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import BrandMark from '@/components/BrandMark.vue'
import { login } from '@/api/auth'
import { useAuth } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuth()
const formRef = ref()
const loading = ref(false)
const form = reactive({
  username: '',
  password: '',
})
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

function fillDemoAccount() {
  form.username = 'demo_user'
  form.password = 'DemoPass123'
}

async function submitLogin() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    const authData = await login(form)
    auth.setSession(authData)
    ElMessage.success('登录成功')
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/dashboard'
    await router.replace(redirect)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="auth-page">
    <section class="auth-context">
      <BrandMark />
      <div class="auth-context-copy">
        <p class="context-index">CLOUD ACCESS CONTROL</p>
        <h1>文件分享，权限随属性而行。</h1>
        <div class="security-stack">
          <span>CP-ABE</span>
          <span>AES-256-GCM</span>
          <span>MINIO</span>
        </div>
      </div>
      <div class="auth-visual" aria-hidden="true">
        <div class="visual-lock">
          <el-icon><Lock /></el-icon>
        </div>
        <div class="visual-line line-one" />
        <div class="visual-line line-two" />
        <span class="visual-node node-one">POLICY</span>
        <span class="visual-node node-two">CIPHERTEXT</span>
      </div>
    </section>

    <section class="auth-form-area">
      <div class="auth-card">
        <div class="mobile-brand">
          <BrandMark />
        </div>
        <header class="auth-heading">
          <p>账号登录</p>
          <h2>进入密享云</h2>
        </header>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-position="top"
          size="large"
          @submit.prevent="submitLogin"
        >
          <el-form-item label="用户名" prop="username">
            <el-input
              v-model="form.username"
              :prefix-icon="User"
              autocomplete="username"
              placeholder="请输入用户名"
            />
          </el-form-item>
          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              :prefix-icon="Lock"
              type="password"
              show-password
              autocomplete="current-password"
              placeholder="请输入密码"
              @keyup.enter="submitLogin"
            />
          </el-form-item>
          <el-button
            type="primary"
            class="submit-button"
            :loading="loading"
            :icon="ArrowRight"
            native-type="submit"
          >
            登录
          </el-button>
        </el-form>

        <div class="demo-credentials">
          <div>
            <span>演示账号</span>
            <strong>demo_user / DemoPass123</strong>
          </div>
          <el-button text type="primary" @click="fillDemoAccount">填入</el-button>
        </div>

        <footer class="auth-footer">
          <span>还没有账号？</span>
          <router-link to="/register">创建账号</router-link>
        </footer>
      </div>
    </section>
  </main>
</template>
