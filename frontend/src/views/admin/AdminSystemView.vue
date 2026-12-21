<script setup>
import {
  CirclePlus,
  Collection,
  CopyDocument,
  Delete,
  Lock,
  Notebook,
  Refresh,
  Search,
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
const keyword = ref('')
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
const filteredAttributes = computed(() => {
  const query = keyword.value.trim().toLowerCase()
  if (!query) return attributes.value
  return attributes.value.filter((record) =>
    [typeLabels[record.attribute_type], record.attribute_type, record.attribute_value]
      .some((value) => String(value || '').toLowerCase().includes(query)),
  )
})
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
  <div class="n-page-stack">
    <PageHeader
      eyebrow="Administration"
      title="系统初始化"
      caption="维护 CP-ABE 主密钥、系统信息与全局属性字典。"
    >
      <el-button :icon="Refresh" :loading="loading" @click="loadSystemPage">刷新</el-button>
    </PageHeader>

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
                查看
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

      <section class="n-panel">
        <header class="n-panel-head">
          <div>
            <div class="n-panel-title">
              <h2>系统概览</h2>
              <span>RUNTIME</span>
            </div>
            <p>当前部署与属性字典运行状态</p>
          </div>
          <el-icon class="n-panel-mark"><Notebook /></el-icon>
        </header>

        <div class="n-kv-list">
          <div class="n-kv-row">
            <span>初始化状态</span>
            <strong class="is-success">READY</strong>
          </div>
          <div class="n-kv-row">
            <span>初始化时间</span>
            <strong>{{ formatDateTime(systemInfo?.initialized_at) }}</strong>
          </div>
          <div class="n-kv-row">
            <span>配对曲线</span>
            <strong>{{ systemInfo?.pairing_group || '—' }}</strong>
          </div>
          <div class="n-kv-row">
            <span>属性定义</span>
            <strong>{{ groupedAttributes.length }} 个维度 / {{ attributes.length }} 个值</strong>
          </div>
          <div class="n-kv-row">
            <span>启用属性</span>
            <strong>{{ activeAttributeCount }} 个可用选项</strong>
          </div>
          <div class="n-kv-row">
            <span>敏感操作</span>
            <strong>写入全局审计</strong>
          </div>
        </div>
      </section>
    </div>

    <section class="n-panel">
      <header class="n-panel-head">
        <div>
          <div class="n-panel-title">
            <h2>系统属性字典</h2>
            <span>{{ filteredAttributes.length }} DEFINITIONS</span>
          </div>
          <p>定义用户属性维度与可选值，变更后参与策略匹配</p>
        </div>
        <div class="n-toolbar">
          <el-input
            v-model="keyword"
            :prefix-icon="Search"
            placeholder="搜索属性类型或值"
            clearable
            class="n-search"
          />
        </div>
      </header>

      <div class="n-attribute-form">
        <el-select v-model="addForm.attribute_type" class="n-attribute-type">
          <el-option label="部门" value="department" />
          <el-option label="职级" value="rank" />
          <el-option label="角色" value="role" />
          <el-option label="项目标签" value="proj" />
          <el-option label="保密等级" value="secret" />
        </el-select>
        <el-input
          v-model="addForm.attribute_value"
          placeholder="输入新的属性值"
          @keyup.enter="addAttribute"
        />
        <el-button type="primary" :icon="CirclePlus" :loading="saving" @click="addAttribute">
          添加属性
        </el-button>
      </div>

      <div class="n-table-desktop">
        <el-table
          v-loading="loading"
          :data="filteredAttributes"
          row-key="id"
          class="data-table n-admin-table n-system-attribute-table"
          empty-text="暂无系统属性"
        >
          <el-table-column label="属性类型" width="150">
            <template #default="{ row }">
              <span class="n-attribute-type-tag">{{ typeLabels[row.attribute_type] }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="attribute_type" label="属性键" width="140" />
          <el-table-column prop="attribute_value" label="属性值" min-width="180" />
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <span
                class="n-status"
                :class="row.is_enabled ? 'is-success' : 'is-danger'"
              >
                {{ row.is_enabled ? '已启用' : '已禁用' }}
              </span>
            </template>
          </el-table-column>
          <el-table-column label="启用" width="72" align="center">
            <template #default="{ row }">
              <el-switch
                :model-value="row.is_enabled"
                size="small"
                @change="toggleAttribute(row)"
              />
            </template>
          </el-table-column>
          <el-table-column label="操作" width="78" align="center">
            <template #default="{ row }">
              <el-button
                text
                type="danger"
                :icon="Delete"
                aria-label="删除属性"
                @click="removeAttribute(row)"
              />
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="n-admin-mobile-list">
        <article
          v-for="record in filteredAttributes"
          :key="record.id"
          class="n-admin-mobile-card"
        >
          <div class="n-admin-mobile-head">
            <div>
              <strong>{{ record.attribute_value }}</strong>
              <span>{{ typeLabels[record.attribute_type] }} · {{ record.attribute_type }}</span>
            </div>
            <span
              class="n-status"
              :class="record.is_enabled ? 'is-success' : 'is-danger'"
            >
              {{ record.is_enabled ? '已启用' : '已禁用' }}
            </span>
          </div>
          <div class="n-admin-mobile-actions">
            <el-switch
              :model-value="record.is_enabled"
              @change="toggleAttribute(record)"
            />
            <el-button
              text
              type="danger"
              :icon="Delete"
              @click="removeAttribute(record)"
            >
              删除
            </el-button>
          </div>
        </article>
      </div>

      <footer class="n-table-footer">
        <span>共 {{ attributes.length }} 个系统属性值</span>
        <span>{{ activeAttributeCount }} 个已启用</span>
      </footer>
    </section>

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
