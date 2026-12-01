<script setup>
import { Refresh, Search } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, onMounted, ref } from 'vue'

import PageHeader from '@/components/PageHeader.vue'
import { listUsers } from '@/api/admin'
import { revokeUserAttribute } from '@/api/revoke'
import { formatDateTime } from '@/utils/format'

const users = ref([])
const loading = ref(false)
const revokingKey = ref('')
const filterUserId = ref(null)
const keyword = ref('')

const assignedAttributes = computed(() =>
  users.value.flatMap((user) =>
    (user.extra_attributes || []).map((attribute) => ({
      key: `${user.id}:${attribute.attr_key}:${attribute.attr_value}`,
      user_id: user.id,
      username: user.username,
      attr_key: attribute.attr_key,
      attr_value: attribute.attr_value,
      create_time: attribute.create_time,
      revoked: attribute.is_revoked,
    })),
  ),
)
const filteredAttributes = computed(() => {
  const query = keyword.value.trim().toLowerCase()
  return assignedAttributes.value.filter((attribute) => {
    const matchesUser = !filterUserId.value || attribute.user_id === filterUserId.value
    const matchesKeyword =
      !query ||
      [attribute.username, String(attribute.user_id), attribute.attr_key, attribute.attr_value]
        .some((value) => value.toLowerCase().includes(query))
    return matchesUser && matchesKeyword
  })
})

async function loadData() {
  loading.value = true
  try {
    users.value = await listUsers()
  } finally {
    loading.value = false
  }
}

async function revokeAttribute(attribute) {
  try {
    await ElMessageBox.confirm(
      `确定撤销“${attribute.username}”的附加属性“${attributeLabel(attribute.attr_key)}：${attribute.attr_value}”？撤销不会修改用户 sk。`,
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
  } finally {
    revokingKey.value = ''
  }
}

function attributeLabel(key) {
  return { proj: '项目标签', secret: '保密标签' }[key] || key
}

function revokeRowClassName({ row }) {
  return row.revoked ? 'is-revoked-row' : ''
}

onMounted(loadData)
</script>

<template>
  <div class="page-stack">
    <PageHeader title="属性撤销" caption="集中管理用户已分配的项目与保密附加属性">
      <el-button :icon="Refresh" :loading="loading" @click="loadData">刷新</el-button>
    </PageHeader>

    <section class="surface-panel table-panel">
      <div class="table-toolbar">
        <div class="toolbar-filters">
          <el-input
            v-model="keyword"
            :prefix-icon="Search"
            placeholder="搜索用户、ID 或附加属性"
            clearable
            class="table-search"
          />
          <el-select
            v-model="filterUserId"
            clearable
            placeholder="按用户筛选"
            class="operation-filter"
          >
            <el-option
              v-for="user in users"
              :key="user.id"
              :label="user.username"
              :value="user.id"
            />
          </el-select>
        </div>
        <span class="record-count">共 {{ filteredAttributes.length }} 个附加属性</span>
      </div>

      <div class="table-shell revoke-table-shell">
        <el-table
          v-loading="loading"
          :data="filteredAttributes"
          row-key="key"
          :row-class-name="revokeRowClassName"
          empty-text="暂无已分配附加属性"
          class="data-table revoke-table"
        >
          <el-table-column prop="username" label="用户名称" width="125" />
          <el-table-column prop="user_id" label="用户 ID" width="90" />
          <el-table-column label="属性类型" width="112">
            <template #default="{ row }">{{ attributeLabel(row.attr_key) }}</template>
          </el-table-column>
          <el-table-column label="属性值" width="170">
            <template #default="{ row }">
              {{ row.attr_value }}
              <span v-if="row.revoked" class="revoked-suffix">【已撤销】</span>
            </template>
          </el-table-column>
          <el-table-column label="分配时间" width="160">
            <template #default="{ row }">{{ formatDateTime(row.create_time) }}</template>
          </el-table-column>
          <el-table-column label="操作" width="105" align="center">
            <template #default="{ row }">
              <el-button
                v-if="!row.revoked"
                type="danger"
                text
                :loading="revokingKey === row.key"
                @click="revokeAttribute(row)"
              >
                撤销
              </el-button>
              <span v-else class="revoked-label">已撤销</span>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="revoke-mobile-list">
        <article
          v-for="attribute in filteredAttributes"
          :key="attribute.key"
          class="revoke-mobile-card"
          :class="{ 'is-revoked-card': attribute.revoked }"
        >
          <div class="user-mobile-heading">
            <div>
              <strong>{{ attribute.username }}</strong>
              <span class="mobile-user-id">用户 ID {{ attribute.user_id }}</span>
            </div>
            <el-tag :type="attribute.revoked ? 'info' : 'warning'" effect="light">
              {{ attribute.revoked ? '已撤销' : '生效中' }}
            </el-tag>
          </div>
          <div class="revoke-mobile-attribute">
            {{ attributeLabel(attribute.attr_key) }}：{{ attribute.attr_value }}
            <span v-if="attribute.revoked" class="revoked-suffix">【已撤销】</span>
          </div>
          <div class="user-mobile-meta">
            <span>分配于</span>
            <time>{{ formatDateTime(attribute.create_time) }}</time>
          </div>
          <el-button
            v-if="!attribute.revoked"
            type="danger"
            plain
            :loading="revokingKey === attribute.key"
            @click="revokeAttribute(attribute)"
          >
            撤销附加属性
          </el-button>
        </article>
      </div>
    </section>
  </div>
</template>
