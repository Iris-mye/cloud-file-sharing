<script setup>
import {
  Document,
  Download,
  Lock,
  Refresh,
  Search,
  UploadFilled,
} from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, onMounted, reactive, ref } from 'vue'

import PageHeader from '@/components/PageHeader.vue'
import EncryptedFileCard from '@/components/EncryptedFileCard.vue'
import { downloadFile, listFiles, uploadFile } from '@/api/files'
import { useAttributeDictionary } from '@/stores/attributes'
import { useAuth } from '@/stores/auth'
import { formatDateTime, formatFileSize, saveBlobResponse } from '@/utils/format'

const UNLIMITED = '__UNLIMITED__'
const DIMENSIONS = [
  { key: 'department', label: '部门' },
  { key: 'rank', label: '职级' },
  { key: 'role', label: '角色' },
  { key: 'proj', label: '项目标签' },
  { key: 'secret', label: '保密等级' },
]
const auth = useAuth()
const dictionary = useAttributeDictionary()
const files = ref([])
const loadingFiles = ref(false)
const uploading = ref(false)
const downloadingId = ref(null)
const selectedFile = ref(null)
const uploadRef = ref()
const keyword = ref('')
const fileFilter = ref('all')
const dimensionValues = reactive(
  Object.fromEntries(DIMENSIONS.map((dimension) => [dimension.key, []])),
)

const fileFilters = [
  { value: 'all', label: '全部文件' },
  { value: 'mine', label: '我的上传' },
  { value: 'protected', label: '策略保护' },
  { value: 'public', label: '无属性限制' },
]
const dimensionOptions = computed(() => dictionary.optionsByType.value)
const restrictedDimensions = computed(() =>
  DIMENSIONS.filter(({ key }) => hasRestrictedValues(dimensionValues[key])),
)
const isPublicPolicy = computed(() => restrictedDimensions.value.length === 0)
const policyExpression = computed(() => {
  if (isPublicPolicy.value) return 'PUBLIC'
  return restrictedDimensions.value
    .map(({ key }) => buildGroup(key, dimensionValues[key]))
    .join(' AND ')
})
const myUploadCount = computed(
  () => files.value.filter(
    (file) =>
      file.upload_uid === auth.user.value?.id
      || file.uploader_username === auth.user.value?.username,
  ).length,
)
const protectedFileCount = computed(
  () => files.value.filter((file) => !file.is_public).length,
)
const filteredFiles = computed(() => {
  const query = keyword.value.trim().toLowerCase()
  return files.value.filter((file) => {
    const isMine =
      file.upload_uid === auth.user.value?.id
      || file.uploader_username === auth.user.value?.username
    const matchesFilter =
      fileFilter.value === 'all'
      || (fileFilter.value === 'mine' && isMine)
      || (fileFilter.value === 'protected' && !file.is_public)
      || (fileFilter.value === 'public' && file.is_public)
    const matchesKeyword =
      !query
      || [file.file_name, file.access_policy, file.uploader_username]
        .some((value) => String(value || '').toLowerCase().includes(query))
    return matchesFilter && matchesKeyword
  })
})

onMounted(async () => {
  await dictionary.refreshAttributeOptions()
  initializePolicyDimensions()
  await loadFiles()
})

function initializePolicyDimensions() {
  for (const { key } of DIMENSIONS) {
    const assigned = assignedValuesFor(key)
    const enabled = new Set(dimensionOptions.value[key] || [])
    const validValues = assigned.filter((value) => enabled.has(value))
    dimensionValues[key] = validValues.length ? validValues : [UNLIMITED]
  }
}

function assignedValuesFor(key) {
  if (key === 'department') return [auth.user.value?.department].filter(Boolean)
  if (key === 'rank') return [auth.user.value?.rank].filter(Boolean)
  if (key === 'role') return [auth.user.value?.role].filter(Boolean)
  return (auth.user.value?.extra_attributes || [])
    .filter((attribute) => attribute.attr_key === key)
    .map((attribute) => attribute.attr_value)
}

function hasRestrictedValues(values) {
  return values.length > 0 && !values.includes(UNLIMITED)
}

function buildGroup(key, values) {
  const conditions = values
    .filter((value) => value !== UNLIMITED)
    .map((value) => `${key}:${value}`)
  return conditions.length === 1 ? `(${conditions[0]})` : `(${conditions.join(' OR ')})`
}

function handleDimensionChange(key, values) {
  dimensionValues[key] = values.includes(UNLIMITED)
    ? [UNLIMITED]
    : values.filter((value) => value !== UNLIMITED)
}

function handleFileChange(uploadFile) {
  if (uploadFile.raw.size > 20 * 1024 * 1024) {
    ElMessage.error('文件大小不能超过 20MB')
    uploadRef.value?.clearFiles()
    selectedFile.value = null
    return
  }
  selectedFile.value = uploadFile.raw
}

