<script setup>
import { Refresh } from '@element-plus/icons-vue'
import { onMounted, ref } from 'vue'

import AuditLogTable from '@/components/AuditLogTable.vue'
import PageHeader from '@/components/PageHeader.vue'
import { listMyLogs } from '@/api/logs'

const logs = ref([])
const loading = ref(false)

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
  <div class="page-stack">
    <PageHeader title="我的日志" caption="查看当前账号的文件访问与管理员操作记录">
      <el-button :icon="Refresh" :loading="loading" @click="loadLogs">刷新</el-button>
    </PageHeader>
    <section class="surface-panel table-panel">
      <AuditLogTable :rows="logs" :loading="loading" :show-user="false" />
    </section>
  </div>
</template>
