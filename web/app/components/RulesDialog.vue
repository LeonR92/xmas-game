<script setup lang="ts">
import { RULES } from '~/utils/rules'

const { t } = useI18n()
const { formatNumber } = useFormat()
const open = ref(false)
const CARDS = ['sleigh_boost', 'double_dip', 'encore'] as const

// Read the numbers when the dialog renders, so the texts always follow the constant (A4).
function scoring() {
  const steps = (count: number) => ({ steps: formatNumber(count) })
  return [
    { id: 'both', text: t('rules.scoring.both', steps(RULES.scoring.both), RULES.scoring.both) },
    { id: 'one', text: t('rules.scoring.one', steps(RULES.scoring.one), RULES.scoring.one) },
    { id: 'none', text: t('rules.scoring.none', steps(RULES.scoring.none), RULES.scoring.none) },
    { id: 'christmas', text: t('rules.scoring.christmas', steps(RULES.christmasExtra), RULES.christmasExtra) },
  ]
}
</script>

<template>
  <UModal
    v-model:open="open"
    :title="$t('rules.title')"
    :description="$t('rules.description')"
    :close="false"
    :ui="{ title: 'font-display text-2xl text-secondary', body: 'flex min-h-0 flex-1 flex-col overflow-hidden p-2 sm:p-4', footer: 'justify-end' }"
  >
    <UButton
      data-testid="rules-button"
      color="neutral"
      variant="ghost"
      size="lg"
      icon="i-heroicons-book-open"
      class="min-h-11 min-w-11 justify-center"
      :aria-label="$t('rules.button')"
    >
      <span class="hidden sm:inline">{{ $t('rules.button') }}</span>
    </UButton>

    <template #body>
      <!--
        The text scrolls inside the dialog. The box takes the focus, so the keyboard can scroll it.
        It has no own label: the dialog title already names it, and a second label repeats the title.
        The scrollbar uses the theme tokens, so it is not a light bar on a dark theme.
      -->
      <div
        tabindex="0"
        data-testid="rules-scroll"
        class="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto p-2 [scrollbar-color:var(--ui-border-accented)_transparent]"
      >
        <section data-testid="rules-goal" class="flex flex-col gap-1">
          <h3 class="text-xl text-secondary">{{ $t('rules.goal.title') }}</h3>
          <p>{{ $t('rules.goal.text', { tree: formatNumber(RULES.treeSquare) }) }}</p>
        </section>
        <section data-testid="rules-roles" class="flex flex-col gap-1">
          <h3 class="text-xl text-secondary">{{ $t('rules.roles.title') }}</h3>
          <p>
            <span class="font-bold">{{ $t('roles.guesser') }}:</span>
            {{ $t('rules.roles.guesser') }}
          </p>
          <p>
            <span class="font-bold">{{ $t('roles.dj') }}:</span>
            {{ $t('rules.roles.dj') }}
          </p>
        </section>
        <section data-testid="rules-scoring" class="flex flex-col gap-1">
          <h3 class="text-xl text-secondary">{{ $t('rules.scoring.title') }}</h3>
          <p>{{ $t('rules.scoring.intro') }}</p>
          <ul class="list-disc ps-6">
            <li v-for="line in scoring()" :key="line.id">{{ line.text }}</li>
          </ul>
          <p data-testid="rules-give-up">{{ $t('rules.scoring.giveUp', { steps: formatNumber(RULES.scoring.none) }, RULES.scoring.none) }}</p>
        </section>
        <section data-testid="rules-gift" class="flex flex-col gap-1">
          <h3 class="text-xl text-secondary">{{ $t('rules.gift.title') }}</h3>
          <p>{{ $t('rules.gift.intro') }}</p>
          <ul class="list-disc ps-6">
            <li v-for="card in CARDS" :key="card">
              <span class="font-bold">{{ $t(`gift.cards.${card}.title`) }}:</span>
              {{ $t(`gift.cards.${card}.description`, { steps: formatNumber(RULES.sleighBoost) }) }}
            </li>
          </ul>
        </section>
        <section data-testid="rules-win" class="flex flex-col gap-1">
          <h3 class="text-xl text-secondary">{{ $t('rules.win.title') }}</h3>
          <p>{{ $t('rules.win.text', { tree: formatNumber(RULES.treeSquare) }) }}</p>
        </section>
      </div>
    </template>

    <template #footer="{ close }">
      <UButton
        data-testid="rules-close"
        color="secondary"
        size="lg"
        class="min-h-11 min-w-24 justify-center"
        :label="$t('rules.close')"
        @click="close"
      />
    </template>
  </UModal>
</template>
