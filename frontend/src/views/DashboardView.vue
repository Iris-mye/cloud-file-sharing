<script setup>
import {
  Download,
  Files,
  List,
  Lock,
  Refresh,
  UploadFilled,
  User,
} from '@element-plus/icons-vue'
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import PageHeader from '@/components/PageHeader.vue'
import { listFiles } from '@/api/files'
import { listMyLogs } from '@/api/logs'
import { getMyAttributes } from '@/api/profile'
import { OPERATION_META } from '@/constants/attributes'
import { useAuth } from '@/stores/auth'
import { formatDateTime } from '@/utils/format'

const auth = useAuth()
const router = useRouter()
const files = ref([])
const logs = ref([])
const loading = ref(false)
const attributeProfile = ref({
  base_attributes: [],
  extra_attributes: [],
})

const downloadCount = computed(
  () => logs.value.filter((log) => log.operation_type === 'DOWNLOAD').length,
)
const recentFiles = computed(() => files.value.slice(0, 4))
const recentLogs = computed(() => logs.value.slice(0, 6))
const visibleExtraAttributes = computed(() =>
  attributeProfile.value.extra_attributes.filter(
    (item) => !item.is_revoked,
  ),
)

async function loadDashboard() {
  loading.value = true
  try {
    const [fileRows, logRows, attributeRows] = await Promise.all([
      listFiles(),
      listMyLogs(),
      getMyAttributes(),
    ])
    files.value = fileRows
    logs.value = logRows
    attributeProfile.value = attributeRows
  } finally {
    loading.value = false
  }
}

function operationLabel(type) {
  return OPERATION_META[type]?.label || type
}

function activityTone(type) {
  if (type === 'UPLOAD' || type === 'ADMIN_RESTORE_ATTR') return 'is-success'
  if (type === 'ADMIN_REVOKE_ATTR' || type === 'ADMIN_DISABLE_USER') return 'is-warning'
  if (type === 'ADMIN_DELETE_FILE') return 'is-danger'
  return 'is-primary'
}

onMounted(loadDashboard)
</script>

<template>
  <div class="n-page-stack">
    <PageHeader
      title="仪表盘"
      caption="查看文件空间、访问身份和近期操作。"
    >
      <el-button :icon="Refresh" :loading="loading" @click="loadDashboard">刷新</el-button>
      <el-button type="primary" :icon="UploadFilled" @click="router.push('/files')">
        上传文件
      </el-button>
    </PageHeader>

    <section v-if="auth.isAdmin.value" class="n-callout is-success">
      <span class="n-callout-icon">
        <el-icon><User /></el-icon>
      </span>
      <div class="n-callout-copy">
        <strong>管理员访问范围已启用</strong>
        <p>当前身份可查看全局文件与管理视图，普通文件访问仍按绑定策略实时校验。</p>
        <div class="n-info-pills">
          <span v-if="auth.user.value?.department" class="n-info-pill">
            {{ auth.user.value.department }}
          </span>
          <span v-if="auth.user.value?.rank" class="n-info-pill">
            {{ auth.user.value.rank }}
          </span>
          <span v-if="auth.user.value?.role" class="n-info-pill">
            {{ auth.user.value.role }}
          </span>
          <span
            v-for="item in visibleExtraAttributes"
            :key="`${item.attr_key}:${item.attr_value}`"
            class="n-info-pill"
          >
            {{ item.attr_key }}={{ item.attr_value }}
          </span>
        </div>
      </div>
    </section>

    <section class="n-stats-grid">
      <article class="n-stat-card">
        <span class="n-stat-icon"><el-icon><Files /></el-icon></span>
        <div class="n-stat-main">
          <span>可访问文件</span>
          <div class="n-stat-value">
            <strong>{{ files.length }}</strong>
            <small>按属性实时计算</small>
          </div>
        </div>
      </article>
      <article class="n-stat-card">
        <span class="n-stat-icon is-green"><el-icon><List /></el-icon></span>
        <div class="n-stat-main">
          <span>操作记录</span>
          <div class="n-stat-value">
            <strong>{{ logs.length }}</strong>
            <small>已写入审计日志</small>
          </div>
        </div>
      </article>
      <article class="n-stat-card">
        <span class="n-stat-icon is-amber"><el-icon><Download /></el-icon></span>
        <div class="n-stat-main">
          <span>下载次数</span>
          <div class="n-stat-value">
            <strong>{{ downloadCount }}</strong>
            <small>来自当前审计记录</small>
          </div>
        </div>
      </article>
    </section>

    <section class="n-dashboard-grid" v-loading="loading">
      <article class="n-panel">
        <header class="n-panel-head">
          <div>
            <div class="n-panel-title">
              <h2>我的属性</h2>
              <span>READ ONLY</span>
            </div>
            <p>访问身份由管理员维护，变更后实时生效</p>
          </div>
          <el-icon class="n-panel-mark"><User /></el-icon>
        </header>
        <div class="n-attr-list">
          <div
            v-for="item in attributeProfile.base_attributes"
            :key="item.attr_key"
            class="n-attr-row"
          >
            <span>{{ item.attr_label }}</span>
            <strong>{{ item.attr_value || '未设置' }}</strong>
          </div>
        </div>
        <div class="n-attr-extra">
          <div class="n-attr-extra-head">
            <strong>附加属性</strong>
            <span>{{ visibleExtraAttributes.length }} 项生效</span>
          </div>
          <div v-if="visibleExtraAttributes.length" class="n-attr-chips">
            <div
              v-for="item in visibleExtraAttributes"
              :key="`${item.attr_key}:${item.attr_value}`"
              class="n-attr-chip"
            >
              <span>{{ item.attr_label }}</span>
              <strong>{{ item.attr_value }}</strong>
            </div>
          </div>
          <div v-else class="n-empty-inline">暂未分配附加属性</div>
        </div>
      </article>

      <article class="n-panel">
        <header class="n-panel-head">
          <div>
            <div class="n-panel-title">
              <h2>最近操作</h2>
              <span>ACTIVITY</span>
            </div>
            <p>最近的登录、上传、下载与属性变更</p>
          </div>
          <el-button text @click="router.push('/logs')">全部日志</el-button>
        </header>
        <div v-if="recentLogs.length" class="n-activity-list">
          <div v-for="log in recentLogs" :key="log.log_id" class="n-activity-item">
            <span class="n-activity-dot" :class="activityTone(log.operation_type)" />
            <div class="n-activity-copy">
              <strong>{{ operationLabel(log.operation_type) }}</strong>
              <p>{{ log.remark || `目标 ID ${log.target_id ?? '—'}` }}</p>
            </div>
            <time>{{ formatDateTime(log.operation_time) }}</time>
          </div>
        </div>
        <div v-else class="n-empty">
          <div>
            <strong>暂无操作记录</strong>
            <span>完成上传或访问操作后会显示在这里</span>
          </div>
        </div>
      </article>
    </section>
  </div>
</template>
