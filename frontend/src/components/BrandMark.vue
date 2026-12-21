<script setup>
import { Lock } from '@element-plus/icons-vue'

defineProps({
  compact: Boolean,
})
</script>

<template>
  <div class="n-brand" :class="{ compact }">
    <span class="n-brand-symbol">
      <el-icon><Lock /></el-icon>
    </span>
    <div v-if="!compact" class="n-brand-copy">
      <strong>密享云</strong>
      <small>SECURE FILE SHARING</small>
    </div>
  </div>
</template>
