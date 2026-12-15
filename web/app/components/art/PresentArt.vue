<script setup lang="ts">
defineProps<{ label?: string }>()
</script>

<template>
  <SvgArt :label="label" view-box="0 0 48 48" data-art="present">
    <rect x="6" y="20" width="36" height="24" rx="3" class="fill-danger stroke-ink" stroke-width="2.5" />
    <rect x="4" y="14" width="40" height="9" rx="3" class="fill-danger stroke-ink" stroke-width="2.5" />
    <rect x="21" y="14" width="6" height="30" class="fill-secondary stroke-ink" stroke-width="1.5" />
    <path d="M24 14 C14 2 6 8 14 13 C18 15 24 14 24 14 Z M24 14 C34 2 42 8 34 13 C30 15 24 14 24 14 Z" class="fill-secondary stroke-ink" stroke-width="2" stroke-linejoin="round" />
  </SvgArt>
</template>
