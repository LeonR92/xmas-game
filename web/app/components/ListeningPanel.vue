<script setup lang="ts">
const g = useGame()
const reduced = useReducedMotion()
const bars = [0.3, 0.8, 0.5, 1, 0.6, 0.9, 0.4]
</script>

<template>
  <section class="flex flex-col gap-2">
    <CategoryPanel />
    <div data-testid="listening" class="flex flex-col items-center gap-1 text-center">
      <div class="flex h-10 items-end gap-1.5" aria-hidden="true">
        <span
          v-for="(bar, i) in bars"
          :key="i"
          class="block h-full w-2.5 origin-bottom rounded-full bg-secondary"
          :class="reduced ? '' : 'animate-listen'"
          :style="reduced ? { transform: `scaleY(${bar})` } : { animationDelay: `${i * 0.13}s` }"
        />
      </div>
      <h2 class="text-2xl text-secondary">{{ $t('listening.title') }}</h2>
      <p class="text-sm text-ink-muted">{{ $t('listening.hint', { name: g.dj.value?.name ?? '' }) }}</p>
    </div>
  </section>
</template>
