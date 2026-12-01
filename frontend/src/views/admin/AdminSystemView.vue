<script setup>
import {
  CirclePlus,
  CopyDocument,
  Delete,
  Refresh,
  View,
} from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { computed, onMounted, reactive, ref } from 'vue'

import PageHeader from '@/components/PageHeader.vue'
import {
  createSystemAttribute,
  deleteSystemAttribute,
  getMasterKey,
  getSystemInfo,
  listSystemAttributes,
  updateSystemAttributeStatus,
} from '@/api/system'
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
const addForm = reactive({
  attribute_type: 'department',
  attribute_value: '',
})
const typeLabels = {
  department: '部门',
  rank: '职级',
  role: '角色',
  proj: '项目标签',
  secret: '保密等级',
}
const groupedAttributes = computed(() =>
  Object.keys(typeLabels).map((type) => ({
    type,
    label: typeLabels[type],
    rows: attributes.value.filter((item) => item.attribute_type === type),
  })),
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

async function addAttribute() {
  const value = addForm.attribute_value.trim()
  if (!value) {
    ElMessage.warning('请输入属性值')
    return
  }
  saving.value = true
  try {
    const record = await createSystemAttribute({
      attribute_type: addForm.attribute_type,
      attribute_value: value,
    })
    attributes.value.push(record)
    addForm.attribute_value = ''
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
  <div class="page-stack">
    <PageHeader title="系统初始化" caption="查看全局 CP-ABE 密钥与维护属性字典">
      <el-button :icon="Refresh" :loading="loading" @click="loadSystemPage">刷新</el-button>
    </PageHeader>

    <div v-loading="loading" class="system-layout">
      <section class="surface-panel key-info-panel">
        <header class="panel-heading">
          <div>
            <span class="panel-kicker">SYSTEM AUTHORITY</span>
            <h2>系统密钥</h2>
          </div>
          <el-tag type="success" effect="plain">已初始化</el-tag>
        </header>

        <div class="key-field">
          <div class="key-field-heading">
            <span>系统公钥 PK</span>
            <el-button text :icon="CopyDocument" @click="copyPublicKey">复制</el-button>
          </div>
          <pre>{{ systemInfo?.public_key }}</pre>
        </div>

        <div class="key-field">
          <div class="key-field-heading">
            <span>主密钥 MSK</span>
            <el-button
              text
              type="warning"
              :icon="View"
              :loading="masterKeyLoading"
              @click="revealMasterKey"
            >
              查看
            </el-button>
          </div>
          <code class="masked-key">{{ systemInfo?.master_key_masked }}</code>
        </div>

        <dl class="system-metadata">
          <div>
            <dt>初始化时间</dt>
            <dd>{{ formatDateTime(systemInfo?.initialized_at) }}</dd>
          </div>
          <div>
            <dt>配对曲线</dt>
            <dd>{{ systemInfo?.pairing_group }}</dd>
          </div>
        </dl>
      </section>

      <section class="surface-panel attribute-config-panel">
        <header class="panel-heading">
          <div>
            <span class="panel-kicker">ATTRIBUTE DICTIONARY</span>
            <h2>属性集合配置</h2>
          </div>
        </header>

        <div class="attribute-add-row">
          <el-select v-model="addForm.attribute_type" class="attribute-type-select">
            <el-option label="部门" value="department" />
            <el-option label="职级" value="rank" />
            <el-option label="角色" value="role" />
            <el-option label="项目标签" value="proj" />
            <el-option label="保密等级" value="secret" />
          </el-select>
          <el-input
            v-model="addForm.attribute_value"
            placeholder="输入属性值"
            @keyup.enter="addAttribute"
          />
          <el-button type="primary" :icon="CirclePlus" :loading="saving" @click="addAttribute">
            添加
          </el-button>
        </div>

        <div class="attribute-groups">
          <div v-for="group in groupedAttributes" :key="group.type" class="attribute-group">
            <h3>{{ group.label }} <span>{{ group.rows.length }}</span></h3>
            <div class="dictionary-items">
              <div
                v-for="record in group.rows"
                :key="record.id"
                class="dictionary-item"
                :class="{ disabled: !record.is_enabled }"
              >
                <span>{{ record.attribute_value }}</span>
                <el-switch
                  :model-value="record.is_enabled"
                  size="small"
                  @change="toggleAttribute(record)"
                />
                <el-button
                  text
                  type="danger"
                  :icon="Delete"
                  title="删除属性"
                  aria-label="删除属性"
                  @click="removeAttribute(record)"
                />
              </div>
            </div>
          </div>
        </div>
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
      <pre class="revealed-master-key">{{ revealedMasterKey }}</pre>
      <template #footer>
        <el-button type="danger" @click="masterKeyDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>
