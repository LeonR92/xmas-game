<script setup lang="ts">
defineProps<{ label?: string }>()
</script>

<template>
  <SvgArt :label="label" view-box="0 0 80 104" data-art="tree">
    <rect x="35" y="86" width="10" height="14" class="fill-primary-600 stroke-ink" stroke-width="2" />
    <path d="M40 24 L12 56 H28 L6 82 H74 L52 56 H68 Z" class="fill-success stroke-ink" stroke-width="2.5" stroke-linejoin="round" />
    <path d="M40 4 L43.5 13 L53 13.5 L45.5 19.5 L48 29 L40 23.5 L32 29 L34.5 19.5 L27 13.5 L36.5 13 Z" class="fill-secondary stroke-ink" stroke-width="1.8" stroke-linejoin="round" />
    <circle cx="30" cy="62" r="3" class="fill-danger" />
    <circle cx="48" cy="48" r="3" class="fill-secondary" />
    <circle cx="40" cy="72" r="3" class="fill-accent" />
    <circle cx="22" cy="76" r="3" class="fill-secondary" />
    <circle cx="58" cy="74" r="3" class="fill-danger" />
  </SvgArt>
</template>
