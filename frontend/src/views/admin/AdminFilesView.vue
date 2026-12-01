<script setup>
import { Delete, Refresh, Search } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, onMounted, ref } from 'vue'

import PageHeader from '@/components/PageHeader.vue'
import { deleteFile, listAllFiles, listUsers } from '@/api/admin'
import { formatDateTime, formatFileSize } from '@/utils/format'

const files = ref([])
const users = ref([])
const loading = ref(false)
const deletingId = ref(null)
const keyword = ref('')

const userMap = computed(() =>
  new Map(users.value.map((user) => [user.id, user.username])),
)
const filteredFiles = computed(() => {
  const query = keyword.value.trim().toLowerCase()
  if (!query) return files.value
  return files.value.filter((file) =>
    [file.file_name, file.access_policy, userMap.value.get(file.upload_uid)]
      .some((value) => String(value || '').toLowerCase().includes(query)),
  )
})

function uploaderName(userId) {
  return userMap.value.get(userId) || `用户 #${userId}`
}

function policyTags(file) {
  if (file.is_public) {
    return [{ key: 'PUBLIC', value: '无属性限制' }]
  }
  const matches = [...String(file.access_policy || '').matchAll(
    /(department|rank|role):([^\s()]+)/g,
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
  <div class="page-stack">
    <PageHeader title="全局文件" caption="审计系统内全部文件记录">
      <el-button :icon="Refresh" :loading="loading" @click="loadFiles">刷新</el-button>
    </PageHeader>

    <section class="surface-panel table-panel">
      <div class="table-toolbar">
        <el-input
          v-model="keyword"
          :prefix-icon="Search"
          placeholder="搜索文件、上传人或策略"
          clearable
          class="table-search"
        />
        <span class="record-count">共 {{ filteredFiles.length }} 个文件</span>
      </div>

      <div class="table-shell admin-file-table-shell">
        <el-table
          v-loading="loading"
          :data="filteredFiles"
          row-key="id"
          empty-text="暂无文件"
          class="data-table admin-file-table"
        >
          <el-table-column prop="file_name" label="文件名" width="180" show-overflow-tooltip />
          <el-table-column label="上传人" width="105" show-overflow-tooltip>
            <template #default="{ row }">{{ uploaderName(row.upload_uid) }}</template>
          </el-table-column>
          <el-table-column label="属性标签">
            <template #default="{ row }">
              <div class="attribute-tags compact-policy-tags">
                <el-tag
                  v-for="tag in policyTags(row)"
                  :key="`${tag.key}-${tag.value}`"
                  size="small"
                  effect="plain"
                >
                  {{ tag.key }}：{{ tag.value }}
                </el-tag>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="文件大小" width="90">
            <template #default="{ row }">
              {{ row.file_size ? formatFileSize(row.file_size) : '—' }}
            </template>
          </el-table-column>
          <el-table-column label="上传时间" width="145">
            <template #default="{ row }">{{ formatDateTime(row.upload_time) }}</template>
          </el-table-column>
          <el-table-column label="操作" width="72" align="center">
            <template #default="{ row }">
              <el-tooltip content="删除文件" placement="top">
                <el-button
                  type="danger"
                  text
                  :icon="Delete"
                  :loading="deletingId === row.id"
                  aria-label="删除文件"
                  @click="confirmDelete(row)"
                />
              </el-tooltip>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="file-mobile-list">
        <article v-for="file in filteredFiles" :key="file.id" class="file-mobile-card">
          <div class="file-mobile-heading">
            <strong>{{ file.file_name }}</strong>
            <el-button
              type="danger"
              text
              :icon="Delete"
              :loading="deletingId === file.id"
              aria-label="删除文件"
              @click="confirmDelete(file)"
            />
          </div>
          <div class="attribute-tags compact-policy-tags">
            <el-tag
              v-for="tag in policyTags(file)"
              :key="`${tag.key}-${tag.value}`"
              size="small"
              effect="plain"
            >
              {{ tag.key }}：{{ tag.value }}
            </el-tag>
          </div>
          <dl class="file-mobile-meta">
            <div><dt>上传人</dt><dd>{{ uploaderName(file.upload_uid) }}</dd></div>
            <div><dt>大小</dt><dd>{{ file.file_size ? formatFileSize(file.file_size) : '—' }}</dd></div>
            <div><dt>上传时间</dt><dd>{{ formatDateTime(file.upload_time) }}</dd></div>
          </dl>
        </article>
      </div>
    </section>
  </div>
</template>
