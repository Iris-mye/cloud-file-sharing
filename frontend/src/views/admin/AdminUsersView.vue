<script setup>
import {
  CircleCheck,
  CircleClose,
  Delete,
  Edit,
  Refresh,
  Search,
  UserFilled,
} from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, onMounted, reactive, ref, watch } from 'vue'

import PageHeader from '@/components/PageHeader.vue'
import {
  deleteUser,
  getUserDetail,
  listUsers,
  updateUserAttributes,
  updateUserStatus,
} from '@/api/admin'
import { useAttributeDictionary } from '@/stores/attributes'
import { useAuth } from '@/stores/auth'
import { formatDateTime } from '@/utils/format'

const auth = useAuth()
const attributeDictionary = useAttributeDictionary()
const users = ref([])
const loading = ref(false)
const saving = ref(false)
const detailLoadingId = ref(null)
const statusChangingId = ref(null)
const deletingId = ref(null)
const keyword = ref('')
const statusFilter = ref('all')
const currentPage = ref(1)
const pageSize = 10
const dialogVisible = ref(false)
const editingUser = ref(null)
const editForm = reactive({
  department: '',
  rank: '',
  proj: [],
  secret: [],
})
const newExtraAttributes = reactive({
  proj: [],
  secret: [],
})

const filteredUsers = computed(() => {
  const query = keyword.value.trim().toLowerCase()
  return users.value.filter((user) => {
    const matchesStatus =
      statusFilter.value === 'all'
      || (statusFilter.value === 'enabled' && user.is_enabled)
      || (statusFilter.value === 'disabled' && !user.is_enabled)
    const matchesKeyword =
      !query
      || [user.username, user.department, user.rank, user.role]
        .some((value) => String(value || '').toLowerCase().includes(query))
    return matchesStatus && matchesKeyword
  })
})
const enabledCount = computed(
  () => users.value.filter((user) => user.is_enabled).length,
)
const disabledCount = computed(() => users.value.length - enabledCount.value)
const pageUsers = computed(() => {
  const start = (currentPage.value - 1) * pageSize
  return filteredUsers.value.slice(start, start + pageSize)
})

const departmentOptions = computed(() =>
  Array.from(new Set([
    ...(attributeDictionary.optionsByType.value.department || []),
    editForm.department,
  ].filter(Boolean))),
)
const rankOptions = computed(() =>
  Array.from(new Set([
    ...(attributeDictionary.optionsByType.value.rank || []),
    editForm.rank,
  ].filter(Boolean))),
)
const projectOptions = computed(
  () => (attributeDictionary.optionsByType.value.proj || [])
    .filter((value) => !editForm.proj.includes(value)),
)
const secretOptions = computed(
  () => (attributeDictionary.optionsByType.value.secret || [])
    .filter((value) => !editForm.secret.includes(value)),
)

watch([keyword, statusFilter], () => {
  currentPage.value = 1
})

async function loadUsers() {
  loading.value = true
  try {
    const [userRows] = await Promise.all([
      listUsers(),
      attributeDictionary.refreshAttributeOptions(),
    ])
    users.value = userRows
  } finally {
    loading.value = false
  }
}

async function openEditor(user) {
  detailLoadingId.value = user.id
  try {
    const detail = await getUserDetail(user.id)
    editingUser.value = detail
    editForm.department = detail.department
    editForm.rank = detail.rank
    editForm.proj = (detail.extra_attributes || [])
      .filter((item) => item.attr_key === 'proj')
      .map((item) => item.attr_value)
    editForm.secret = (detail.extra_attributes || [])
      .filter((item) => item.attr_key === 'secret')
      .map((item) => item.attr_value)
    newExtraAttributes.proj = []
    newExtraAttributes.secret = []
    dialogVisible.value = true
  } catch {
    return
  } finally {
    detailLoadingId.value = null
  }
}

