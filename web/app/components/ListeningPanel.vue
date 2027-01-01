<script setup lang="ts">
const g = useGame()
const reduced = useReducedMotion()
const bars = [0.4, 0.8, 0.5, 1, 0.6]
</script>

<template>
  <!-- Two low rows, so the board above gets the height. -->
  <section class="flex flex-col gap-2">
    <CategoryPanel>
      <UButton
        v-if="g.can('give_up')"
        data-testid="give-up-button"
        size="md"
        color="neutral"
        variant="outline"
        class="min-h-11 min-w-11 shrink-0 justify-center"
        :disabled="g.pending.value"
        :label="$t('listening.giveUp')"
        @click="g.giveUp()"
      />
    </CategoryPanel>
    <div data-testid="listening" class="flex items-center justify-center gap-3">
      <div class="flex h-10 shrink-0 items-end gap-1" aria-hidden="true">
        <span
          v-for="(bar, i) in bars"
          :key="i"
          class="block h-full w-1.5 origin-bottom rounded-full bg-secondary"
          :class="reduced ? '' : 'animate-listen'"
          :style="reduced ? { transform: `scaleY(${bar})` } : { animationDelay: `${i * 0.13}s` }"
        />
      </div>
      <div class="min-w-0">
        <h2 class="text-xl leading-tight text-secondary">{{ $t('listening.title') }}</h2>
        <p class="text-sm text-ink-muted">{{ $t('listening.hint', { name: g.dj.value?.name ?? '' }) }}</p>
      </div>
    </div>
  </section>
</template>
