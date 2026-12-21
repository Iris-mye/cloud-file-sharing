<script setup>
import { computed } from 'vue'

import { OPERATION_META } from '@/constants/attributes'
import { formatDateTime } from '@/utils/format'

const props = defineProps({
  rows: {
    type: Array,
    default: () => [],
  },
  loading: Boolean,
  showUser: {
    type: Boolean,
    default: true,
  },
})

const normalizedRows = computed(() => props.rows || [])

function operationMeta(type) {
  return OPERATION_META[type] || { label: type, tagType: 'info' }
}

const statusClass = {
  success: 'is-success',
  primary: 'is-primary',
  warning: 'is-warning',
  danger: 'is-danger',
  info: 'is-info',
}
</script>

<template>
  <div class="n-audit-table">
    <div class="n-table-desktop">
      <div class="table-shell">
    <el-table
      v-loading="loading"
      :data="normalizedRows"
      row-key="log_id"
          class="data-table n-audit-el-table"
      empty-text="暂无操作日志"
    >
      <el-table-column
        v-if="showUser"
        prop="username"
        label="操作者"
        min-width="130"
      />
      <el-table-column label="操作" min-width="150">
        <template #default="{ row }">
              <span
                class="n-status"
                :class="statusClass[operationMeta(row.operation_type).tagType] || 'is-info'"
              >
            {{ operationMeta(row.operation_type).label }}
              </span>
        </template>
      </el-table-column>
      <el-table-column prop="target_id" label="目标 ID" width="100">
        <template #default="{ row }">{{ row.target_id ?? '—' }}</template>
      </el-table-column>
      <el-table-column prop="client_ip" label="客户端 IP" min-width="130">
        <template #default="{ row }">{{ row.client_ip || '—' }}</template>
      </el-table-column>
      <el-table-column prop="remark" label="说明" min-width="220" show-overflow-tooltip>
        <template #default="{ row }">{{ row.remark || '—' }}</template>
      </el-table-column>
      <el-table-column label="操作时间" min-width="170">
        <template #default="{ row }">{{ formatDateTime(row.operation_time) }}</template>
      </el-table-column>
    </el-table>
      </div>
    </div>

    <div v-if="normalizedRows.length" class="n-log-mobile-list">
      <article
        v-for="row in normalizedRows"
        :key="row.log_id"
        class="n-log-mobile-card"
      >
        <div class="n-log-mobile-head">
          <strong>{{ operationMeta(row.operation_type).label }}</strong>
          <time>{{ formatDateTime(row.operation_time) }}</time>
        </div>
        <div class="n-log-mobile-meta">
          <span v-if="showUser">操作者：{{ row.username || '—' }}</span>
          <span>目标 ID：{{ row.target_id ?? '—' }}</span>
          <span>IP：{{ row.client_ip || '—' }}</span>
        </div>
        <p class="n-log-mobile-remark">{{ row.remark || '—' }}</p>
      </article>
    </div>

    <div v-if="!loading && !normalizedRows.length" class="n-empty">
      <div>
        <strong>暂无操作日志</strong>
        <span>当前筛选范围内没有记录</span>
      </div>
    </div>
  </div>
</template>