async function saveAttributes() {
  if (!editForm.department || !editForm.rank) {
    ElMessage.warning('请选择部门和职级')
    return
  }
  try {
    await ElMessageBox.confirm(
      '修改属性会重新生成该用户的 ABE 私钥，修改后用户可能无法解密历史文件。是否继续？',
      '确认修改属性',
      {
        confirmButtonText: '确认修改',
        cancelButtonText: '取消',
        type: 'warning',
      },
    )
  } catch {
    return
  }

  saving.value = true
  try {
    const updated = await updateUserAttributes({
      user_id: editingUser.value.id,
      department: editForm.department,
      rank: editForm.rank,
      extra_attributes: [
        ...editForm.proj.map((value) => ({ attr_key: 'proj', attr_value: value })),
        ...editForm.secret.map((value) => ({ attr_key: 'secret', attr_value: value })),
        ...newExtraAttributes.proj.map((value) => ({ attr_key: 'proj', attr_value: value })),
        ...newExtraAttributes.secret.map((value) => ({ attr_key: 'secret', attr_value: value })),
      ],
    })
    users.value = users.value.map((user) =>
      user.id === updated.id ? { ...user, ...updated } : user,
    )
    dialogVisible.value = false
    ElMessage.success('属性已更新，用户私钥已重新生成')
  } finally {
    saving.value = false
  }
}

async function toggleUserStatus(user) {
  const nextEnabled = !user.is_enabled
  try {
    await ElMessageBox.confirm(
      nextEnabled
        ? `确定启用账号“${user.username}”？`
        : `确定禁用账号“${user.username}”？禁用后该账号将无法登录。`,
      nextEnabled ? '启用用户' : '禁用用户',
      {
        confirmButtonText: nextEnabled ? '确认启用' : '确认禁用',
        cancelButtonText: '取消',
        type: 'warning',
      },
    )
  } catch {
    return
  }

  statusChangingId.value = user.id
  try {
    const updated = await updateUserStatus(user.id, nextEnabled)
    Object.assign(user, updated)
    ElMessage.success(nextEnabled ? '用户已启用' : '用户已禁用')
  } catch (error) {
    ElMessage.error(error.message || (nextEnabled ? '用户启用失败' : '用户禁用失败'))
  } finally {
    statusChangingId.value = null
  }
}

async function removeUser(user) {
  try {
    await ElMessageBox.confirm(
      `将删除用户“${user.username}”及其全部文件和文件记录，审计日志会保留。确定继续？`,
      '删除用户',
      {
        confirmButtonText: '确认删除',
        cancelButtonText: '取消',
        type: 'error',
      },
    )
  } catch {
    return
  }

  deletingId.value = user.id
  try {
    await deleteUser(user.id)
    users.value = users.value.filter((item) => item.id !== user.id)
    ElMessage.success('用户已删除')
  } finally {
    deletingId.value = null
  }
}

onMounted(loadUsers)
</script>

