<script setup lang="ts">
const { game, mySeat } = useGame()
const copied = ref(false)

const link = computed(() => `${window.location.origin}/?code=${game.value?.code ?? ''}`)

async function copy() {
  try {
    await navigator.clipboard.writeText(link.value)
    copied.value = true
    setTimeout(() => (copied.value = false), 2500)
  } catch {
    copied.value = false
  }
}
</script>

<template>
  <section v-if="game" class="flex flex-col items-center gap-5 text-center">
    <h1 class="text-2xl">{{ $t('lobby.title') }}</h1>
    <div class="w-full rounded-2xl border-2 border-secondary bg-surface-raised px-5 py-6">
      <p class="text-ink-muted">{{ $t('lobby.codeLabel') }}</p>
      <p data-testid="room-code" class="retro mt-3 tracking-widest text-secondary" style="font-size: min(3rem, 12vw)">{{ game.code }}</p>
    </div>
    <UButton
      color="secondary"
      size="xl"
      block
      class="min-h-12"
      :icon="copied ? 'i-heroicons-check' : 'i-heroicons-link'"
      :label="copied ? $t('lobby.copied') : $t('lobby.copyLink')"
      @click="copy"
    />
    <p class="text-balance text-ink-muted">{{ game.players.length < 2 ? $t('lobby.waitingForSecond') : $t('lobby.bothHere') }}</p>
    <ul data-testid="lobby-players" class="flex w-full flex-col gap-2" :aria-label="$t('lobby.players')">
      <li
        v-for="player in game.players"
        :key="player.seat"
        class="flex min-h-11 items-center justify-between gap-3 rounded-xl border border-default bg-surface-raised px-4 py-2"
      >
        <span class="flex min-w-0 flex-wrap items-center gap-x-2">
          <UIcon name="i-heroicons-user" class="size-5 shrink-0 text-secondary" aria-hidden="true" />
          <span class="min-w-0 font-bold">{{ player.name }}</span>
          <span v-if="player.seat === mySeat" class="text-ink-muted">({{ $t('lobby.you') }})</span>
        </span>
        <span v-if="!player.connected" class="shrink-0 text-danger">{{ $t('lobby.offline') }}</span>
      </li>
    </ul>
  </section>
</template>
