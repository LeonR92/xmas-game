<script setup lang="ts">
const g = useGame()
</script>

<template>
  <section class="flex flex-col items-center gap-2 text-center">
    <template v-if="g.isGuesser.value">
      <h2 class="text-xl text-secondary">{{ $t('announce.yourTurn') }}</h2>
      <UButton
        data-testid="roll-button"
        size="xl"
        color="secondary"
        icon="i-heroicons-cube"
        class="min-h-14 px-8 text-xl"
        :loading="g.pending.value"
        :disabled="g.pending.value"
        :label="$t('game.roll')"
        @click="g.roll()"
      />
    </template>
    <p v-else data-testid="roll-wait" class="py-3 text-lg">
      {{ $t('game.waitingForRoll', { name: g.guesser.value?.name ?? '' }) }}
    </p>
  </section>
</template>
