<script setup lang="ts">
const reduced = useReducedMotion()
const flakes = Array.from({ length: 22 }, (_, i) => ({
  left: (i * 37) % 100,
  size: 4 + ((i * 7) % 6),
  delay: -((i * 11) % 14),
  duration: 11 + ((i * 5) % 9),
  drift: ((i % 5) - 2) * 14,
}))
</script>

<template>
  <div v-if="!reduced" data-testid="snow" aria-hidden="true" class="pointer-events-none fixed inset-0 z-0 overflow-hidden">
    <span
      v-for="(flake, i) in flakes"
      :key="i"
      class="animate-snow absolute -top-4 block rounded-full bg-ink opacity-50"
      :style="{
        left: `${flake.left}%`,
        width: `${flake.size}px`,
        height: `${flake.size}px`,
        animationDelay: `${flake.delay}s`,
        animationDuration: `${flake.duration}s`,
        '--drift': `${flake.drift}px`,
      }"
    />
  </div>
</template>