async function confirmPublicPolicy() {
  if (!isPublicPolicy.value) return true
  try {
    await ElMessageBox.confirm(
      '该文件无属性访问限制，任意登录用户均可解密',
      '无属性访问限制',
      {
        confirmButtonText: '继续上传',
        cancelButtonText: '取消',
        type: 'warning',
      },
    )
    return true
  } catch {
    return false
  }
}

async function submitUpload() {
  if (!selectedFile.value) {
    ElMessage.warning('请选择需要上传的文件')
    return
  }
  if (!(await confirmPublicPolicy())) return

  uploading.value = true
  try {
    await uploadFile(selectedFile.value, policyExpression.value)
    ElMessage.success('文件上传成功')
    selectedFile.value = null
    uploadRef.value?.clearFiles()
    await loadFiles()
  } finally {
    uploading.value = false
  }
}

async function loadFiles() {
  loadingFiles.value = true
  try {
    files.value = await listFiles()
  } finally {
    loadingFiles.value = false
  }
}

async function handleDownload(file) {
  downloadingId.value = file.id
  try {
    const response = await downloadFile(file.id)
    saveBlobResponse(response, file.file_name)
  } catch (error) {
    if (error.status === 403) {
      ElMessage.error(error.message || '您的属性不满足该文件访问策略，无法解密下载')
    }
  } finally {
    downloadingId.value = null
  }
}

function policyLabel(file) {
  return file.is_public ? '无属性访问限制' : file.access_policy
}
</script>

