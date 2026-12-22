<script setup>
import {
  Check,
  Close,
  CopyDocument,
  Lock,
  Plus,
  Refresh,
  View,
} from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, nextTick, onMounted, ref } from 'vue'

import PageHeader from '@/components/PageHeader.vue'
import {
  createSystemAttribute,
  deleteSystemAttribute,
  getMasterKey,
  getSystemInfo,
  listSystemAttributes,
  updateSystemAttributeStatus,
} from '@/api/system'
import { ATTRIBUTE_TYPE_LABELS } from '@/constants/attributes'
import { useAttributeDictionary } from '@/stores/attributes'
import { formatDateTime } from '@/utils/format'

const attributeDictionary = useAttributeDictionary()
const systemInfo = ref(null)
const attributes = ref([])
const loading = ref(false)
const saving = ref(false)
const masterKeyLoading = ref(false)
const masterKeyDialogVisible = ref(false)
const revealedMasterKey = ref('')
const editingType = ref('')
const draftAttributeValue = ref('')
const addInputRef = ref(null)
const typeLabels = ATTRIBUTE_TYPE_LABELS
const groupedAttributes = computed(() =>
  Object.keys(typeLabels).map((type) => ({
    type,
    label: typeLabels[type],
    rows: attributes.value.filter((item) => item.attribute_type === type),
  })),
)
const activeAttributeCount = computed(
  () => attributes.value.filter((record) => record.is_enabled).length,
)

async function loadSystemPage() {
  loading.value = true
  try {
    const [info, dictionary] = await Promise.all([
      getSystemInfo(),
      listSystemAttributes(),
    ])
    systemInfo.value = info
    attributes.value = dictionary
  } finally {
    loading.value = false
  }
}

function startAdd(type) {
  editingType.value = type
  draftAttributeValue.value = ''
  nextTick(() => {
    addInputRef.value?.focus()
  })
}

function setAddInput(element) {
  addInputRef.value = element
}

function cancelAdd() {
  editingType.value = ''
  draftAttributeValue.value = ''
}

async function addAttribute(type) {
  const value = draftAttributeValue.value.trim()
  if (!value) {
    ElMessage.warning('请输入属性值')
    return
  }

  saving.value = true
  try {
    const record = await createSystemAttribute({
      attribute_type: type,
      attribute_value: value,
    })
    attributes.value.push(record)
    cancelAdd()
    await attributeDictionary.notifyAttributeDictionaryChanged()
    ElMessage.success('属性选项已添加')
  } finally {
    saving.value = false
  }
}

async function toggleAttribute(record) {
  const updated = await updateSystemAttributeStatus(record.id, !record.is_enabled)
  Object.assign(record, updated)
  await attributeDictionary.notifyAttributeDictionaryChanged()
}

async function removeAttribute(record) {
  try {
    await ElMessageBox.confirm(
      `确定删除属性选项“${record.attribute_value}”？历史文件策略不会被修改。`,
      '删除属性选项',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning',
      },
    )
  } catch {
    return
  }
  await deleteSystemAttribute(record.id)
  attributes.value = attributes.value.filter((item) => item.id !== record.id)
  await attributeDictionary.notifyAttributeDictionaryChanged()
  ElMessage.success('属性选项已删除')
}

async function copyPublicKey() {
  if (!systemInfo.value?.public_key) return
  await navigator.clipboard.writeText(systemInfo.value.public_key)
  ElMessage.success('公钥已复制')
}

async function revealMasterKey() {
  try {
    await ElMessageBox.confirm(
      'MSK 是系统根密钥，泄露会导致全部加密文件失密。禁止复制外传，且系统不提供复制功能。',
      '高危操作警告',
      {
        confirmButtonText: '确认查看',
        cancelButtonText: '取消',
        type: 'error',
      },
    )
  } catch {
    return
  }

  masterKeyLoading.value = true
  try {
    const response = await getMasterKey()
    revealedMasterKey.value = response.master_key
    masterKeyDialogVisible.value = true
  } finally {
    masterKeyLoading.value = false
  }
}

onMounted(loadSystemPage)
</script>

