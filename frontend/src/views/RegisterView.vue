<script setup>
import { ArrowLeft, ArrowRight } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'

import BrandMark from '@/components/BrandMark.vue'
import { register } from '@/api/auth'
import { useAttributeDictionary } from '@/stores/attributes'

const router = useRouter()
const attributeDictionary = useAttributeDictionary()
const formRef = ref()
const loading = ref(false)
const departmentOptions = computed(
  () => attributeDictionary.optionsByType.value.department || [],
)
const rankOptions = computed(
  () => attributeDictionary.optionsByType.value.rank || [],
)
const roleOptions = computed(
  () => attributeDictionary.optionsByType.value.role || [],
)
const form = reactive({
  username: '',
  password: '',
  confirmPassword: '',
  department: '',
  rank: '',
  role: '',
})

const validatePasswordConfirmation = (_rule, value, callback) => {
  if (!value) callback(new Error('请再次输入密码'))
  else if (value !== form.password) callback(new Error('两次输入的密码不一致'))
  else callback()
}

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 50, message: '用户名长度需为 3-50 个字符', trigger: 'blur' },
    {
      pattern: /^[A-Za-z0-9_]+$/,
      message: '用户名仅支持字母、数字和下划线',
      trigger: 'blur',
    },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 8, max: 72, message: '密码长度需为 8-72 个字符', trigger: 'blur' },
  ],
  confirmPassword: [{ validator: validatePasswordConfirmation, trigger: 'blur' }],
  department: [{ required: true, message: '请选择部门', trigger: 'change' }],
  rank: [{ required: true, message: '请选择职级', trigger: 'change' }],
  role: [{ required: true, message: '请选择角色属性', trigger: 'change' }],
}

async function submitRegistration() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  loading.value = true
  try {
    await register({
      username: form.username,
      password: form.password,
      department: form.department,
      rank: form.rank,
      role: form.role,
    })
    ElMessage.success('注册成功，请登录')
    await router.replace({ name: 'login' })
  } finally {
    loading.value = false
  }
}

async function loadAttributeOptions() {
  await attributeDictionary.refreshAttributeOptions()
}

onMounted(loadAttributeOptions)
</script>

<template>
  <main class="auth-page register-page">
    <section class="auth-context">
      <BrandMark />
      <div class="auth-context-copy">
        <p class="context-index">IDENTITY & ATTRIBUTES</p>
        <h1>用真实业务属性，定义文件访问边界。</h1>
        <div class="security-stack">
          <span>DEPARTMENT</span>
          <span>RANK</span>
          <span>ROLE</span>
        </div>
      </div>
      <router-link to="/login" class="back-link">
        <el-icon><ArrowLeft /></el-icon>
        返回登录
      </router-link>
    </section>

    <section class="auth-form-area">
      <div class="auth-card register-card">
        <div class="mobile-brand">
          <BrandMark />
        </div>
        <header class="auth-heading">
          <p>账号注册</p>
          <h2>创建访问身份</h2>
        </header>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-position="top"
          size="large"
          @submit.prevent="submitRegistration"
        >
          <div class="form-grid">
            <el-form-item label="用户名" prop="username">
              <el-input v-model="form.username" autocomplete="username" />
            </el-form-item>
            <el-form-item label="角色属性" prop="role">
              <el-select v-model="form.role" placeholder="选择角色">
                <el-option
                  v-for="role in roleOptions"
                  :key="role"
                  :label="role"
                  :value="role"
                />
              </el-select>
            </el-form-item>
            <el-form-item label="密码" prop="password">
              <el-input
                v-model="form.password"
                type="password"
                show-password
                autocomplete="new-password"
              />
            </el-form-item>
            <el-form-item label="确认密码" prop="confirmPassword">
              <el-input
                v-model="form.confirmPassword"
                type="password"
                show-password
                autocomplete="new-password"
              />
            </el-form-item>
            <el-form-item label="部门" prop="department">
              <el-select v-model="form.department" placeholder="选择部门">
                <el-option
                  v-for="department in departmentOptions"
                  :key="department"
                  :label="department"
                  :value="department"
                />
              </el-select>
            </el-form-item>
            <el-form-item label="职级" prop="rank">
              <el-select v-model="form.rank" placeholder="选择职级">
                <el-option
                  v-for="rank in rankOptions"
                  :key="rank"
                  :label="rank"
                  :value="rank"
                />
              </el-select>
            </el-form-item>
          </div>
          <el-button
            type="primary"
            class="submit-button"
            :loading="loading"
            :icon="ArrowRight"
            native-type="submit"
          >
            注册
          </el-button>
        </el-form>

        <footer class="auth-footer">
          <span>已有账号？</span>
          <router-link to="/login">返回登录</router-link>
        </footer>
      </div>
    </section>
  </main>
</template>
