<script setup>
import { Refresh, Search } from '@element-plus/icons-vue'
import { computed, onMounted, ref } from 'vue'

import AuditLogTable from '@/components/AuditLogTable.vue'
import PageHeader from '@/components/PageHeader.vue'
import { listAllLogs } from '@/api/logs'
import { OPERATION_OPTIONS } from '@/constants/attributes'

const logs = ref([])
const loading = ref(false)
const operationType = ref('')
const keyword = ref('')

const filteredLogs = computed(() => {
  const query = keyword.value.trim().toLowerCase()
  return logs.value.filter((log) => {
    const matchesOperation =
      !operationType.value || log.operation_type === operationType.value
    const matchesKeyword =
      !query ||
      [log.username, log.client_ip, log.remark]
        .some((value) => String(value || '').toLowerCase().includes(query))
    return matchesOperation && matchesKeyword
  })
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
  <div class="page-stack">
    <PageHeader title="全局审计" caption="追踪所有账号的安全敏感操作">
      <el-button :icon="Refresh" :loading="loading" @click="loadLogs">刷新</el-button>
    </PageHeader>

    <section class="surface-panel table-panel">
      <div class="table-toolbar">
        <div class="toolbar-filters">
          <el-input
            v-model="keyword"
            :prefix-icon="Search"
            placeholder="搜索用户、IP 或说明"
            clearable
            class="table-search"
          />
          <el-select v-model="operationType" class="operation-filter">
            <el-option
              v-for="option in OPERATION_OPTIONS"
              :key="option.value"
              :label="option.label"
              :value="option.value"
            />
          </el-select>
        </div>
        <span class="record-count">共 {{ filteredLogs.length }} 条记录</span>
      </div>
      <AuditLogTable :rows="filteredLogs" :loading="loading" />
    </section>
  </div>
</template>
