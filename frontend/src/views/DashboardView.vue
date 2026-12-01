<script setup>
import {
  Download,
  Files,
  List,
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

onMounted(loadDashboard)
</script>

<template>
  <div class="page-stack">
    <PageHeader
      :title="`你好，${auth.user.value?.username || '用户'}`"
      caption="查看文件空间和近期操作"
    >
      <el-button :icon="Refresh" :loading="loading" @click="loadDashboard">刷新</el-button>
    </PageHeader>

    <section class="metric-grid">
      <article class="metric-card metric-green">
        <div class="metric-icon"><el-icon><Files /></el-icon></div>
        <div>
          <span>系统文件</span>
          <strong>{{ files.length }}</strong>
        </div>
      </article>
      <article class="metric-card metric-blue">
        <div class="metric-icon"><el-icon><List /></el-icon></div>
        <div>
          <span>操作记录</span>
          <strong>{{ logs.length }}</strong>
        </div>
      </article>
      <article class="metric-card metric-amber">
        <div class="metric-icon"><el-icon><Download /></el-icon></div>
        <div>
          <span>下载次数</span>
          <strong>{{ downloadCount }}</strong>
        </div>
      </article>
    </section>

    <section class="dashboard-grid" v-loading="loading">
      <article class="surface-panel identity-panel">
        <header class="panel-heading">
          <div>
            <span class="panel-kicker">ACCESS IDENTITY</span>
            <h2>我的属性</h2>
          </div>
          <el-icon><User /></el-icon>
        </header>
        <section class="identity-group">
          <header class="identity-group-heading">
            <strong>基础属性</strong>
            <span>只读</span>
          </header>
          <div class="attribute-list">
            <div
              v-for="item in attributeProfile.base_attributes"
              :key="item.attr_key"
              class="attribute-row"
            >
              <span>{{ item.attr_label }}</span>
              <strong>{{ item.attr_value || '未设置' }}</strong>
            </div>
          </div>
        </section>
        <section class="identity-group">
          <header class="identity-group-heading">
            <strong>附加属性</strong>
            <span>只读</span>
          </header>
          <div v-if="visibleExtraAttributes.length" class="extra-attribute-list">
            <div
              v-for="item in visibleExtraAttributes"
              :key="`${item.attr_key}:${item.attr_value}`"
              class="extra-attribute-item"
            >
              <span class="extra-attribute-label">{{ item.attr_label }}</span>
              <strong>{{ item.attr_value }}</strong>
            </div>
          </div>
          <p v-else class="empty-inline">暂未分配附加属性</p>
        </section>
        <div class="identity-actions">
          <el-button type="primary" :icon="UploadFilled" @click="router.push('/files')">
            上传文件
          </el-button>
          <el-button @click="router.push('/logs')">查看日志</el-button>
        </div>
      </article>

      <article class="surface-panel recent-activity">
        <header class="panel-heading">
          <div>
            <span class="panel-kicker">RECENT ACTIVITY</span>
            <h2>最近操作</h2>
          </div>
          <el-button text type="primary" @click="router.push('/logs')">全部日志</el-button>
        </header>
        <div v-if="recentLogs.length" class="activity-list">
          <div v-for="log in recentLogs" :key="log.log_id" class="activity-item">
            <span class="activity-dot" />
            <div>
              <strong>{{ operationLabel(log.operation_type) }}</strong>
              <span>{{ log.remark || `目标 ID ${log.target_id ?? '—'}` }}</span>
            </div>
            <time>{{ formatDateTime(log.operation_time) }}</time>
          </div>
        </div>
        <el-empty v-else description="暂无操作记录" :image-size="70" />
      </article>
    </section>

    <section class="surface-panel recent-files-panel">
      <header class="panel-heading">
        <div>
          <span class="panel-kicker">LATEST FILES</span>
          <h2>最近文件</h2>
        </div>
        <el-button text type="primary" @click="router.push('/files')">文件空间</el-button>
      </header>
      <div v-if="recentFiles.length" class="recent-file-list">
        <button
          v-for="file in recentFiles"
          :key="file.id"
          type="button"
          class="recent-file-row"
          @click="router.push('/files')"
        >
          <span class="recent-file-icon"><el-icon><Files /></el-icon></span>
          <span class="recent-file-name">{{ file.file_name }}</span>
          <span class="recent-file-policy">{{ file.access_policy }}</span>
          <time>{{ formatDateTime(file.upload_time) }}</time>
        </button>
      </div>
      <el-empty v-else description="暂无文件" :image-size="70" />
    </section>
  </div>
</template>
