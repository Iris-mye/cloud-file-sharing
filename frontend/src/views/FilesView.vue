<script setup>
import { Download, Search, UploadFilled } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, onMounted, reactive, ref } from 'vue'

import EncryptedFileCard from '@/components/EncryptedFileCard.vue'
import PageHeader from '@/components/PageHeader.vue'
import { downloadFile, listFiles, uploadFile } from '@/api/files'
import { useAttributeDictionary } from '@/stores/attributes'
import { useAuth } from '@/stores/auth'
import { formatFileSize, saveBlobResponse } from '@/utils/format'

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
const dimensionValues = reactive(
  Object.fromEntries(DIMENSIONS.map((dimension) => [dimension.key, []])),
)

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
const filteredFiles = computed(() => {
  const query = keyword.value.trim().toLowerCase()
  if (!query) return files.value
  return files.value.filter((file) =>
    [file.file_name, file.access_policy, file.uploader_username]
      .some((value) => String(value || '').toLowerCase().includes(query)),
  )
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
  <div class="page-stack">
    <PageHeader title="文件空间" caption="查看全部文件并按属性策略安全下载">
      <el-button :icon="Download" :loading="loadingFiles" @click="loadFiles">
        刷新
      </el-button>
    </PageHeader>

    <section class="upload-panel">
      <div class="upload-column">
        <div class="section-heading">
          <span class="section-number">01</span>
          <div>
            <h2>选择文件</h2>
            <p>单个文件最大 20MB</p>
          </div>
        </div>
        <el-upload
          ref="uploadRef"
          drag
          :auto-upload="false"
          :show-file-list="false"
          :on-change="handleFileChange"
          class="file-dropzone"
        >
          <el-icon class="upload-icon"><UploadFilled /></el-icon>
          <div class="drop-title">拖拽文件到此处，或点击选择</div>
          <div class="drop-hint">文件将在服务端完成 AES-GCM 加密</div>
        </el-upload>
        <div v-if="selectedFile" class="selected-file">
          <div>
            <strong>{{ selectedFile.name }}</strong>
            <span>{{ formatFileSize(selectedFile.size) }}</span>
          </div>
          <el-button text type="danger" @click="selectedFile = null">移除</el-button>
        </div>
      </div>

      <div class="policy-column">
        <div class="section-heading">
          <span class="section-number">02</span>
          <div>
            <h2>访问策略</h2>
            <p>维度内多值 OR，维度之间固定 AND</p>
          </div>
        </div>

        <div class="policy-dimensions">
          <div v-for="dimension in DIMENSIONS" :key="dimension.key">
            <label class="policy-field-label">{{ dimension.label }}</label>
            <el-select
              :model-value="dimensionValues[dimension.key]"
              multiple
              collapse-tags
              collapse-tags-tooltip
              class="full-width"
              :placeholder="`选择${dimension.label}或无限制`"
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
          class="policy-alert"
        />
        <code class="policy-preview">{{ policyExpression }}</code>
        <el-button
          type="primary"
          size="large"
          class="upload-submit"
          :loading="uploading"
          :icon="UploadFilled"
          @click="submitUpload"
        >
          加密并上传
        </el-button>
      </div>
    </section>

    <section class="files-section">
      <div class="section-bar">
        <h2>全部文件</h2>
        <div class="files-toolbar">
          <el-input
            v-model="keyword"
            :prefix-icon="Search"
            placeholder="搜索文件名、上传人或策略"
            clearable
            class="file-search"
          />
          <span>{{ filteredFiles.length }} 个文件</span>
        </div>
      </div>
      <div v-loading="loadingFiles" class="file-grid">
        <EncryptedFileCard
          v-for="file in filteredFiles"
          :key="file.id"
          :file="{ ...file, display_policy: policyLabel(file) }"
          :downloading="downloadingId === file.id"
          @download="handleDownload"
        />
        <el-empty v-if="!loadingFiles && !filteredFiles.length" description="暂无文件" />
      </div>
    </section>
  </div>
</template>
