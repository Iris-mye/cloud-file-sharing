<script setup>
import {
  CircleCheck,
  CircleClose,
  Refresh,
  Search,
  UserFilled,
  Warning,
} from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, onMounted, ref, watch } from 'vue'

import PageHeader from '@/components/PageHeader.vue'
import { listUsers } from '@/api/admin'
import {
  listAttributeRevocations,
  restoreUserAttribute,
  revokeUserAttribute,
} from '@/api/revoke'
import { formatDateTime } from '@/utils/format'

const users = ref([])
const revocations = ref([])
const loading = ref(false)
const restoringId = ref(null)
const revokingKey = ref('')
const keyword = ref('')
const filterUserId = ref(null)
const typeFilter = ref('all')
const statusFilter = ref('all')
const currentPage = ref(1)
const pageSize = 10

const revocationMap = computed(
  () =>
    new Map(
      revocations.value.map((record) => [
        `${record.user_id}:${record.attr_key}:${record.attr_value}`,
        record,
      ]),
    ),
)
const assignedAttributes = computed(() =>
  users.value.flatMap((user) =>
    (user.extra_attributes || []).map((attribute) => {
      const key = `${user.id}:${attribute.attr_key}:${attribute.attr_value}`
      const record = revocationMap.value.get(key)
      return {
        key,
        revoke_id: record?.id || null,
        user_id: user.id,
        username: user.username,
        attr_key: attribute.attr_key,
        attr_value: attribute.attr_value,
        create_time: attribute.create_time,
        revoke_time: record?.revoke_time || null,
        revoke_admin_username: record?.revoke_admin_username || '',
        revoked: Boolean(attribute.is_revoked || record?.is_revoked),
      }
    }),
  ),
)
const activeCount = computed(
  () => assignedAttributes.value.filter((attribute) => !attribute.revoked).length,
)
const revokedCount = computed(
  () => assignedAttributes.value.filter((attribute) => attribute.revoked).length,
)
const adminCount = computed(
  () => new Set(
    revocations.value
      .map((record) => record.revoke_admin_username)
      .filter(Boolean),
  ).size,
)
const todayChangeCount = computed(() => {
  const today = new Date().toDateString()
  return revocations.value.filter(
    (record) =>
      record.revoke_time
      && new Date(record.revoke_time).toDateString() === today,
  ).length
})
const filteredAttributes = computed(() => {
  const query = keyword.value.trim().toLowerCase()
  return assignedAttributes.value.filter((attribute) => {
    const matchesUser = !filterUserId.value || attribute.user_id === filterUserId.value
    const matchesType = typeFilter.value === 'all' || attribute.attr_key === typeFilter.value
    const matchesStatus =
      statusFilter.value === 'all'
      || (statusFilter.value === 'revoked' && attribute.revoked)
      || (statusFilter.value === 'active' && !attribute.revoked)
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
    return matchesUser && matchesType && matchesStatus && matchesKeyword
  })
})
const pageAttributes = computed(() => {
  const start = (currentPage.value - 1) * pageSize
  return filteredAttributes.value.slice(start, start + pageSize)
})

watch([keyword, filterUserId, typeFilter, statusFilter], () => {
  currentPage.value = 1
})

async function loadData() {
  loading.value = true
  try {
    const [userRows, revocationRows] = await Promise.all([
      listUsers(),
      listAttributeRevocations(),
    ])
    users.value = userRows
    revocations.value = revocationRows
  } finally {
    loading.value = false
  }
}

async function revokeAttribute(attribute) {
  try {
    await ElMessageBox.confirm(
      `确定撤销“${attribute.username}”的附加属性“${attributeLabel(attribute.attr_key)}：${attribute.attr_value}”？撤销后该属性将立即失效。`,
      '撤销附加属性',
      {
        confirmButtonText: '确认撤销',
        cancelButtonText: '取消',
        type: 'warning',
      },
    )
  } catch {
    return
  }

  revokingKey.value = attribute.key
  try {
    await revokeUserAttribute({
      user_id: attribute.user_id,
      attr_key: attribute.attr_key,
      attr_value: attribute.attr_value,
    })
    ElMessage.success('附加属性已撤销')
    await loadData()
  } catch {
    // Error feedback is handled by the shared HTTP interceptor.
  } finally {
    revokingKey.value = ''
  }
}

