<script setup>
import { Download, Document } from '@element-plus/icons-vue'

import { formatDateTime } from '@/utils/format'

defineProps({
  file: {
    type: Object,
    required: true,
  },
  downloading: Boolean,
})

defineEmits(['download'])
</script>

<template>
  <article class="file-card">
    <div class="file-icon">
      <el-icon><Document /></el-icon>
    </div>
    <div class="file-card-body">
      <h3 :title="file.file_name">{{ file.file_name }}</h3>
      <p class="policy-line" :title="file.display_policy">
        {{ file.display_policy }}
      </p>
      <div class="file-meta">
        <span>{{ formatDateTime(file.upload_time) }}</span>
        <span>{{ file.uploader_username }}</span>
        <span>#{{ file.id }}</span>
      </div>
    </div>
    <el-button
      type="primary"
      plain
      :loading="downloading"
      :icon="Download"
      @click="$emit('download', file)"
    >
      下载
    </el-button>
  </article>
</template>
