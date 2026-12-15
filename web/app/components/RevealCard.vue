<script setup lang="ts">
withDefaults(defineProps<{ final?: boolean }>(), { final: false })
const g = useGame()
const { formatNumber } = useFormat()
const song = computed(() => g.game.value?.song ?? null)
const result = computed(() => g.game.value?.result ?? null)
const mover = computed(() => g.guesser.value?.name ?? '')
</script>

<template>
  <section v-if="song" data-testid="reveal-card" class="flex flex-col gap-2 text-center">
    <div>
      <p class="text-sm text-ink-muted">{{ $t('reveal.title') }}</p>
      <h2 data-testid="reveal-title" class="text-2xl text-secondary [overflow-wrap:anywhere]">{{ song.title }}</h2>
      <p>
        {{ $t('reveal.by') }}
        <span data-testid="reveal-artist" class="font-bold">{{ song.artist }}</span>
        <span class="text-ink-muted"> · {{ $t('reveal.year') }}: </span>
        <span data-testid="reveal-year" class="retro text-sm text-secondary">{{ song.year }}</span>
      </p>
    </div>
    <div v-if="result" data-testid="reveal-result" class="text-sm">
      <p class="text-lg font-bold" :class="result.steps > 0 ? 'text-success' : 'text-danger'">
        {{ $t(`reveal.results.${result.result}`) }}
      </p>
      <p>
        {{
          result.steps > 0
            ? $t('reveal.moved', { name: mover, steps: formatNumber(result.steps), start: formatNumber(result.start), end: formatNumber(result.end) }, result.steps)
            : $t('reveal.stays', { name: mover, end: formatNumber(result.end) })
        }}
      </p>
      <p v-if="result.cassette_lost" class="text-danger">{{ $t('reveal.cassetteLost') }}</p>
    </div>
    <UButton
      v-if="!final && g.can('continue')"
      data-testid="continue-button"
      size="lg"
      color="secondary"
      icon="i-heroicons-arrow-right"
      trailing
      class="min-h-12 self-center"
      :loading="g.pending.value"
      :disabled="g.pending.value"
      :label="$t('game.continue')"
      @click="g.continueTurn()"
    />
  </section>
</template>
