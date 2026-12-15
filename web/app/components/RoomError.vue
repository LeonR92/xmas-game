<script setup lang="ts">
import type { FatalReason } from '~/composables/useSocket'

defineProps<{ reason: FatalReason }>()
const emit = defineEmits<{ retry: [] }>()
</script>

<template>
  <section data-testid="room-error" role="alert" class="flex flex-col items-center gap-4 rounded-2xl border border-danger bg-surface-raised p-6 text-center">
    <UIcon name="i-heroicons-exclamation-triangle" class="size-10 text-danger" aria-hidden="true" />
    <p class="text-lg">{{ $t(`errors.${reason}`) }}</p>
    <UButton
      v-if="reason === 'replaced'"
      data-testid="retry-button"
      color="secondary"
      size="xl"
      class="min-h-12"
      icon="i-heroicons-arrow-path"
      :label="$t('connection.reconnectHere')"
      @click="emit('retry')"
    />
    <UButton
      v-else
      data-testid="new-room-link"
      to="/"
      color="secondary"
      size="xl"
      class="min-h-12"
      icon="i-heroicons-sparkles"
      :label="$t('errors.newRoom')"
    />
  </section>
</template>
