<script setup lang="ts">
const g = useGame()
</script>

<template>
  <section class="flex flex-col gap-2">
    <CategoryPanel />
    <div class="flex flex-col items-center gap-1 text-center">
      <p v-if="g.game.value?.bet" data-testid="bet-placed" class="flex items-center gap-2 text-lg text-secondary">
        <UIcon name="i-heroicons-film" class="size-6" aria-hidden="true" />
        {{ $t('game.betPlaced') }}
      </p>
      <template v-else-if="g.can('bet')">
        <UButton
          data-testid="bet-button"
          size="lg"
          color="secondary"
          variant="outline"
          icon="i-heroicons-film"
          class="min-h-12"
          :loading="g.pending.value"
          :disabled="g.pending.value"
          :label="$t('game.bet')"
          @click="g.bet()"
        />
        <p class="text-xs text-ink-muted">{{ $t('game.betHint') }}</p>
      </template>
      <p class="text-sm text-ink">{{ $t('game.waitForDj', { name: g.dj.value?.name ?? '' }) }}</p>
    </div>
  </section>
</template>
