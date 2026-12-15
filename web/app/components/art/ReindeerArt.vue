<script setup lang="ts">
defineProps<{ label?: string }>()
</script>

<template>
  <SvgArt :label="label" view-box="0 0 64 56" data-art="reindeer">
    <path d="M14 28 L12 50 M22 30 L22 50 M42 30 L42 50 M50 28 L52 50" fill="none" class="stroke-ink" stroke-width="4" stroke-linecap="round" />
    <ellipse cx="32" cy="28" rx="21" ry="11" class="fill-accent stroke-ink" stroke-width="2" />
    <path d="M48 24 L56 12" fill="none" class="stroke-ink" stroke-width="6" stroke-linecap="round" />
    <circle cx="56" cy="11" r="7" class="fill-accent stroke-ink" stroke-width="2" />
    <path d="M52 6 L48 -2 M52 6 L44 4 M58 5 L62 -3 M58 5 L66 3" fill="none" class="stroke-ink" stroke-width="2.5" stroke-linecap="round" />
    <circle cx="62.5" cy="13" r="2.8" class="fill-danger stroke-ink" stroke-width="1" />
    <circle cx="55" cy="9.5" r="1.2" class="fill-ink" />
    <path d="M11 24 Q6 22 8 17" fill="none" class="stroke-ink" stroke-width="3" stroke-linecap="round" />
  </SvgArt>
</template>
