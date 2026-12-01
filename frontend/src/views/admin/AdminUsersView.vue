<script setup>
import {
  CircleCheck,
  CircleClose,
  Delete,
  Edit,
  Refresh,
  Search,
} from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, onMounted, reactive, ref } from 'vue'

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
  if (!query) return users.value
  return users.value.filter((user) =>
    [user.username, user.department, user.rank, user.role]
      .some((value) => String(value).toLowerCase().includes(query)),
  )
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
  <div class="page-stack">
    <PageHeader title="用户管理" caption="查看系统账号并维护 CP-ABE 属性">
      <el-button :icon="Refresh" :loading="loading" @click="loadUsers">刷新</el-button>
    </PageHeader>

    <section class="surface-panel table-panel">
      <div class="table-toolbar">
        <el-input
          v-model="keyword"
          :prefix-icon="Search"
          placeholder="搜索用户名或属性"
          clearable
          class="table-search"
        />
        <span class="record-count">共 {{ filteredUsers.length }} 位用户</span>
      </div>

      <div class="table-shell admin-user-table-shell">
        <el-table
          v-loading="loading"
          :data="filteredUsers"
          row-key="id"
          empty-text="暂无用户"
          class="data-table admin-user-table"
        >
          <el-table-column label="用户名" width="145">
            <template #default="{ row }">
              <div class="identity-cell">
                <el-avatar :size="34">{{ row.username.slice(0, 1).toUpperCase() }}</el-avatar>
                <div>
                  <strong>{{ row.username }}</strong>
                  <span>ID {{ row.id }}</span>
                </div>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="属性标签">
            <template #default="{ row }">
              <div class="attribute-tags">
                <el-tag size="small" effect="plain">{{ row.department }}</el-tag>
                <el-tag size="small" effect="plain">{{ row.rank }}</el-tag>
                <el-tag size="small" effect="plain">{{ row.role }}</el-tag>
                <el-tag
                  v-for="tag in row.extra_attributes"
                  :key="tag.id"
                  size="small"
                  :type="tag.is_revoked ? 'info' : 'warning'"
                  :class="{ 'revoked-attribute-tag': tag.is_revoked }"
                  effect="plain"
                >
                  {{ tag.attr_key }}：{{ tag.attr_value }}
                  <span v-if="tag.is_revoked">【已撤销】</span>
                </el-tag>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="76">
            <template #default="{ row }">
              <el-tag :type="row.is_enabled ? 'success' : 'danger'" effect="light">
                {{ row.is_enabled ? '启用' : '禁用' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="ABE 私钥" width="110">
            <template #default>
              <el-tag type="info" effect="plain">私钥已生成</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="注册时间" width="145">
            <template #default="{ row }">{{ formatDateTime(row.create_time) }}</template>
          </el-table-column>
          <el-table-column label="操作" width="120" align="center">
            <template #default="{ row }">
              <el-tooltip content="用户详情" placement="top">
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
                :title="row.is_enabled ? '禁用用户' : '启用用户'"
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

      <div class="user-mobile-list">
        <article v-for="user in filteredUsers" :key="user.id" class="user-mobile-card">
          <div class="user-mobile-heading">
            <div class="identity-cell">
              <el-avatar :size="34">{{ user.username.slice(0, 1).toUpperCase() }}</el-avatar>
              <div>
                <strong>{{ user.username }}</strong>
                <span>ID {{ user.id }}</span>
              </div>
            </div>
            <el-tag :type="user.is_enabled ? 'success' : 'danger'" effect="light">
              {{ user.is_enabled ? '启用' : '禁用' }}
            </el-tag>
          </div>
          <div class="attribute-tags">
            <el-tag size="small" effect="plain">{{ user.department }}</el-tag>
            <el-tag size="small" effect="plain">{{ user.rank }}</el-tag>
            <el-tag size="small" effect="plain">{{ user.role }}</el-tag>
            <el-tag
              v-for="tag in user.extra_attributes"
              :key="tag.id"
              size="small"
              :type="tag.is_revoked ? 'info' : 'warning'"
              :class="{ 'revoked-attribute-tag': tag.is_revoked }"
              effect="plain"
            >
              {{ tag.attr_key }}：{{ tag.attr_value }}
              <span v-if="tag.is_revoked">【已撤销】</span>
            </el-tag>
          </div>
          <div class="user-mobile-meta">
            <span>私钥已生成</span>
            <time>{{ formatDateTime(user.create_time) }}</time>
          </div>
          <div class="user-mobile-actions">
            <el-button
              :icon="Edit"
              :loading="detailLoadingId === user.id"
              @click="openEditor(user)"
            >
              编辑属性
            </el-button>
            <el-button
              v-if="user.id !== auth.user.value?.id"
              :icon="user.is_enabled ? CircleClose : CircleCheck"
              :loading="statusChangingId === user.id"
              @click="toggleUserStatus(user)"
            >
              {{ user.is_enabled ? '禁用' : '启用' }}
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
          </div>
        </article>
      </div>
    </section>

    <el-dialog
      v-model="dialogVisible"
      title="用户详情与附加属性"
      width="480px"
      destroy-on-close
    >
      <div v-if="editingUser" class="dialog-user-summary">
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
          <div class="assigned-extra-list">
            <div
              v-for="tag in editingUser?.extra_attributes || []"
              :key="tag.id"
              class="assigned-extra-item"
            >
              <el-tag
                size="small"
                type="warning"
                effect="plain"
              >
                {{ tag.attr_key }}：{{ tag.attr_value }}
              </el-tag>
            </div>
            <span v-if="!editingUser?.extra_attributes?.length" class="empty-inline">
              暂未分配附加属性
            </span>
          </div>
        </el-form-item>
        <div class="dialog-note">
          分配附加属性后，该属性会加入用户的ABE属性集合，参与文件访问策略解密校验；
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
