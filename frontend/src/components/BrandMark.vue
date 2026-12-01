<script setup>
import { Lock } from '@element-plus/icons-vue'

defineProps({
  compact: Boolean,
})
</script>

<template>
  <div class="brand-mark" :class="{ compact }">
    <div class="brand-symbol">
      <el-icon><Lock /></el-icon>
    </div>
    <div v-if="!compact" class="brand-copy">
      <strong>密享云</strong>
      <span>CP-ABE × AES</span>
    </div>
  </div>
</template>
