<script setup>
import {
  ArrowRight,
  CircleCheck,
  Key,
  Lock,
  User,
} from '@element-plus/icons-vue'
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
  <main class="n-auth-screen">
    <section class="n-auth-art">
      <BrandMark />
      <div class="n-auth-art-content">
        <span class="n-auth-kicker">Identity &amp; attributes</span>
        <h1>访问权限，<br />由<span>属性与策略</span>共同决定。</h1>
        <p class="n-auth-description">
          面向组织内部的安全文件空间。管理员分配属性，文件绑定访问策略，满足条件的成员才能查看与下载。
        </p>
        <div class="n-auth-flow" aria-label="属性访问流程">
          <div class="n-auth-flow-node">
            <span class="n-auth-flow-index">01</span>
            <strong>用户属性</strong>
            <span>部门 · 项目 · 密级</span>
          </div>
          <span class="n-auth-flow-arrow">→</span>
          <div class="n-auth-flow-node">
            <span class="n-auth-flow-index">02</span>
            <strong>访问策略</strong>
            <span>多条件组合校验</span>
          </div>
          <span class="n-auth-flow-arrow">→</span>
          <div class="n-auth-flow-node">
            <span class="n-auth-flow-index">03</span>
            <strong>授权结果</strong>
            <span>允许访问或拒绝</span>
          </div>
        </div>
        <div class="n-auth-tags">
          <span>CP-ABE</span>
          <span>AES-256-GCM</span>
          <span>AUDIT LOG</span>
        </div>
      </div>
      <footer class="n-auth-art-footer">
        <span>© 2026 密享云</span>
        <span>属性驱动访问控制</span>
      </footer>
    </section>

    <section class="n-auth-panel">
      <div class="n-auth-card">
        <div class="n-auth-mobile-brand">
          <BrandMark />
        </div>
        <span class="n-auth-eyebrow">Secure sign in</span>
        <h2>登录密享云</h2>
        <p class="n-auth-card-subtitle">使用组织账号进入受策略保护的文件空间。</p>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-position="top"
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
          <div class="n-auth-form-meta">
            <label class="n-auth-check">
              <input type="checkbox" checked />
              <span>保持登录状态</span>
            </label>
            <span class="n-auth-secure"><i />连接已加密</span>
          </div>
          <el-button
            type="primary"
            class="n-auth-submit"
            :loading="loading"
            native-type="submit"
          >
            登录 →
          </el-button>
        </el-form>

        <div class="n-auth-demo">
          <span>
            演示账号
            <code>demo_user / DemoPass123</code>
          </span>
          <el-button text type="primary" @click="fillDemoAccount">填入</el-button>
        </div>

        <footer class="n-auth-footer">
          <span>还没有账号？</span>
          <router-link to="/register">创建身份</router-link>
        </footer>
      </div>
      <p class="n-auth-help">登录即表示你同意组织的访问控制策略</p>
    </section>
  </main>
</template>
