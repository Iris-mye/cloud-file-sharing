<script setup>
import { Download, Document } from '@element-plus/icons-vue'
import { computed } from 'vue'

import { formatDateTime, formatFileSize } from '@/utils/format'

const props = defineProps({
  file: {
    type: Object,
    required: true,
  },
  downloading: Boolean,
})

defineEmits(['download'])

const policyLabel = computed(
  () => props.file.display_policy
    || props.file.access_policy
    || (props.file.is_public ? '无属性访问限制' : '策略保护'),
)
</script>

<template>
  <article class="n-file-card">
    <span class="n-file-icon">
      <el-icon><Document /></el-icon>
    </span>
    <div class="n-file-card-body">
      <h3 :title="file.file_name">{{ file.file_name }}</h3>
      <p class="n-file-card-policy" :title="policyLabel">
        {{ policyLabel }}
      </p>
      <div class="n-file-card-meta">
        <span>{{ formatDateTime(file.upload_time) }}</span>
        <span>{{ file.uploader_username }}</span>
        <span>{{ formatFileSize(file.file_size) }}</span>
        <span>#{{ file.id }}</span>
      </div>
    </div>
    <el-button
      type="primary"
      text
      :loading="downloading"
      :icon="Download"
      aria-label="下载文件"
      @click="$emit('download', file)"
    >
      下载
    </el-button>
  </article>
</template>
