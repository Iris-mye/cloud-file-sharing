<script setup>
import {
  CircleCheck,
  Refresh,
  Search,
  UserFilled,
  Warning,
} from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, onMounted, ref, watch } from 'vue'

import PageHeader from '@/components/PageHeader.vue'
import {
  listAttributeRevocations,
  restoreUserAttribute,
} from '@/api/revoke'
import { formatDateTime } from '@/utils/format'

const revocations = ref([])
const loading = ref(false)
const restoringId = ref(null)
const keyword = ref('')
const attributeFilter = ref('all')
const currentPage = ref(1)
const pageSize = 10

const assignedAttributes = computed(() =>
  revocations.value.map((record) => ({
    key: `revoke-${record.id}`,
    revoke_id: record.id,
    user_id: record.user_id,
    username: record.username,
    attr_key: record.attr_key,
    attr_value: record.attr_value,
    revoke_time: record.revoke_time,
    revoke_admin_username: record.revoke_admin_username,
    revoked: Boolean(record.is_revoked),
  })),
)
const affectedUserCount = computed(
  () => new Set(assignedAttributes.value.map((attribute) => attribute.user_id)).size,
)
const adminCount = computed(
  () => new Set(
    assignedAttributes.value
      .map((attribute) => attribute.revoke_admin_username)
      .filter(Boolean),
  ).size,
)
const filteredAttributes = computed(() => {
  const query = keyword.value.trim().toLowerCase()
  return assignedAttributes.value.filter((attribute) => {
    const matchesType =
      attributeFilter.value === 'all' || attribute.attr_key === attributeFilter.value
    const matchesKeyword =
      !query ||
      [
        attribute.username,
        String(attribute.user_id),
        attribute.attr_key,
        attribute.attr_value,
        attribute.revoke_admin_username,
      ]
        .some((value) => String(value || '').toLowerCase().includes(query))
    return matchesType && matchesKeyword
  })
})
const pageAttributes = computed(() => {
  const start = (currentPage.value - 1) * pageSize
  return filteredAttributes.value.slice(start, start + pageSize)
})

watch([keyword, attributeFilter], () => {
  currentPage.value = 1
})

async function loadData() {
  loading.value = true
  try {
    revocations.value = await listAttributeRevocations()
  } finally {
    loading.value = false
  }
}

async function restoreAttribute(attribute) {
  try {
    await ElMessageBox.confirm(
      `确定恢复“${attribute.username}”的附加属性“${attributeLabel(attribute.attr_key)}：${attribute.attr_value}”？恢复后该属性将重新参与文件访问策略校验。`,
      '恢复附加属性',
      {
        confirmButtonText: '确认恢复',
        cancelButtonText: '取消',
        type: 'warning',
      },
    )
  } catch {
    return
  }

  restoringId.value = attribute.revoke_id
  try {
    await restoreUserAttribute(attribute.revoke_id)
    ElMessage.success('附加属性已恢复')
    await loadData()
  } finally {
    restoringId.value = null
  }
}

function attributeLabel(key) {
  return { proj: '项目标签', secret: '保密标签' }[key] || key
}

onMounted(loadData)
</script>

