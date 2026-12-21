<script setup>
defineProps({
  title: {
    type: String,
    required: true,
  },
  caption: {
    type: String,
    default: '',
  },
  eyebrow: {
    type: String,
    default: '',
  },
})
</script>

<template>
  <header class="n-page-header">
    <div class="n-page-title">
      <span v-if="eyebrow" class="n-page-eyebrow">{{ eyebrow }}</span>
      <h1>{{ title }}</h1>
      <p v-if="caption">{{ caption }}</p>
    </div>
    <div class="n-page-actions">
      <slot />
    </div>
  </header>
</template>