async function restoreAttribute(attribute) {
  if (!attribute.revoke_id) return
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
  } catch {
    // Error feedback is handled by the shared HTTP interceptor.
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
      title="属性撤销与恢复"
      caption="查看全部附加属性的生效状态，并在确认后执行撤销或恢复。"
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
      <div class="n-status-flow" aria-label="属性状态流转">
        <b>生效中</b>
        <span>→</span>
        <b>已撤销</b>
        <span>→</span>
        <b>已恢复</b>
      </div>
    </section>

    <section class="n-stats-grid">
      <article class="n-stat-card">
        <span class="n-stat-icon"><el-icon><Warning /></el-icon></span>
        <div class="n-stat-main">
          <span>生效中属性</span>
          <div class="n-stat-value">
            <strong>{{ activeCount }}</strong>
            <small>可正常参与策略校验</small>
          </div>
        </div>
      </article>
      <article class="n-stat-card">
        <span class="n-stat-icon is-red"><el-icon><UserFilled /></el-icon></span>
        <div class="n-stat-main">
          <span>已撤销</span>
          <div class="n-stat-value">
            <strong>{{ revokedCount }}</strong>
            <small>当前失效的附加属性</small>
          </div>
        </div>
      </article>
      <article class="n-stat-card">
        <span class="n-stat-icon is-amber"><el-icon><CircleCheck /></el-icon></span>
        <div class="n-stat-main">
          <span>今日变更</span>
          <div class="n-stat-value">
            <strong>{{ todayChangeCount }}</strong>
            <small>{{ adminCount }} 位管理员参与处理</small>
          </div>
        </div>
      </article>
    </section>

    <section class="n-panel">
      <header class="n-panel-head">
        <div>
          <div class="n-panel-title">
            <h2>附加属性状态</h2>
            <span>{{ filteredAttributes.length }} ATTRIBUTES</span>
          </div>
          <p>撤销与恢复均作用于真实属性记录，不修改用户原始属性</p>
        </div>
        <div class="n-toolbar">
          <el-input
            v-model="keyword"
            :prefix-icon="Search"
            placeholder="搜索用户、ID 或附加属性"
            clearable
            class="n-search"
          />
          <el-select
            v-model="filterUserId"
            clearable
            placeholder="按用户筛选"
            class="n-filter"
          >
            <el-option
              v-for="user in users"
              :key="user.id"
              :label="user.username"
              :value="user.id"
            />
          </el-select>
          <el-select v-model="typeFilter" class="n-filter" aria-label="按属性类型筛选">
            <el-option label="全部类型" value="all" />
            <el-option label="项目标签" value="proj" />
            <el-option label="保密标签" value="secret" />
          </el-select>
          <span class="n-count">共 {{ filteredAttributes.length }} 项</span>
        </div>
      </header>

      <div class="n-tabs">
        <button
          type="button"
          class="n-tab"
          :class="{ 'is-active': statusFilter === 'all' }"
          @click="statusFilter = 'all'"
        >
          全部属性
        </button>
        <button
          type="button"
          class="n-tab"
          :class="{ 'is-active': statusFilter === 'active' }"
          @click="statusFilter = 'active'"
        >
          生效中
        </button>
        <button
          type="button"
          class="n-tab"
          :class="{ 'is-active': statusFilter === 'revoked' }"
          @click="statusFilter = 'revoked'"
        >
          已撤销
        </button>
      </div>

      <div class="n-table-desktop">
        <el-table
          v-loading="loading"
          :data="pageAttributes"
          row-key="key"
          empty-text="暂无已分配附加属性"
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
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <span
                class="n-status"
                :class="row.revoked ? 'is-danger' : 'is-success'"
              >
                {{ row.revoked ? '已撤销' : '生效中' }}
              </span>
            </template>
          </el-table-column>
          <el-table-column label="时间" min-width="178">
            <template #default="{ row }">
              <div class="n-time-detail">
                <span>{{ formatDateTime(row.revoked ? row.revoke_time : row.create_time) }}</span>
                <small>
                  {{
                    row.revoked
                      ? `撤销人 ${row.revoke_admin_username || '—'}`
                      : '当前生效'
                  }}
                </small>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="112" align="right">
            <template #default="{ row }">
              <el-button
                v-if="row.revoked"
                type="success"
                text
                :icon="CircleCheck"
                :loading="restoringId === row.revoke_id"
                @click="restoreAttribute(row)"
              >
                恢复
              </el-button>
              <el-button
                v-else
                type="danger"
                text
                :icon="CircleClose"
                :loading="revokingKey === row.key"
                @click="revokeAttribute(row)"
              >
                撤销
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
              <span>
                用户 ID {{ attribute.user_id }} ·
                {{ formatDateTime(attribute.revoked ? attribute.revoke_time : attribute.create_time) }}
              </span>
            </div>
            <span
              class="n-status"
              :class="attribute.revoked ? 'is-danger' : 'is-success'"
            >
              {{ attribute.revoked ? '已撤销' : '生效中' }}
            </span>
          </div>
          <div class="n-revoke-mobile-value">
            {{ attributeLabel(attribute.attr_key) }} = {{ attribute.attr_value }}
          </div>
          <div class="n-admin-mobile-actions">
            <el-button
              v-if="attribute.revoked"
              type="success"
              plain
              :loading="restoringId === attribute.revoke_id"
              @click="restoreAttribute(attribute)"
            >
              恢复附加属性
            </el-button>
            <el-button
              v-else
              type="danger"
              plain
              :loading="revokingKey === attribute.key"
              @click="revokeAttribute(attribute)"
            >
              撤销附加属性
            </el-button>
            <span class="n-muted-cell">
              {{
                attribute.revoked
                  ? `撤销人：${attribute.revoke_admin_username || '—'}`
                  : '当前生效'
              }}
            </span>
          </div>
        </article>
      </div>

      <footer class="n-table-footer">
        <span>显示 {{ pageAttributes.length }} / {{ filteredAttributes.length }} 条附加属性</span>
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