<template>
  <div class="n-page-stack">
    <PageHeader
      eyebrow="Administration"
      title="属性撤销与恢复"
      caption="查看真实撤销记录，并在确认后恢复用户附加属性。"
    >
      <el-button :icon="Refresh" :loading="loading" @click="loadData">刷新</el-button>
    </PageHeader>

    <section class="n-callout is-warning n-revoke-note">
      <span class="n-callout-icon">
        <el-icon><Warning /></el-icon>
      </span>
      <div>
        <strong>属性状态直接影响文件解密结果</strong>
        <p>撤销后属性立即失效；恢复成功后属性重新进入有效集合，并参与后续策略校验。</p>
      </div>
    </section>

    <section class="n-stats-grid">
      <article class="n-stat-card">
        <span class="n-stat-icon"><el-icon><Warning /></el-icon></span>
        <div class="n-stat-main">
          <span>撤销记录</span>
          <div class="n-stat-value">
            <strong>{{ assignedAttributes.length }}</strong>
            <small>当前有效撤销记录</small>
          </div>
        </div>
      </article>
      <article class="n-stat-card">
        <span class="n-stat-icon is-green"><el-icon><UserFilled /></el-icon></span>
        <div class="n-stat-main">
          <span>涉及用户</span>
          <div class="n-stat-value">
            <strong>{{ affectedUserCount }}</strong>
            <small>被撤销属性的用户</small>
          </div>
        </div>
      </article>
      <article class="n-stat-card">
        <span class="n-stat-icon is-red"><el-icon><CircleCheck /></el-icon></span>
        <div class="n-stat-main">
          <span>操作管理员</span>
          <div class="n-stat-value">
            <strong>{{ adminCount }}</strong>
            <small>执行撤销的管理员</small>
          </div>
        </div>
      </article>
    </section>

    <section class="n-panel">
      <header class="n-panel-head">
        <div>
          <div class="n-panel-title">
            <h2>撤销记录</h2>
            <span>{{ filteredAttributes.length }} REVOCATIONS</span>
          </div>
          <p>每条记录携带真实 revoke_id，可直接执行恢复</p>
        </div>
        <div class="n-toolbar">
          <el-input
            v-model="keyword"
            :prefix-icon="Search"
            placeholder="搜索用户、ID 或附加属性"
            clearable
            class="n-search"
          />
          <span class="n-count">共 {{ filteredAttributes.length }} 项</span>
        </div>
      </header>

      <div class="n-tabs">
        <button
          type="button"
          class="n-tab"
          :class="{ 'is-active': attributeFilter === 'all' }"
          @click="attributeFilter = 'all'"
        >
          全部记录
        </button>
        <button
          type="button"
          class="n-tab"
          :class="{ 'is-active': attributeFilter === 'proj' }"
          @click="attributeFilter = 'proj'"
        >
          项目标签
        </button>
        <button
          type="button"
          class="n-tab"
          :class="{ 'is-active': attributeFilter === 'secret' }"
          @click="attributeFilter = 'secret'"
        >
          保密标签
        </button>
      </div>

      <div class="n-table-desktop">
        <el-table
          v-loading="loading"
          :data="pageAttributes"
          row-key="key"
          empty-text="暂无撤销记录"
          class="data-table n-admin-table n-revoke-table"
        >
          <el-table-column label="用户" min-width="150">
            <template #default="{ row }">
              <div class="n-identity-copy">
                <strong>{{ row.username }}</strong>
                <span>ID {{ row.user_id }}</span>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="属性类型" width="120">
            <template #default="{ row }">
              <span class="n-attribute-type-tag">{{ attributeLabel(row.attr_key) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="属性值" min-width="160">
            <template #default="{ row }">
              <code class="attribute-value-code">{{ row.attr_value }}</code>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="104">
            <template #default>
              <span class="n-status is-danger">已撤销</span>
            </template>
          </el-table-column>
          <el-table-column label="撤销时间" min-width="160">
            <template #default="{ row }">{{ formatDateTime(row.revoke_time) }}</template>
          </el-table-column>
          <el-table-column label="撤销人" min-width="120">
            <template #default="{ row }">{{ row.revoke_admin_username || '—' }}</template>
          </el-table-column>
          <el-table-column label="操作" width="110" align="right">
            <template #default="{ row }">
              <el-button
                type="success"
                text
                :icon="CircleCheck"
                :loading="restoringId === row.revoke_id"
                @click="restoreAttribute(row)"
              >
                恢复
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="n-admin-mobile-list">
        <article
          v-for="attribute in pageAttributes"
          :key="attribute.key"
          class="n-admin-mobile-card"
          :class="{ 'is-revoked': attribute.revoked }"
        >
          <div class="n-admin-mobile-head">
            <div>
              <strong>{{ attribute.username }}</strong>
              <span>用户 ID {{ attribute.user_id }} · {{ formatDateTime(attribute.revoke_time) }}</span>
            </div>
            <span class="n-status is-danger">已撤销</span>
          </div>
          <div class="n-revoke-mobile-value">
            {{ attributeLabel(attribute.attr_key) }} = {{ attribute.attr_value }}
          </div>
          <div class="n-admin-mobile-actions">
            <el-button
              type="success"
              plain
              :loading="restoringId === attribute.revoke_id"
              @click="restoreAttribute(attribute)"
            >
              恢复附加属性
            </el-button>
            <span class="n-muted-cell">
              撤销人：{{ attribute.revoke_admin_username || '—' }}
            </span>
          </div>
        </article>
      </div>

      <footer class="n-table-footer">
        <span>显示 {{ pageAttributes.length }} / {{ filteredAttributes.length }} 条撤销记录</span>
        <el-pagination
          v-model:current-page="currentPage"
          background
          layout="prev, pager, next"
          :page-size="pageSize"
          :total="filteredAttributes.length"
          hide-on-single-page
        />
      </footer>
    </section>
  </div>
</template>
