<script setup lang="ts">
import type { Category } from '~/types/game'
import { CATEGORY_STYLE } from '~/utils/categories'

const g = useGame()
const options = computed<Category[]>(() => g.game.value?.blizzard_options ?? [])
</script>

<template>
  <section class="flex flex-col gap-2">
    <template v-if="g.isDj.value && options.length">
      <h2 class="flex items-center gap-2 text-xl text-secondary">
        <UIcon :name="CATEGORY_STYLE.blizzard.icon" class="size-6" aria-hidden="true" />
        {{ $t('game.blizzardPick') }}
      </h2>
      <p class="hidden text-sm text-ink-muted sm:block">{{ $t('game.blizzardHint') }}</p>
      <div class="grid grid-cols-2 gap-2">
        <UButton
          v-for="category in options"
          :key="category"
          :data-testid="`blizzard-option-${category}`"
          size="lg"
          color="secondary"
          variant="outline"
          class="min-h-12 justify-start"
          :icon="CATEGORY_STYLE[category].icon"
          :disabled="g.pending.value"
          :label="$t(`categories.${category}`)"
          @click="g.chooseCategory(category)"
        />
      </div>
    </template>
    <p v-else data-testid="blizzard-wait" class="flex items-center gap-2 py-3 text-lg">
      <UIcon :name="CATEGORY_STYLE.blizzard.icon" class="size-7 shrink-0" aria-hidden="true" />
      {{ $t('game.blizzardWait', { name: g.dj.value?.name ?? '' }) }}
    </p>
  </section>
</template>
