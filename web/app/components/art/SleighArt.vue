<script setup lang="ts">
defineProps<{ label?: string }>()
</script>

<template>
  <SvgArt :label="label" view-box="0 0 72 44" data-art="sleigh">
    <path d="M6 37 Q12 41 24 41 L56 41 Q66 41 68 31" fill="none" class="stroke-ink" stroke-width="3.5" stroke-linecap="round" />
    <path d="M22 41 L22 30 M50 41 L50 30" class="stroke-ink" stroke-width="3" stroke-linecap="round" />
    <path d="M10 12 L60 12 Q62 28 52 31 L20 31 Q8 29 10 12 Z" class="fill-secondary stroke-ink" stroke-width="2" stroke-linejoin="round" />
    <path d="M10 12 Q3 11 5 3" fill="none" class="stroke-ink" stroke-width="3" stroke-linecap="round" />
    <rect x="26" y="4" width="14" height="10" rx="2" class="fill-danger stroke-ink" stroke-width="1.5" />
    <path d="M33 4 V14 M26 9 H40" class="stroke-ink" stroke-width="1.5" />
    <circle cx="48" cy="9" r="5" class="fill-accent stroke-ink" stroke-width="1.5" />
    <circle cx="66" cy="20" r="3" class="fill-secondary stroke-ink" stroke-width="1.5" />
  </SvgArt>
</template>
