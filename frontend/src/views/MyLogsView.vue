<script setup>
import {
  Download,
  Document,
  Refresh,
  Search,
  UploadFilled,
} from '@element-plus/icons-vue'
import { computed, onMounted, ref, watch } from 'vue'

import AuditLogTable from '@/components/AuditLogTable.vue'
import PageHeader from '@/components/PageHeader.vue'
import { listMyLogs } from '@/api/logs'
import { OPERATION_OPTIONS } from '@/constants/attributes'

const logs = ref([])
const loading = ref(false)
const keyword = ref('')
const operationType = ref('')
const logTab = ref('all')
const currentPage = ref(1)
const pageSize = 10

const tabs = [
  { value: 'all', label: '全部' },
  { value: 'upload', label: '上传' },
  { value: 'download', label: '下载' },
  { value: 'attribute', label: '属性变更' },
]
const uploadCount = computed(
  () => logs.value.filter((log) => log.operation_type === 'UPLOAD').length,
)
const downloadCount = computed(
  () => logs.value.filter((log) => log.operation_type === 'DOWNLOAD').length,
)
const attributeChangeCount = computed(
  () => logs.value.filter((log) => log.operation_type?.includes('ATTR')).length,
)
const filteredLogs = computed(() => {
  const query = keyword.value.trim().toLowerCase()
  return logs.value.filter((log) => {
    const matchesTab =
      logTab.value === 'all'
      || (logTab.value === 'upload' && log.operation_type === 'UPLOAD')
      || (logTab.value === 'download' && log.operation_type === 'DOWNLOAD')
      || (logTab.value === 'attribute' && log.operation_type?.includes('ATTR'))
    const matchesOperation =
      !operationType.value || log.operation_type === operationType.value
    const matchesKeyword =
      !query
      || [log.target_id, log.client_ip, log.remark]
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
    logs.value = await listMyLogs()
  } finally {
    loading.value = false
  }
}

onMounted(loadLogs)
</script>

<template>
  <div class="n-page-stack">
    <PageHeader
      eyebrow="Personal audit"
      title="我的日志"
      caption="查看当前账号的上传、下载、属性变更和访问记录。"
    >
      <el-button :icon="Refresh" :loading="loading" @click="loadLogs">刷新</el-button>
    </PageHeader>

    <section class="n-stats-grid">
      <article class="n-stat-card">
        <span class="n-stat-icon"><el-icon><Document /></el-icon></span>
        <div class="n-stat-main">
          <span>操作记录</span>
          <div class="n-stat-value">
            <strong>{{ logs.length }}</strong>
            <small>当前账号审计记录</small>
          </div>
        </div>
      </article>
      <article class="n-stat-card">
        <span class="n-stat-icon is-green"><el-icon><UploadFilled /></el-icon></span>
        <div class="n-stat-main">
          <span>上传</span>
          <div class="n-stat-value">
            <strong>{{ uploadCount }}</strong>
            <small>文件上传操作</small>
          </div>
        </div>
      </article>
      <article class="n-stat-card">
        <span class="n-stat-icon is-violet"><el-icon><Download /></el-icon></span>
        <div class="n-stat-main">
          <span>下载</span>
          <div class="n-stat-value">
            <strong>{{ downloadCount }}</strong>
            <small>{{ attributeChangeCount }} 次属性变更</small>
          </div>
        </div>
      </article>
    </section>

    <section class="n-panel">
      <header class="n-panel-head">
        <div>
          <div class="n-panel-title">
            <h2>操作记录</h2>
            <span>{{ filteredLogs.length }} RECORDS</span>
          </div>
          <p>仅展示当前账号产生的操作</p>
        </div>
        <div class="n-toolbar">
          <el-input
            v-model="keyword"
            :prefix-icon="Search"
            placeholder="搜索对象、IP 或说明"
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

      <AuditLogTable :rows="pageLogs" :loading="loading" :show-user="false" />

      <footer class="n-table-footer">
        <span>
          显示 {{ pageLogs.length }} / {{ filteredLogs.length }} 条记录
        </span>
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