<template>
  <div class="n-page-stack">
    <PageHeader
      title="文件空间"
      caption="上传时绑定访问策略，下载时按属性实时校验。"
    >
      <el-button :icon="Refresh" :loading="loadingFiles" @click="loadFiles">
        刷新
      </el-button>
      <a class="n-btn n-btn-primary" href="#upload-panel">
        <el-icon><UploadFilled /></el-icon>
        <span>上传文件</span>
      </a>
    </PageHeader>

    <section class="n-stats-grid">
      <article class="n-stat-card">
        <span class="n-stat-icon"><el-icon><Document /></el-icon></span>
        <div class="n-stat-main">
          <span>文件记录</span>
          <div class="n-stat-value">
            <strong>{{ files.length }}</strong>
            <small>按策略实时判定</small>
          </div>
        </div>
      </article>
      <article class="n-stat-card">
        <span class="n-stat-icon is-green"><el-icon><UploadFilled /></el-icon></span>
        <div class="n-stat-main">
          <span>我的上传</span>
          <div class="n-stat-value">
            <strong>{{ myUploadCount }}</strong>
            <small>当前账号创建</small>
          </div>
        </div>
      </article>
      <article class="n-stat-card">
        <span class="n-stat-icon is-amber"><el-icon><Lock /></el-icon></span>
        <div class="n-stat-main">
          <span>策略保护</span>
          <div class="n-stat-value">
            <strong>{{ protectedFileCount }}</strong>
            <small>需属性匹配解密</small>
          </div>
        </div>
      </article>
    </section>

    <section class="n-files-layout">
      <article id="upload-panel" class="n-panel n-upload-card">
        <header class="n-panel-head">
          <div>
            <div class="n-panel-title">
              <h2>上传文件</h2>
              <span>ENCRYPT</span>
            </div>
            <p>选择文件并绑定访问策略，完成加密后上传</p>
          </div>
          <el-icon class="n-upload-mark"><UploadFilled /></el-icon>
        </header>

        <div class="n-upload-body">
          <div class="n-upload-form-grid">
            <div class="n-upload-file-side">
              <div class="n-step-title">
                <span>01</span>
                <div>
                  <strong>选择文件</strong>
                  <small>单个文件最大 20MB</small>
                </div>
              </div>
              <el-upload
                ref="uploadRef"
                drag
                :auto-upload="false"
                :show-file-list="false"
                :on-change="handleFileChange"
                class="n-file-dropzone"
              >
                <el-icon><UploadFilled /></el-icon>
                <strong>拖拽文件到此处</strong>
                <span>或点击选择本地文件</span>
              </el-upload>
              <div v-if="selectedFile" class="n-selected-file">
                <span>
                  <strong>{{ selectedFile.name }}</strong>
                  <small>{{ formatFileSize(selectedFile.size) }}</small>
                </span>
                <el-button text type="danger" @click="selectedFile = null">移除</el-button>
              </div>
            </div>

            <div class="n-upload-policy-side">
              <div class="n-step-title">
                <span>02</span>
                <div>
                  <strong>设置访问策略</strong>
                  <small>同维度多值 OR，不同维度 AND</small>
                </div>
              </div>
              <div class="n-policy-grid">
                <div v-for="dimension in DIMENSIONS" :key="dimension.key">
                  <label class="n-policy-label">{{ dimension.label }}</label>
                  <el-select
                    :model-value="dimensionValues[dimension.key]"
                    multiple
                    collapse-tags
                    collapse-tags-tooltip
                    class="full-width"
                    :placeholder="`${dimension.label}或无限制`"
                    @update:model-value="
                      (values) => handleDimensionChange(dimension.key, values)
                    "
                  >
                    <el-option label="无限制" :value="UNLIMITED" />
                    <el-option
                      v-for="value in dimensionOptions[dimension.key] || []"
                      :key="value"
                      :label="value"
                      :value="value"
                    />
                  </el-select>
                </div>
              </div>

              <el-alert
                v-if="isPublicPolicy"
                title="该文件无属性访问限制，任意登录用户均可解密"
                type="warning"
                :closable="false"
                show-icon
                class="n-policy-alert"
              />
              <div class="n-policy-preview">
                <span>POLICY EXPRESSION</span>
                <code>{{ policyExpression }}</code>
              </div>
              <el-button
                type="primary"
                class="n-upload-submit"
                :loading="uploading"
                :icon="UploadFilled"
                @click="submitUpload"
              >
                加密并上传
              </el-button>
              <p class="n-upload-note">
                文件将在服务端完成 AES-GCM 加密，访问策略随文件记录保存与校验。
              </p>
            </div>
          </div>
        </div>
      </article>

      <section class="n-panel n-file-panel">
        <header class="n-panel-head">
          <div>
            <div class="n-panel-title">
              <h2>文件列表</h2>
              <span>{{ filteredFiles.length }} FILES</span>
            </div>
            <p>仅满足文件访问策略的用户可以成功解密下载</p>
          </div>
          <div class="n-toolbar">
            <el-input
              v-model="keyword"
              :prefix-icon="Search"
              placeholder="搜索文件名、上传人或策略"
              clearable
              class="n-search"
            />
          </div>
        </header>

        <div class="n-tabs n-filter-tabs">
          <button
            v-for="filter in fileFilters"
            :key="filter.value"
            type="button"
            class="n-tab"
            :class="{ 'is-active': fileFilter === filter.value }"
            @click="fileFilter = filter.value"
          >
            {{ filter.label }}
          </button>
        </div>

        <div class="n-table-desktop">
          <div class="table-shell">
            <el-table
              v-loading="loadingFiles"
              :data="filteredFiles"
              row-key="id"
              class="data-table n-file-table"
              empty-text="暂无文件"
            >
              <el-table-column label="文件" min-width="260">
                <template #default="{ row }">
                  <div class="n-file-cell">
                    <span class="n-file-icon"><el-icon><Document /></el-icon></span>
                    <span class="n-file-meta">
                      <strong :title="row.file_name">{{ row.file_name }}</strong>
                      <span>{{ formatFileSize(row.file_size) }} · {{ formatDateTime(row.upload_time) }}</span>
                    </span>
                  </div>
                </template>
              </el-table-column>
              <el-table-column label="访问策略" min-width="230">
                <template #default="{ row }">
                  <div class="n-policy-cell">
                    <code
                      class="n-policy-code"
                      :class="{ 'is-public': row.is_public }"
                      :title="policyLabel(row)"
                    >
                      {{ policyLabel(row) }}
                    </code>
                    <span class="n-policy-type">
                      {{
                        row.is_public
                          ? 'PUBLIC'
                          : `${policyLabel(row).split(' AND ').length} CONDITIONS`
                      }}
                    </span>
                  </div>
                </template>
              </el-table-column>
              <el-table-column label="上传者" width="125">
                <template #default="{ row }">
                  <div class="n-owner-cell">
                    <span class="n-mini-avatar">
                      {{ row.uploader_username?.slice(0, 1).toUpperCase() }}
                    </span>
                    <span>{{ row.uploader_username }}</span>
                  </div>
                </template>
              </el-table-column>
              <el-table-column label="状态" width="112">
                <template #default="{ row }">
                  <span
                    class="n-status"
                    :class="row.is_public ? 'is-success' : 'is-warning'"
                  >
                    {{ row.is_public ? '可访问' : '需策略校验' }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column label="操作" width="86" align="right" fixed="right">
                <template #default="{ row }">
                  <el-button
                    type="primary"
                    text
                    :loading="downloadingId === row.id"
                    :icon="Download"
                    aria-label="下载文件"
                    @click="handleDownload(row)"
                  >
                    下载
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </div>

        <div class="n-file-mobile-list">
          <EncryptedFileCard
            v-for="file in filteredFiles"
            :key="file.id"
            :file="file"
            :downloading="downloadingId === file.id"
            @download="handleDownload"
          />
          <div v-if="!loadingFiles && !filteredFiles.length" class="n-empty">
            <div>
              <strong>暂无文件</strong>
              <span>上传文件或调整筛选条件后再试</span>
            </div>
          </div>
        </div>

        <footer class="n-table-footer">
          <span>显示 {{ filteredFiles.length }} / {{ files.length }} 个文件</span>
          <span>下载时会再次校验属性与策略</span>
        </footer>
      </section>
    </section>
  </div>
</template>
