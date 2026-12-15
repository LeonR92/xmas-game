<script setup lang="ts">
import { BOARD_HEIGHT, BOARD_TOP, CELL } from '~/utils/board'

/** The decorative village around the road: snow ground, houses with warm windows, pines, string lights. */
const base = BOARD_TOP + 5 * CELL
const houses = [
  { x: 5, y: base + 9, w: 15, fill: 'fill-primary-600' },
  { x: 24, y: base + 11, w: 12, fill: 'fill-primary-700' },
  { x: 40, y: base + 8, w: 14, fill: 'fill-primary-500' },
]
const pines = [
  { x: 60, y: base + 13 },
  { x: 67, y: base + 11 },
  { x: 2, y: BOARD_TOP + CELL * 2.5 },
]
const lights = Array.from({ length: 16 }, (_, i) => {
  const x = 3 + i * 6.4
  return { x, y: 4.2 + Math.sin((i / 15) * Math.PI) * 2.2, tone: ['fill-danger', 'fill-secondary', 'fill-accent', 'fill-success'][i % 4]! }
})
const garland = `M0 2.5 Q50 8.5 100 2.5`
</script>

<template>
  <svg
    class="absolute inset-0 size-full"
    :viewBox="`0 0 100 ${BOARD_HEIGHT}`"
    preserveAspectRatio="none"
    aria-hidden="true"
    focusable="false"
    data-art="village"
  >
    <!-- snow ground -->
    <path
      :d="`M0 ${base + 6} Q20 ${base + 1} 45 ${base + 5} T100 ${base + 3} V${BOARD_HEIGHT} H0 Z`"
      class="fill-ink"
      fill-opacity="0.16"
    />
    <!-- string lights -->
    <path :d="garland" fill="none" class="stroke-ink-muted" stroke-width="0.4" />
    <circle v-for="(l, i) in lights" :key="i" :cx="l.x" :cy="l.y" r="1.15" :class="l.tone" />
    <!-- pines -->
    <g v-for="(p, i) in pines" :key="`p${i}`">
      <path :d="`M${p.x} ${p.y - 9} L${p.x - 4} ${p.y - 2} H${p.x - 2} L${p.x - 5} ${p.y + 3} H${p.x + 5} L${p.x + 2} ${p.y - 2} H${p.x + 4} Z`" class="fill-success" fill-opacity="0.75" />
      <rect :x="p.x - 0.8" :y="p.y + 3" width="1.6" height="2" class="fill-primary-600" />
    </g>
    <!-- houses -->
    <g v-for="(h, i) in houses" :key="`h${i}`">
      <rect :x="h.x" :y="h.y - h.w * 0.55" :width="h.w" :height="h.w * 0.55" :class="h.fill" class="stroke-ink" stroke-width="0.4" />
      <path :d="`M${h.x - 1.2} ${h.y - h.w * 0.55} L${h.x + h.w / 2} ${h.y - h.w * 0.95} L${h.x + h.w + 1.2} ${h.y - h.w * 0.55} Z`" class="fill-ink stroke-ink-muted" stroke-width="0.4" />
      <rect :x="h.x + h.w * 0.16" :y="h.y - h.w * 0.42" :width="h.w * 0.22" :height="h.w * 0.22" class="fill-secondary" />
      <rect :x="h.x + h.w * 0.62" :y="h.y - h.w * 0.42" :width="h.w * 0.22" :height="h.w * 0.22" class="fill-secondary" />
    </g>
  </svg>
</template>
