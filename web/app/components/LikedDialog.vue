<script setup lang="ts">
const g = useGame()
const { formatNumber } = useFormat()
const count = computed(() => g.game.value?.liked_songs.length ?? 0)
</script>

<template>
  <UModal
    :title="$t('liked.title')"
    :description="$t('liked.description')"
    :close="false"
    :ui="{ title: 'font-display text-2xl text-secondary', footer: 'justify-end' }"
  >
    <UButton
      data-testid="liked-button"
      color="neutral"
      variant="ghost"
      size="md"
      :icon="count ? 'i-heroicons-heart-solid' : 'i-heroicons-heart'"
      class="min-h-11 min-w-11 justify-center text-ink-muted"
      :label="formatNumber(count)"
      :aria-label="`${$t('liked.title')}: ${formatNumber(count)}`"
    />
    <template #body>
      <LikedList />
    </template>
    <template #footer="{ close }">
      <UButton
        data-testid="liked-close"
        color="secondary"
        size="lg"
        class="min-h-11 min-w-24 justify-center"
        :label="$t('rules.close')"
        @click="close"
      />
    </template>
  </UModal>
</template>
