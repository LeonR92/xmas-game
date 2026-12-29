<script setup lang="ts">
import { RULES } from '~/utils/rules'

const g = useGame()
const reduced = useReducedMotion()
const card = computed(() => g.game.value?.gift_card ?? null)
const steps = RULES.sleighBoost
</script>

<template>
  <section v-if="card" data-testid="gift-card" class="flex flex-col items-center gap-3 text-center [perspective:900px]">
    <p class="text-sm text-ink-muted">{{ $t('gift.intro', { name: g.guesser.value?.name ?? '' }) }}</p>
    <div
      class="card-face flex w-full items-center gap-4 rounded-2xl border-2 border-secondary bg-surface p-4 text-left"
      :class="reduced ? '' : 'animate-flip'"
    >
      <PresentArt class="size-14 shrink-0" />
      <div class="min-w-0">
        <h2 data-testid="gift-title" class="text-2xl text-secondary">{{ $t(`gift.cards.${card}.title`) }}</h2>
        <p class="text-sm text-ink-muted">{{ $t(`gift.cards.${card}.description`, { steps }) }}</p>
      </div>
    </div>
    <UButton
      v-if="g.can('continue')"
      data-testid="continue-button"
      size="xl"
      color="secondary"
      icon="i-heroicons-arrow-right"
      trailing
      class="min-h-12 w-full justify-center"
      :loading="g.pending.value"
      :disabled="g.pending.value"
      :label="$t('game.continue')"
      @click="g.continueTurn()"
    />
  </section>
</template>
