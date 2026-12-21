<script setup>
import {
  Collection,
  Delete,
  Document,
  Lock,
  Refresh,
  Search,
} from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, onMounted, ref, watch } from 'vue'

import PageHeader from '@/components/PageHeader.vue'
import { deleteFile, listAllFiles, listUsers } from '@/api/admin'
import { formatDateTime, formatFileSize } from '@/utils/format'

const files = ref([])
const users = ref([])
const loading = ref(false)
const deletingId = ref(null)
const keyword = ref('')
const departmentFilter = ref('')
const policyFilter = ref('all')
const currentPage = ref(1)
const pageSize = 10

const userMap = computed(() =>
  new Map(users.value.map((user) => [user.id, user.username])),
)
const userById = computed(() =>
  new Map(users.value.map((user) => [user.id, user])),
)
const totalSize = computed(
  () => files.value.reduce((sum, file) => sum + (Number(file.file_size) || 0), 0),
)
const protectedCount = computed(
  () => files.value.filter((file) => !file.is_public).length,
)
const todayUploadCount = computed(() => {
  const today = new Date().toISOString().slice(0, 10)
  return files.value.filter(
    (file) => String(file.upload_time || '').slice(0, 10) === today,
  ).length
})
const departmentOptions = computed(
  () => Array.from(new Set(users.value.map((user) => user.department).filter(Boolean))),
)
const filteredFiles = computed(() => {
  const query = keyword.value.trim().toLowerCase()
  return files.value.filter((file) => {
    const uploader = userById.value.get(file.upload_uid)
    const matchesDepartment =
      !departmentFilter.value || uploader?.department === departmentFilter.value
    const matchesPolicy =
      policyFilter.value === 'all'
      || (policyFilter.value === 'protected' && !file.is_public)
      || (policyFilter.value === 'public' && file.is_public)
    const matchesKeyword =
      !query
      || [file.file_name, file.access_policy, uploaderName(file.upload_uid)]
        .some((value) => String(value || '').toLowerCase().includes(query))
    return matchesDepartment && matchesPolicy && matchesKeyword
  })
})
const pageFiles = computed(() => {
  const start = (currentPage.value - 1) * pageSize
  return filteredFiles.value.slice(start, start + pageSize)
})

watch([keyword, departmentFilter, policyFilter], () => {
  currentPage.value = 1
})

function uploaderName(userId) {
  return userMap.value.get(userId) || `用户 #${userId}`
}

function policyTags(file) {
  if (file.is_public) {
    return [{ key: 'PUBLIC', value: '无属性限制' }]
  }
  const matches = [...String(file.access_policy || '').matchAll(
    /(department|rank|role|proj|secret):([^\s()]+)/g,
  )]
  return matches.map((match) => ({ key: match[1], value: match[2] }))
}

async function loadFiles() {
  loading.value = true
  try {
    const [userRows, fileRows] = await Promise.all([listUsers(), listAllFiles()])
    users.value = userRows
    files.value = fileRows
  } finally {
    loading.value = false
  }
}

async function confirmDelete(file) {
  try {
    await ElMessageBox.confirm(
      `将同时删除对象存储文件和数据库记录：${file.file_name}`,
      '删除文件',
      {
        confirmButtonText: '确认删除',
        cancelButtonText: '取消',
        type: 'warning',
      },
    )
  } catch {
    return
  }

  deletingId.value = file.id
  try {
    await deleteFile(file.id)
    files.value = files.value.filter((item) => item.id !== file.id)
    ElMessage.success('文件已删除')
  } finally {
    deletingId.value = null
  }
}

onMounted(loadFiles)
</script>

