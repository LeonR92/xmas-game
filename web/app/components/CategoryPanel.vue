<script setup lang="ts">
import { CATEGORY_STYLE } from '~/utils/categories'

const g = useGame()
const { formatNumber } = useFormat()
const reduced = useReducedMotion()
const category = computed(() => g.game.value?.category ?? null)
const style = computed(() => (category.value ? CATEGORY_STYLE[category.value] : null))
</script>

<template>
  <div v-if="category && style" class="flex flex-wrap items-center gap-3">
    <DiceArt
      v-if="g.game.value?.last_roll"
      :value="g.game.value.last_roll"
      class="size-10 shrink-0"
      :class="reduced ? '' : 'animate-dice'"
    />
    <div class="min-w-0 flex-1 basis-32">
      <p class="flex flex-wrap items-baseline gap-x-2">
        <span v-if="g.game.value?.last_roll" data-testid="last-roll" class="text-sm text-ink-muted">
          {{ $t('game.lastRoll', { roll: formatNumber(g.game.value.last_roll) }) }}
        </span>
        <span data-testid="category-badge" class="inline-flex items-center gap-1 text-xl font-bold" :class="style.text">
          <UIcon :name="style.icon" class="size-6 shrink-0" aria-hidden="true" />
          <span>{{ $t(`categories.${category}`) }}</span>
        </span>
      </p>
      <p class="text-sm text-ink">{{ $t(`categoryHelp.${category}`) }}</p>
    </div>
  </div>
</template>
