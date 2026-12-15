<script setup lang="ts">
const g = useGame()
</script>

<template>
  <ul v-if="g.game.value" class="grid grid-cols-2 gap-2" :aria-label="$t('game.players')">
    <li
      v-for="player in g.game.value.players"
      :key="player.seat"
      class="flex min-h-11 items-center justify-between gap-2 rounded-xl border border-default bg-surface-raised px-3 py-2"
      :class="player.seat === g.game.value.guesser ? 'border-secondary' : ''"
    >
      <span class="flex min-w-0 flex-wrap items-center gap-x-2">
        <SleighArt v-if="player.seat === 0" class="h-5 w-8 shrink-0" />
        <ReindeerArt v-else class="h-5 w-6 shrink-0" />
        <span class="min-w-0 font-bold [overflow-wrap:anywhere]">{{ player.name }}</span>
      </span>
      <span
        v-if="player.double_dip"
        :data-testid="`double-dip-${player.seat}`"
        class="inline-flex shrink-0 items-center gap-1 rounded-full border border-success px-2 text-sm font-bold text-success"
      >
        <UIcon name="i-heroicons-sparkles" class="size-4" aria-hidden="true" />
        {{ $t('game.doubleDip') }}
      </span>
    </li>
  </ul>
</template>
