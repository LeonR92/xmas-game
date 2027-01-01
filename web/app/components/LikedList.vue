<script setup lang="ts">
const g = useGame()
const songs = computed(() => g.game.value?.liked_songs ?? [])
</script>

<template>
  <p v-if="!songs.length" data-testid="liked-empty" class="text-sm text-ink-muted">{{ $t('liked.empty') }}</p>
  <ol v-else class="divide-y divide-default">
    <li v-for="song in songs" :key="song.url + song.title" data-testid="liked-song" class="flex items-center gap-3 py-2">
      <div class="min-w-0 flex-1 [overflow-wrap:anywhere]">
        <p class="font-bold">{{ song.title }}</p>
        <p class="text-sm text-ink-muted">{{ song.artist }} · {{ song.year }}</p>
      </div>
      <UButton
        :to="song.url"
        target="_blank"
        rel="noopener noreferrer"
        size="lg"
        color="secondary"
        variant="ghost"
        class="-me-3 min-h-11 min-w-11 shrink-0 justify-center"
        icon="i-heroicons-arrow-top-right-on-square"
        :aria-label="$t('liked.open', { title: song.title })"
      />
    </li>
  </ol>
</template>
