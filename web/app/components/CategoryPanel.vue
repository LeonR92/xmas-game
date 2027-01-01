<script setup lang="ts">
import { CATEGORY_STYLE } from '~/utils/categories'
import { RULES } from '~/utils/rules'

const g = useGame()
const { formatNumber } = useFormat()
const category = computed(() => g.game.value?.square_category ?? null)
const style = computed(() => (category.value ? CATEGORY_STYLE[category.value] : null))
// Only a Christmas square has its own help. Start, Song and Gift box squares all ask for a song.
const help = computed(() => (category.value === 'christmas_bonus' ? 'christmas_bonus' : 'song'))
</script>

<template>
  <div v-if="category && style" class="flex flex-wrap items-center gap-2">
    <div class="min-w-0 flex-1 basis-32">
      <p class="flex flex-wrap items-baseline gap-x-2">
        <span data-testid="category-badge" class="inline-flex items-center gap-1.5 text-base font-bold" :class="style.text">
          <UIcon :name="style.icon" class="size-5 shrink-0" aria-hidden="true" />
          <span>{{ $t(`categories.${category}`) }}</span>
        </span>
      </p>
      <p class="text-sm text-ink-muted">{{ $t(`categoryHelp.${help}`, { steps: formatNumber(RULES.christmasExtra) }) }}</p>
    </div>
    <slot />
  </div>
</template>
