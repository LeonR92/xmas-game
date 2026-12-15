<script setup lang="ts">
const open = ref(false)
const button = ref<{ $el: HTMLElement } | null>(null)

function toggle() {
  open.value = !open.value
}

function close() {
  open.value = false
  nextTick(() => button.value?.$el?.focus())
}
</script>

<template>
  <header class="relative z-10 px-4 pt-3" @keydown.esc="open && close()">
    <div class="mx-auto flex w-full max-w-xl items-center justify-between gap-3">
      <p data-testid="app-title" class="font-display text-2xl text-secondary">{{ $t('app.title') }}</p>
      <div class="flex shrink-0 items-center gap-2">
        <RulesDialog />
        <UButton
          ref="button"
          data-testid="settings-button"
          color="neutral"
          variant="outline"
          size="lg"
          icon="i-heroicons-cog-6-tooth"
          class="min-h-11 min-w-11 justify-center"
          :aria-expanded="open"
          aria-controls="settings-panel"
          :aria-label="$t('settings.button')"
          @click="toggle"
        >
          <span class="hidden sm:inline">{{ $t('settings.button') }}</span>
        </UButton>
      </div>
    </div>
    <div v-if="open" class="mx-auto mt-3 max-w-xl">
      <SettingsPanel />
    </div>
  </header>
</template>
