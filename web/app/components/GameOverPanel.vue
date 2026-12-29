<script setup lang="ts">
const g = useGame()
const winner = computed(() => g.game.value?.players.find((p) => p.seat === g.game.value?.winner) ?? null)
const waiting = computed(() => g.game.value?.rematch.includes(g.mySeat.value) ?? false)
</script>

<template>
  <section class="flex flex-col items-center gap-3 text-center">
    <div class="flex items-center gap-3">
      <TreeArt class="h-14 w-11 shrink-0" :label="$t('board.treeLabel')" />
      <div class="text-left">
        <h2 data-testid="winner" class="text-3xl leading-tight text-secondary">{{ $t('over.winner', { name: winner?.name ?? '' }) }}</h2>
        <p class="text-sm text-ink-muted">{{ $t('over.reached', { name: winner?.name ?? '' }) }}</p>
      </div>
    </div>
    <UButton
      v-if="g.can('rematch')"
      data-testid="rematch-button"
      size="xl"
      color="secondary"
      icon="i-heroicons-arrow-path"
      class="min-h-12 w-full justify-center"
      :loading="g.pending.value"
      :disabled="g.pending.value"
      :label="$t('over.rematch')"
      @click="g.rematch()"
    />
    <p v-else-if="waiting" data-testid="rematch-waiting" class="text-lg" role="status">
      {{ $t('over.rematchWaiting', { name: g.other.value?.name ?? '' }) }}
    </p>
  </section>
</template>
