<script setup>
import {
  DataAnalysis,
  Refresh,
  Search,
  UserFilled,
} from '@element-plus/icons-vue'
import { computed, onMounted, ref, watch } from 'vue'

import AuditLogTable from '@/components/AuditLogTable.vue'
import PageHeader from '@/components/PageHeader.vue'
import { listAllLogs } from '@/api/logs'
import { OPERATION_OPTIONS } from '@/constants/attributes'

const logs = ref([])
const loading = ref(false)
const operationType = ref('')
const keyword = ref('')
const logTab = ref('all')
const currentPage = ref(1)
const pageSize = 10

const tabs = [
  { value: 'all', label: '全部' },
  { value: 'file', label: '文件操作' },
  { value: 'attribute', label: '属性变更' },
  { value: 'user', label: '用户管理' },
]
const uniqueUserCount = computed(
  () => new Set(logs.value.map((log) => log.username).filter(Boolean)).size,
)
const sensitiveCount = computed(
  () => logs.value.filter(
    (log) =>
      log.operation_type?.startsWith('ADMIN')
      || log.operation_type === 'KEY_GENERATE',
  ).length,
)

const filteredLogs = computed(() => {
  const query = keyword.value.trim().toLowerCase()
  return logs.value.filter((log) => {
    const matchesTab =
      logTab.value === 'all'
      || (logTab.value === 'file' && ['UPLOAD', 'DOWNLOAD'].includes(log.operation_type))
      || (logTab.value === 'attribute' && log.operation_type?.includes('ATTR'))
      || (logTab.value === 'user' && log.operation_type?.includes('USER'))
    const matchesOperation =
      !operationType.value || log.operation_type === operationType.value
    const matchesKeyword =
      !query ||
      [log.username, log.client_ip, log.remark]
        .some((value) => String(value || '').toLowerCase().includes(query))
    return matchesTab && matchesOperation && matchesKeyword
  })
})
const pageLogs = computed(() => {
  const start = (currentPage.value - 1) * pageSize
  return filteredLogs.value.slice(start, start + pageSize)
})

watch([keyword, operationType, logTab], () => {
  currentPage.value = 1
})

async function loadLogs() {
  loading.value = true
  try {
    logs.value = await listAllLogs()
  } finally {
    loading.value = false
  }
}

onMounted(loadLogs)
</script>

<template>
  <div class="n-page-stack">
    <PageHeader
      eyebrow="Administration"
      title="全局审计"
      caption="追踪全系统的关键操作、权限记录与风险事件。"
    >
      <el-button :icon="Refresh" :loading="loading" @click="loadLogs">刷新</el-button>
    </PageHeader>

    <section class="n-stats-grid">
      <article class="n-stat-card">
        <span class="n-stat-icon"><el-icon><DataAnalysis /></el-icon></span>
        <div class="n-stat-main">
          <span>审计记录</span>
          <div class="n-stat-value">
            <strong>{{ logs.length }}</strong>
            <small>全局操作记录</small>
          </div>
        </div>
      </article>
      <article class="n-stat-card">
        <span class="n-stat-icon is-green"><el-icon><UserFilled /></el-icon></span>
        <div class="n-stat-main">
          <span>活跃用户</span>
          <div class="n-stat-value">
            <strong>{{ uniqueUserCount }}</strong>
            <small>产生审计记录</small>
          </div>
        </div>
      </article>
      <article class="n-stat-card">
        <span class="n-stat-icon is-red"><el-icon><DataAnalysis /></el-icon></span>
        <div class="n-stat-main">
          <span>敏感操作</span>
          <div class="n-stat-value">
            <strong>{{ sensitiveCount }}</strong>
            <small>管理员与密钥操作</small>
          </div>
        </div>
      </article>
    </section>

    <section class="n-panel">
      <header class="n-panel-head">
        <div>
          <div class="n-panel-title">
            <h2>审计日志</h2>
            <span>{{ filteredLogs.length }} RECORDS</span>
          </div>
          <p>关键操作与访问结果全程留痕</p>
        </div>
        <div class="n-toolbar">
          <el-input
            v-model="keyword"
            :prefix-icon="Search"
            placeholder="搜索用户、IP 或说明"
            clearable
            class="n-search"
          />
          <el-select v-model="operationType" class="n-filter">
            <el-option
              v-for="option in OPERATION_OPTIONS"
              :key="option.value"
              :label="option.label"
              :value="option.value"
            />
          </el-select>
        </div>
      </header>

      <div class="n-tabs">
        <button
          v-for="tab in tabs"
          :key="tab.value"
          type="button"
          class="n-tab"
          :class="{ 'is-active': logTab === tab.value }"
          @click="logTab = tab.value"
        >
          {{ tab.label }}
        </button>
      </div>

      <AuditLogTable :rows="pageLogs" :loading="loading" />

      <footer class="n-table-footer">
        <span>显示 {{ pageLogs.length }} / {{ filteredLogs.length }} 条记录</span>
        <el-pagination
          v-model:current-page="currentPage"
          background
          layout="prev, pager, next"
          :page-size="pageSize"
          :total="filteredLogs.length"
          hide-on-single-page
        />
      </footer>
    </section>
  </div>
</template>
