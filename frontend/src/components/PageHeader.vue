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
})
</script>

<template>
  <header class="page-header">
    <div>
      <h1>{{ title }}</h1>
      <p v-if="caption">{{ caption }}</p>
    </div>
    <div class="page-actions">
      <slot />
    </div>
  </header>
</template>
