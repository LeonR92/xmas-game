<script setup lang="ts">
const props = defineProps<{ value: number; label?: string }>()

const PIPS: Record<number, Array<[number, number]>> = {
  1: [[20, 20]],
  2: [[11, 11], [29, 29]],
  3: [[11, 11], [20, 20], [29, 29]],
  4: [[11, 11], [29, 11], [11, 29], [29, 29]],
  5: [[11, 11], [29, 11], [20, 20], [11, 29], [29, 29]],
  6: [[11, 10], [29, 10], [11, 20], [29, 20], [11, 30], [29, 30]],
}
const pips = computed(() => PIPS[props.value] ?? [])
</script>

<template>
  <SvgArt :label="label" view-box="0 0 40 40" data-art="dice">
    <rect x="2" y="2" width="36" height="36" rx="8" class="fill-ink stroke-secondary" stroke-width="2" />
    <circle v-for="(pip, i) in pips" :key="i" :cx="pip[0]" :cy="pip[1]" r="3.4" class="fill-surface" />
  </SvgArt>
</template>
