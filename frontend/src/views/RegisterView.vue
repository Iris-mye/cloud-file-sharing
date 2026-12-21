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
  <main class="n-auth-screen">
    <section class="n-auth-art">
      <BrandMark />
      <div class="n-auth-art-content">
        <span class="n-auth-kicker">Create identity</span>
        <h1>创建可验证的<br /><span>属性身份</span>。</h1>
        <p class="n-auth-description">
          注册后由管理员维护附加属性。部门、职级与角色共同决定你在文件空间中的访问边界。
        </p>
        <div class="n-auth-points">
          <div class="n-auth-point">
            <b>01</b>
            <div>
              <strong>基础属性</strong>
              <span>用户名、部门与职级构成账号初始身份</span>
            </div>
          </div>
          <div class="n-auth-point">
            <b>02</b>
            <div>
              <strong>附加属性</strong>
              <span>项目标签与保密标签由管理员按需分配</span>
            </div>
          </div>
          <div class="n-auth-point">
            <b>03</b>
            <div>
              <strong>动态权限</strong>
              <span>属性变更后，文件访问结果立即重新计算</span>
            </div>
          </div>
        </div>
        <div class="n-auth-tags">
          <span>CP-ABE</span>
          <span>AES-256-GCM</span>
          <span>AUDIT LOG</span>
        </div>
      </div>
      <footer class="n-auth-art-footer">
        <router-link to="/login" class="n-auth-back">
          <el-icon><ArrowLeft /></el-icon>
          返回登录
        </router-link>
        <span>CP-ABE KEY ISSUANCE</span>
      </footer>
    </section>

    <section class="n-auth-panel">
      <div class="n-auth-card is-register">
        <div class="n-auth-mobile-brand">
          <BrandMark />
        </div>
        <span class="n-auth-eyebrow">Create account</span>
        <h2>创建访问身份</h2>
        <p class="n-auth-card-subtitle">填写基础信息，完成组织账号注册。</p>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-position="top"
          @submit.prevent="submitRegistration"
        >
          <div class="n-auth-form-grid">
            <el-form-item label="用户名" prop="username">
              <el-input
                v-model="form.username"
                autocomplete="username"
                placeholder="请输入用户名"
              />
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
            <el-form-item label="密码" prop="password">
              <el-input
                v-model="form.password"
                type="password"
                show-password
                autocomplete="new-password"
                placeholder="设置登录密码"
              />
            </el-form-item>
            <el-form-item label="确认密码" prop="confirmPassword">
              <el-input
                v-model="form.confirmPassword"
                type="password"
                show-password
                autocomplete="new-password"
                placeholder="再次输入密码"
              />
            </el-form-item>
          </div>
          <el-button
            type="primary"
            class="n-auth-submit"
            :loading="loading"
            :icon="ArrowRight"
            native-type="submit"
          >
            注册
          </el-button>
        </el-form>

        <footer class="n-auth-footer">
          <span>已有账号？</span>
          <router-link to="/login">返回登录</router-link>
        </footer>
      </div>
      <p class="n-auth-help">注册后由管理员分配附加属性与文件访问边界</p>
    </section>
  </main>
</template>