<template>
  <div class="n-page-stack">
    <PageHeader
      eyebrow="Administration"
      title="全局文件"
      caption="查看系统内全部文件、上传者和访问策略。"
    >
      <el-button :icon="Refresh" :loading="loading" @click="loadFiles">刷新</el-button>
    </PageHeader>

    <section class="n-stats-grid">
      <article class="n-stat-card">
        <span class="n-stat-icon"><el-icon><Collection /></el-icon></span>
        <div class="n-stat-main">
          <span>文件总数</span>
          <div class="n-stat-value">
            <strong>{{ files.length }}</strong>
            <small>全系统文件记录</small>
          </div>
        </div>
      </article>
      <article class="n-stat-card">
        <span class="n-stat-icon is-violet"><el-icon><Document /></el-icon></span>
        <div class="n-stat-main">
          <span>存储占用</span>
          <div class="n-stat-value">
            <strong>{{ formatFileSize(totalSize) }}</strong>
            <small>按文件大小汇总</small>
          </div>
        </div>
      </article>
      <article class="n-stat-card">
        <span class="n-stat-icon is-amber"><el-icon><Lock /></el-icon></span>
        <div class="n-stat-main">
          <span>策略保护</span>
          <div class="n-stat-value">
            <strong>{{ protectedCount }}</strong>
            <small>{{ todayUploadCount }} 个今日上传</small>
          </div>
        </div>
      </article>
    </section>

    <section class="n-panel">
      <header class="n-panel-head">
        <div>
          <div class="n-panel-title">
            <h2>全部文件</h2>
            <span>{{ filteredFiles.length }} FILES</span>
          </div>
          <p>管理员可查看所有文件及其访问策略，并删除单个文件</p>
        </div>
        <div class="n-toolbar">
          <el-input
            v-model="keyword"
            :prefix-icon="Search"
            placeholder="搜索文件、上传人或策略"
            clearable
            class="n-search"
          />
          <el-select
            v-model="departmentFilter"
            clearable
            placeholder="全部部门"
            class="n-filter"
          >
            <el-option
              v-for="department in departmentOptions"
              :key="department"
              :label="department"
              :value="department"
            />
          </el-select>
        </div>
      </header>

      <div class="n-tabs">
        <button
          type="button"
          class="n-tab"
          :class="{ 'is-active': policyFilter === 'all' }"
          @click="policyFilter = 'all'"
        >
          全部文件
        </button>
        <button
          type="button"
          class="n-tab"
          :class="{ 'is-active': policyFilter === 'protected' }"
          @click="policyFilter = 'protected'"
        >
          策略保护
        </button>
        <button
          type="button"
          class="n-tab"
          :class="{ 'is-active': policyFilter === 'public' }"
          @click="policyFilter = 'public'"
        >
          无属性限制
        </button>
      </div>

      <div class="n-table-desktop">
        <el-table
          v-loading="loading"
          :data="pageFiles"
          row-key="id"
          empty-text="暂无文件"
          class="data-table n-admin-table n-admin-file-table"
        >
          <el-table-column label="文件" min-width="220">
            <template #default="{ row }">
              <div class="n-file-cell">
                <span class="n-file-icon"><el-icon><Document /></el-icon></span>
                <span class="n-file-meta">
                  <strong :title="row.file_name">{{ row.file_name }}</strong>
                  <span>{{ formatFileSize(row.file_size) }} · #{{ row.id }}</span>
                </span>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="上传者" width="145">
            <template #default="{ row }">
              <div class="n-identity-copy">
                <strong>{{ uploaderName(row.upload_uid) }}</strong>
                <span>{{ userById.get(row.upload_uid)?.department || '—' }}</span>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="访问策略" min-width="230">
            <template #default="{ row }">
              <code class="n-policy-code" :title="row.access_policy">
                {{ row.is_public ? 'PUBLIC' : row.access_policy }}
              </code>
              <div class="n-tag-list n-policy-tags">
                <el-tag
                  v-for="tag in policyTags(row)"
                  :key="`${tag.key}-${tag.value}`"
                  size="small"
                  effect="plain"
                >
                  {{ tag.key }}={{ tag.value }}
                </el-tag>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="上传时间" width="150">
            <template #default="{ row }">{{ formatDateTime(row.upload_time) }}</template>
          </el-table-column>
          <el-table-column label="操作" width="90" align="right">
            <template #default="{ row }">
              <el-button
                type="danger"
                text
                :icon="Delete"
                :loading="deletingId === row.id"
                aria-label="删除文件"
                @click="confirmDelete(row)"
              >
                删除
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="n-admin-mobile-list">
        <article v-for="file in pageFiles" :key="file.id" class="n-admin-mobile-card">
          <div class="n-admin-mobile-head">
            <div>
              <strong>{{ file.file_name }}</strong>
              <span>{{ formatFileSize(file.file_size) }} · #{{ file.id }}</span>
            </div>
            <el-button
              type="danger"
              text
              :icon="Delete"
              :loading="deletingId === file.id"
              aria-label="删除文件"
              @click="confirmDelete(file)"
            />
          </div>
          <code class="n-policy-code n-mobile-policy-code">
            {{ file.is_public ? 'PUBLIC' : file.access_policy }}
          </code>
          <div class="n-user-mobile-meta">
            <span>{{ uploaderName(file.upload_uid) }}</span>
            <span>{{ userById.get(file.upload_uid)?.department || '—' }}</span>
          </div>
          <div class="n-tag-list">
            <el-tag
              v-for="tag in policyTags(file)"
              :key="`${tag.key}-${tag.value}`"
              size="small"
              effect="plain"
            >
              {{ tag.key }}={{ tag.value }}
            </el-tag>
          </div>
          <time class="n-user-mobile-time">{{ formatDateTime(file.upload_time) }}</time>
        </article>
      </div>

      <footer class="n-table-footer">
        <span>显示 {{ pageFiles.length }} / {{ filteredFiles.length }} 个文件</span>
        <el-pagination
          v-model:current-page="currentPage"
          background
          layout="prev, pager, next"
          :page-size="pageSize"
          :total="filteredFiles.length"
          hide-on-single-page
        />
      </footer>
    </section>
  </div>
</template>
