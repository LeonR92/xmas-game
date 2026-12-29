<script setup lang="ts">
withDefaults(defineProps<{ final?: boolean }>(), { final: false })
const g = useGame()
const { formatNumber } = useFormat()
const song = computed(() => g.game.value?.song ?? null)
const result = computed(() => g.game.value?.result ?? null)
const mover = computed(() => g.guesser.value?.name ?? '')
</script>

<template>
  <section v-if="song || g.game.value?.notice" data-testid="reveal-card" class="flex flex-col gap-3 text-center">
    <div v-if="song">
      <p class="text-sm text-ink-muted">{{ $t('reveal.title') }}</p>
      <h2 data-testid="reveal-title" class="text-3xl leading-tight text-secondary [overflow-wrap:anywhere]">{{ song.title }}</h2>
      <p>
        {{ $t('reveal.by') }}
        <span data-testid="reveal-artist" class="font-bold">{{ song.artist }}</span>
        <span class="text-ink-muted"> · {{ $t('reveal.year') }}: </span>
        <span data-testid="reveal-year" class="retro text-sm text-secondary">{{ song.year }}</span>
      </p>
    </div>
    <div v-if="result" data-testid="reveal-result" class="text-sm text-ink-muted">
      <p class="text-lg font-bold" :class="result.result === 'none' ? 'text-danger' : 'text-success'">
        {{ $t(`reveal.results.${result.result}`) }}
      </p>
      <p>
        {{
          result.steps > 0
            ? $t('reveal.moved', { name: mover, steps: formatNumber(result.steps), start: formatNumber(result.start), end: formatNumber(result.end) }, result.steps)
            : $t('reveal.stays', { name: mover, end: formatNumber(result.end) })
        }}
      </p>
    </div>
    <UButton
      v-if="!final && g.can('continue')"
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
