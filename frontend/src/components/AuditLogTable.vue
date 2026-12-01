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
</script>

<template>
  <div class="table-shell">
    <el-table
      v-loading="loading"
      :data="normalizedRows"
      row-key="log_id"
      class="data-table"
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
          <el-tag :type="operationMeta(row.operation_type).tagType" effect="light">
            {{ operationMeta(row.operation_type).label }}
          </el-tag>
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
</template>
