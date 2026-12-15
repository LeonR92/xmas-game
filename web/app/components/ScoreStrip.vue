<script setup lang="ts">
const g = useGame()
const { formatNumber } = useFormat()
</script>

<template>
  <ul v-if="g.game.value" class="grid grid-cols-2 gap-2" :aria-label="$t('game.cassettes')">
    <li
      v-for="player in g.game.value.players"
      :key="player.seat"
      class="flex min-h-11 items-center justify-between gap-2 rounded-xl border border-default bg-surface-raised px-3 py-2"
      :class="player.seat === g.game.value.guesser ? 'border-secondary' : ''"
    >
      <span class="flex min-w-0 items-center gap-2">
        <SleighArt v-if="player.seat === 0" class="h-5 w-8 shrink-0" />
        <ReindeerArt v-else class="h-5 w-6 shrink-0" />
        <span class="truncate font-bold">{{ player.name }}</span>
      </span>
      <span v-if="g.game.value.cassettes_enabled" :data-testid="`cassette-count-${player.seat}`" class="flex items-center gap-1 text-secondary">
        <UIcon name="i-heroicons-film" class="size-5" aria-hidden="true" />
        <span aria-hidden="true">{{ formatNumber(player.cassettes) }}</span>
        <span class="sr-only">{{ $t('game.cassetteCount', { name: player.name, count: formatNumber(player.cassettes) }) }}</span>
      </span>
      <span v-if="player.double_dip" class="text-success">
        <UIcon name="i-heroicons-sparkles" class="size-5" aria-hidden="true" />
        <span class="sr-only">{{ $t('game.doubleDip') }}</span>
      </span>
    </li>
  </ul>
</template>
