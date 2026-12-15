<script setup lang="ts">
/** An inline SVG that is either named (informative) or hidden from screen readers (decorative). */
defineProps<{ label?: string; viewBox?: string }>()
</script>

<template>
  <svg
    xmlns="http://www.w3.org/2000/svg"
    :viewBox="viewBox ?? '0 0 64 64'"
    :role="label ? 'img' : undefined"
    :aria-label="label || undefined"
    :aria-hidden="label ? undefined : 'true'"
    :focusable="label ? undefined : 'false'"
  >
    <slot />
  </svg>
</template>
