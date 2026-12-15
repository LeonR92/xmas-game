<script setup lang="ts">
defineProps<{ spinning?: boolean; label?: string }>()
</script>

<template>
  <SvgArt :label="label" view-box="0 0 240 150" data-art="cassette">
    <rect x="4" y="6" width="232" height="138" rx="14" class="fill-surface stroke-secondary" stroke-width="4" />
    <rect x="22" y="18" width="196" height="46" rx="8" class="fill-primary-600 stroke-ink" stroke-width="2" />
    <path d="M34 34 H150 M34 46 H110" class="stroke-ink" stroke-width="3" stroke-linecap="round" />
    <circle cx="190" cy="41" r="10" class="fill-secondary stroke-ink" stroke-width="2" />
    <rect x="42" y="76" width="156" height="46" rx="23" class="fill-surface-raised stroke-ink" stroke-width="2.5" />
    <g v-for="x in [80, 160]" :key="x">
      <g :class="spinning ? 'animate-reel [transform-box:fill-box] origin-center' : ''">
        <circle :cx="x" cy="99" r="15" class="fill-ink" />
        <circle :cx="x" cy="99" r="5" class="fill-surface" />
        <path :d="`M${x} 86 V92 M${x} 106 V112 M${x - 13} 99 H${x - 7} M${x + 7} 99 H${x + 13}`" class="stroke-surface" stroke-width="3" stroke-linecap="round" />
      </g>
    </g>
    <path d="M60 136 L74 126 H166 L180 136" fill="none" class="stroke-ink" stroke-width="2" />
  </SvgArt>
</template>