<template>
  <div class="n-page-stack">
    <PageHeader
      eyebrow="Administration"
      title="用户管理"
      caption="管理用户属性、启用状态与账号生命周期。"
    >
      <el-button :icon="Refresh" :loading="loading" @click="loadUsers">刷新</el-button>
    </PageHeader>

    <section class="n-stats-grid">
      <article class="n-stat-card">
        <span class="n-stat-icon"><el-icon><UserFilled /></el-icon></span>
        <div class="n-stat-main">
          <span>用户总数</span>
          <div class="n-stat-value">
            <strong>{{ users.length }}</strong>
            <small>组织账号</small>
          </div>
        </div>
      </article>
      <article class="n-stat-card">
        <span class="n-stat-icon is-green"><el-icon><CircleCheck /></el-icon></span>
        <div class="n-stat-main">
          <span>已启用</span>
          <div class="n-stat-value">
            <strong>{{ enabledCount }}</strong>
            <small>可正常登录</small>
          </div>
        </div>
      </article>
      <article class="n-stat-card">
        <span class="n-stat-icon is-red"><el-icon><CircleClose /></el-icon></span>
        <div class="n-stat-main">
          <span>已停用</span>
          <div class="n-stat-value">
            <strong>{{ disabledCount }}</strong>
            <small>登录会被拒绝</small>
          </div>
        </div>
      </article>
    </section>

    <section class="n-panel">
      <header class="n-panel-head">
        <div>
          <div class="n-panel-title">
            <h2>用户列表</h2>
            <span>{{ filteredUsers.length }} USERS</span>
          </div>
          <p>点击用户可维护基础属性、附加属性与账号状态</p>
        </div>
        <div class="n-toolbar">
          <el-input
            v-model="keyword"
            :prefix-icon="Search"
            placeholder="搜索用户名、部门或角色"
            clearable
            class="n-search"
          />
          <span class="n-count">共 {{ filteredUsers.length }} 位用户</span>
        </div>
      </header>

      <div class="n-tabs">
        <button
          type="button"
          class="n-tab"
          :class="{ 'is-active': statusFilter === 'all' }"
          @click="statusFilter = 'all'"
        >
          全部用户
        </button>
        <button
          type="button"
          class="n-tab"
          :class="{ 'is-active': statusFilter === 'enabled' }"
          @click="statusFilter = 'enabled'"
        >
          已启用
        </button>
        <button
          type="button"
          class="n-tab"
          :class="{ 'is-active': statusFilter === 'disabled' }"
          @click="statusFilter = 'disabled'"
        >
          已停用
        </button>
      </div>

      <div class="n-table-desktop">
        <el-table
          v-loading="loading"
          :data="pageUsers"
          row-key="id"
          empty-text="暂无用户"
          class="data-table n-admin-table n-user-table"
        >
          <el-table-column label="用户" min-width="165">
            <template #default="{ row }">
              <div class="n-identity">
                <span class="n-identity-avatar">
                  {{ row.username.slice(0, 1).toUpperCase() }}
                </span>
                <span class="n-identity-copy">
                  <strong>{{ row.username }}</strong>
                  <span>ID {{ row.id }}</span>
                </span>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="部门 / 职级" min-width="150">
            <template #default="{ row }">
              <span class="n-mono-cell">
                {{ row.department }} · {{ row.rank }}
              </span>
            </template>
          </el-table-column>
          <el-table-column label="角色" width="120">
            <template #default="{ row }">
              <span class="n-role-tag">{{ row.role }}</span>
            </template>
          </el-table-column>
          <el-table-column label="附加属性" min-width="210">
            <template #default="{ row }">
              <div v-if="row.extra_attributes?.length" class="n-tag-list">
                <el-tag
                  v-for="tag in row.extra_attributes"
                  :key="tag.id"
                  size="small"
                  :type="tag.is_revoked ? 'danger' : 'warning'"
                  :class="{ 'is-revoked': tag.is_revoked }"
                  effect="plain"
                >
                  {{ tag.attr_key }}={{ tag.attr_value }}
                </el-tag>
              </div>
              <span v-else class="n-muted-cell">暂无附加属性</span>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="90">
            <template #default="{ row }">
              <span
                class="n-status"
                :class="row.is_enabled ? 'is-success' : 'is-danger'"
              >
                {{ row.is_enabled ? '已启用' : '已禁用' }}
              </span>
            </template>
          </el-table-column>
          <el-table-column label="注册时间" width="142">
            <template #default="{ row }">{{ formatDateTime(row.create_time) }}</template>
          </el-table-column>
          <el-table-column label="操作" width="145" align="right">
            <template #default="{ row }">
              <el-tooltip content="编辑用户属性" placement="top">
                <el-button
                  :icon="Edit"
                  text
                  type="primary"
                  :loading="detailLoadingId === row.id"
                  aria-label="用户详情"
                  @click="openEditor(row)"
                />
              </el-tooltip>
              <el-button
                v-if="row.id !== auth.user.value?.id"
                :icon="row.is_enabled ? CircleClose : CircleCheck"
                text
                :type="row.is_enabled ? 'warning' : 'success'"
                :loading="statusChangingId === row.id"
                :title="row.is_enabled ? '停用用户' : '启用用户'"
                :aria-label="row.is_enabled ? '禁用用户' : '启用用户'"
                @click="toggleUserStatus(row)"
              />
              <el-button
                v-if="row.id !== auth.user.value?.id"
                :icon="Delete"
                text
                type="danger"
                :loading="deletingId === row.id"
                title="删除用户"
                aria-label="删除用户"
                @click="removeUser(row)"
              />
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="n-admin-mobile-list">
        <article
          v-for="user in pageUsers"
          :key="user.id"
          class="n-admin-mobile-card n-user-mobile-card"
        >
          <div class="n-admin-mobile-head">
            <div class="n-identity">
              <span class="n-identity-avatar">
                {{ user.username.slice(0, 1).toUpperCase() }}
              </span>
              <span class="n-identity-copy">
                <strong>{{ user.username }}</strong>
                <span>ID {{ user.id }}</span>
              </span>
            </div>
            <span
              class="n-status"
              :class="user.is_enabled ? 'is-success' : 'is-danger'"
            >
              {{ user.is_enabled ? '已启用' : '已禁用' }}
            </span>
          </div>
          <div class="n-user-mobile-meta">
            <span>{{ user.department }} · {{ user.rank }}</span>
            <span>{{ user.role }}</span>
          </div>
          <div class="n-tag-list">
            <el-tag
              v-for="tag in user.extra_attributes"
              :key="tag.id"
              size="small"
              :type="tag.is_revoked ? 'danger' : 'warning'"
              :class="{ 'is-revoked': tag.is_revoked }"
              effect="plain"
            >
              {{ tag.attr_key }}={{ tag.attr_value }}
            </el-tag>
          </div>
          <div class="n-admin-mobile-actions">
            <el-button
              :icon="Edit"
              :loading="detailLoadingId === user.id"
              @click="openEditor(user)"
            >
              编辑属性
            </el-button>
            <span class="n-inline-actions">
              <el-button
                v-if="user.id !== auth.user.value?.id"
                :icon="user.is_enabled ? CircleClose : CircleCheck"
                :loading="statusChangingId === user.id"
                @click="toggleUserStatus(user)"
              >
                {{ user.is_enabled ? '停用' : '启用' }}
              </el-button>
              <el-button
                v-if="user.id !== auth.user.value?.id"
                :icon="Delete"
                type="danger"
                plain
                :loading="deletingId === user.id"
                @click="removeUser(user)"
              >
                删除
              </el-button>
            </span>
          </div>
          <time class="n-user-mobile-time">{{ formatDateTime(user.create_time) }}</time>
        </article>
      </div>

      <footer class="n-table-footer">
        <span>显示 {{ pageUsers.length }} / {{ filteredUsers.length }} 位用户</span>
        <el-pagination
          v-model:current-page="currentPage"
          background
          layout="prev, pager, next"
          :page-size="pageSize"
          :total="filteredUsers.length"
          hide-on-single-page
        />
      </footer>
    </section>

    <el-dialog
      v-model="dialogVisible"
      title="用户详情与附加属性"
      width="min(520px, 92vw)"
      destroy-on-close
    >
      <div v-if="editingUser" class="n-dialog-summary">
        <span>目标账号</span>
        <strong>{{ editingUser.username }}</strong>
      </div>
      <el-form label-position="top">
        <el-form-item label="部门">
          <el-select v-model="editForm.department" class="full-width">
            <el-option
              v-for="department in departmentOptions"
              :key="department"
              :label="department"
              :value="department"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="职级">
          <el-select v-model="editForm.rank" class="full-width">
            <el-option
              v-for="rank in rankOptions"
              :key="rank"
              :label="rank"
              :value="rank"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="新增项目标签">
          <el-select
            v-model="newExtraAttributes.proj"
            multiple
            clearable
            class="full-width"
            placeholder="选择要分配给用户的附加属性"
          >
            <el-option
              v-for="value in projectOptions"
              :key="value"
              :label="value"
              :value="value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="新增保密标签">
          <el-select
            v-model="newExtraAttributes.secret"
            multiple
            clearable
            class="full-width"
            placeholder="选择要分配给用户的附加属性"
          >
            <el-option
              v-for="value in secretOptions"
              :key="value"
              :label="value"
              :value="value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="已分配附加属性">
          <div class="n-tag-list">
            <div
              v-for="tag in editingUser?.extra_attributes || []"
              :key="tag.id"
            >
              <el-tag
                size="small"
                type="warning"
                effect="plain"
              >
                {{ tag.attr_key }}：{{ tag.attr_value }}
              </el-tag>
            </div>
            <span v-if="!editingUser?.extra_attributes?.length" class="n-muted-cell">
              暂未分配附加属性
            </span>
          </div>
        </el-form-item>
        <div class="n-dialog-note">
          分配附加属性后，该属性会加入用户的 ABE 属性集合，参与文件访问策略解密校验。
        </div>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveAttributes">
          保存修改
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>
