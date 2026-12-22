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
          <el-table-column label="时间" width="132">
            <template #default="{ row }">
              <time class="n-time-cell">
                <span>{{ formatDateTime(row.operation_time).split(' ')[0] }}</span>
                <span>{{ formatDateTime(row.operation_time).split(' ')[1] || '—' }}</span>
              </time>
            </template>
          </el-table-column>
          <el-table-column
            v-if="showUser"
            prop="username"
            label="操作人"
            width="112"
          >
            <template #default="{ row }">
              <strong class="n-operator-cell">{{ row.username || '—' }}</strong>
            </template>
          </el-table-column>
          <el-table-column label="操作类型" min-width="150">
            <template #default="{ row }">
              <span
                class="n-type-tag"
                :class="`is-${operationMeta(row.operation_type).tagType}`"
              >
                {{ operationMeta(row.operation_type).label }}
              </span>
            </template>
          </el-table-column>
          <el-table-column label="对象" min-width="230">
            <template #default="{ row }">
              <div class="n-object-cell">
                <strong :title="row.remark">{{ row.remark || '—' }}</strong>
                <span>目标 ID {{ row.target_id ?? '—' }}</span>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="IP" width="118">
            <template #default="{ row }">
              <span class="n-mono-cell">{{ row.client_ip || '—' }}</span>
            </template>
          </el-table-column>
          <el-table-column label="结果" width="96">
            <template #default="{ row }">
              <span
                class="n-result-tag"
                :class="
                  row.operation_type === 'ADMIN_REVOKE_ATTR'
                    ? 'is-warning'
                    : row.remark?.includes('拒绝')
                      ? 'is-danger'
                      : 'is-success'
                "
              >
                {{
                  row.operation_type === 'ADMIN_REVOKE_ATTR'
                    ? '已撤销'
                    : row.remark?.includes('拒绝')
                      ? '拒绝'
                      : '成功'
                }}
              </span>
            </template>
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
          <span
            class="n-type-tag"
            :class="`is-${operationMeta(row.operation_type).tagType}`"
          >
            {{ operationMeta(row.operation_type).label }}
          </span>
          <span
            class="n-result-tag"
            :class="
              row.operation_type === 'ADMIN_REVOKE_ATTR'
                ? 'is-warning'
                : row.remark?.includes('拒绝')
                  ? 'is-danger'
                  : 'is-success'
            "
          >
            {{
              row.operation_type === 'ADMIN_REVOKE_ATTR'
                ? '已撤销'
                : row.remark?.includes('拒绝')
                  ? '拒绝'
                  : '成功'
            }}
          </span>
        </div>
        <time class="n-log-mobile-time">
          {{ formatDateTime(row.operation_time) }}
        </time>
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