<template>
  <div class="n-page-stack">
    <PageHeader
      title="系统初始化"
      caption="维护 CP-ABE 主密钥、系统信息与全局属性字典。"
    >
      <el-button :icon="Refresh" :loading="loading" @click="loadSystemPage">刷新</el-button>
    </PageHeader>

    <section class="n-callout is-success">
      <span class="n-callout-icon">OK</span>
      <div class="n-callout-copy">
        <strong>系统已完成初始化</strong>
        <p>CP-ABE 主密钥、系统公钥和属性字典均已就绪，可继续维护属性定义与访问策略。</p>
        <div class="n-info-pills">
          <span class="n-info-pill">READY</span>
          <span class="n-info-pill">CP-ABE</span>
          <span class="n-info-pill">AES-256-GCM</span>
        </div>
      </div>
    </section>

    <div v-loading="loading" class="n-admin-grid">
      <section class="n-panel">
        <header class="n-panel-head">
          <div>
            <div class="n-panel-title">
              <h2>主密钥</h2>
              <span>SENSITIVE</span>
            </div>
            <p>仅管理员可见，敏感内容不会复制或外传</p>
          </div>
          <span class="n-status is-success">已初始化</span>
        </header>

        <div class="n-key-body">
          <div class="n-callout">
            <span class="n-callout-icon"><el-icon><Lock /></el-icon></span>
            <div>
              <strong>CP-ABE 系统权限根</strong>
              <p>主密钥用于系统级密钥操作。查看前需要二次确认，页面不提供主密钥复制操作。</p>
            </div>
          </div>

          <div class="n-key-section">
            <div class="n-key-head">
              <span>系统公钥 PK</span>
              <el-button text :icon="CopyDocument" @click="copyPublicKey">复制公钥</el-button>
            </div>
            <pre class="n-key-value">{{ systemInfo?.public_key || '—' }}</pre>
          </div>

          <div class="n-key-section">
            <div class="n-key-head">
              <span>主密钥 MSK</span>
              <el-button
                text
                type="warning"
                :icon="View"
                :loading="masterKeyLoading"
                @click="revealMasterKey"
              >
                显示密钥
              </el-button>
            </div>
            <code class="n-masked-key">{{ systemInfo?.master_key_masked || '—' }}</code>
          </div>

          <div class="n-info-grid">
            <div class="n-info-box">
              <span>初始化时间</span>
              <strong>{{ formatDateTime(systemInfo?.initialized_at) }}</strong>
            </div>
            <div class="n-info-box">
              <span>密钥安全策略</span>
              <strong>仅管理员查看</strong>
            </div>
          </div>
        </div>
      </section>

      <section class="n-panel n-attribute-panel">
        <header class="n-panel-head">
          <div>
            <div class="n-panel-title">
              <h2>系统属性字典</h2>
              <span>{{ attributes.length }} TAGS</span>
            </div>
            <p>定义用户属性维度与可选值，变更后参与策略匹配</p>
          </div>
        </header>

        <div class="n-attribute-groups">
          <section
            v-for="group in groupedAttributes"
            :key="group.type"
            class="n-attribute-group"
          >
            <header class="n-attribute-group-head">
              <div class="n-attribute-group-title">
                <span class="n-attribute-type-tag">{{ group.label }}</span>
                <code>{{ group.type }}</code>
              </div>
              <span class="n-attribute-group-count">{{ group.rows.length }} 项</span>
            </header>
            <div class="n-attribute-tag-list">
              <div
                v-for="record in group.rows"
                :key="record.id"
                class="n-attribute-chip"
                :class="{ 'is-disabled': !record.is_enabled }"
              >
                <button
                  type="button"
                  class="n-attribute-chip-toggle"
                  :title="record.is_enabled ? '禁用该属性' : '启用该属性'"
                  :aria-label="`${record.is_enabled ? '禁用' : '启用'}属性 ${record.attribute_value}`"
                  @click="toggleAttribute(record)"
                >
                  <span class="n-attribute-chip-dot" aria-hidden="true"></span>
                  <span>{{ record.attribute_value }}</span>
                </button>
                <button
                  type="button"
                  class="n-attribute-chip-remove"
                  title="删除属性"
                  aria-label="删除属性"
                  @click="removeAttribute(record)"
                >
                  <el-icon><Close /></el-icon>
                </button>
              </div>

              <div
                v-if="editingType === group.type"
                class="n-attribute-chip is-editing"
              >
                <input
                  :ref="setAddInput"
                  v-model="draftAttributeValue"
                  class="n-attribute-inline-input"
                  :placeholder="`添加${group.label}`"
                  :disabled="saving"
                  @keyup.enter="addAttribute(group.type)"
                  @keyup.esc="cancelAdd"
                />
                <button
                  type="button"
                  class="n-attribute-chip-confirm"
                  title="确认添加"
                  aria-label="确认添加"
                  :disabled="saving"
                  @click="addAttribute(group.type)"
                >
                  <el-icon><Check /></el-icon>
                </button>
                <button
                  type="button"
                  class="n-attribute-chip-remove"
                  title="取消"
                  aria-label="取消"
                  @click="cancelAdd"
                >
                  <el-icon><Close /></el-icon>
                </button>
              </div>

              <button
                v-else
                type="button"
                class="n-attribute-add-chip"
                :aria-label="`添加${group.label}`"
                @click="startAdd(group.type)"
              >
                <el-icon><Plus /></el-icon>
                <span>添加</span>
              </button>
            </div>
          </section>
        </div>

        <footer class="n-table-footer n-attribute-footer">
          <span>共 {{ attributes.length }} 个属性值</span>
          <span>{{ activeAttributeCount }} 个已启用</span>
        </footer>
      </section>
    </div>

    <el-dialog
      v-model="masterKeyDialogVisible"
      title="系统主密钥 MSK"
      width="min(760px, 92vw)"
      destroy-on-close
    >
      <el-alert
        title="禁止复制、截图或外传。关闭窗口后应限制访问现场。"
        type="error"
        :closable="false"
        show-icon
      />
      <pre class="n-revealed-key">{{ revealedMasterKey }}</pre>
      <template #footer>
        <el-button type="danger" @click="masterKeyDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>
