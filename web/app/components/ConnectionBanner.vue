<script setup lang="ts">
const socket = useSocket()
const game = useGame()
const visible = computed(
  () => ['reconnecting', 'offline'].includes(socket.status.value) && socket.fatal.value === null,
)
</script>

<template>
  <div
    v-if="visible"
    data-testid="connection-banner"
    role="status"
    class="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border-2 border-danger bg-surface-raised px-4 py-3 text-ink"
  >
    <p class="flex items-center gap-2">
      <UIcon name="i-heroicons-signal-slash" class="size-5 shrink-0 text-danger" aria-hidden="true" />
      <span>{{ socket.status.value === 'offline' ? $t('connection.offline') : $t('connection.reconnecting') }}</span>
    </p>
    <UButton
      data-testid="retry-button"
      color="secondary"
      variant="outline"
      icon="i-heroicons-arrow-path"
      class="min-h-11"
      :label="$t('connection.retry')"
      @click="socket.retryNow()"
    />
    <span v-if="game.game.value === null" class="sr-only">{{ $t('connection.connecting') }}</span>
  </div>
</template>
