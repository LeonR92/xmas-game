<script setup lang="ts">
const g = useGame()
const board = useBoard()
const { polite } = useAnnouncer()
const { t } = useI18n()
const game = computed(() => g.game.value)

// When the button the player just used disappears, keyboard focus would fall back to the top of the
// page. Put it at the start of the game area instead, so the next Tab reaches the new controls.
watch(
  game,
  async () => {
    await nextTick()
    const active = document.activeElement
    if (!active || active === document.body || !document.body.contains(active)) {
      document.getElementById('main')?.focus({ preventScroll: true })
    }
  },
)

// Tell screen readers when the other player drops out or comes back.
watch(
  () => g.other.value?.connected,
  (now, before) => {
    if (before === undefined || now === before || !g.other.value) return
    polite(t(now ? 'announce.peerOnline' : 'announce.peerOffline', { name: g.other.value.name }))
  },
)
</script>

<template>
  <div v-if="game">
    <div class="flex flex-col gap-3" :style="{ paddingBottom: 'calc(var(--dock-h, 0px) + 0.75rem)' }">
      <header data-testid="turn-banner" class="flex flex-col gap-1">
        <div class="flex flex-wrap items-center gap-2">
          <p class="text-sm text-ink-muted">{{ $t('game.turn', { turn: game.turn }) }}</p>
          <span class="sr-only">{{ $t('game.role') }}</span>
          <span data-testid="role-badge" class="inline-flex min-h-7 items-center gap-1 rounded-full bg-ink px-2 text-sm font-bold text-inverted">
            <UIcon :name="g.isGuesser.value ? 'i-heroicons-question-mark-circle' : 'i-heroicons-speaker-wave'" class="size-4" aria-hidden="true" />
            {{ $t(g.isGuesser.value ? 'roles.guesser' : 'roles.dj') }}
          </span>
        </div>
        <h1 class="text-2xl text-secondary">{{ $t('game.guessing', { name: g.guesser.value?.name ?? '' }) }}</h1>
        <p class="sr-only">{{ $t(g.isGuesser.value ? 'roles.guesserHint' : 'roles.djHint') }}</p>
      </header>

      <ScoreStrip />

      <p v-if="g.other.value && !g.other.value.connected" data-testid="peer-offline" role="status" class="flex items-center gap-2 rounded-xl border border-danger bg-surface-raised p-3 text-danger">
        <UIcon name="i-heroicons-signal-slash" class="size-5 shrink-0" aria-hidden="true" />
        {{ $t('connection.peerOffline', { name: g.other.value.name }) }}
      </p>

      <BoardRoad v-if="board.squares.value" :squares="board.squares.value" :players="game.players" />
      <div v-else-if="board.status.value === 'error'" class="flex items-center justify-between gap-3 rounded-2xl border border-danger p-4">
        <p class="text-danger">{{ $t('errors.network') }}</p>
        <UButton color="secondary" variant="outline" class="min-h-11" :label="$t('connection.retry')" @click="board.load(true)" />
      </div>
      <USkeleton v-else class="aspect-[100/130] w-full" />

      <p v-if="game.notice" data-testid="notice" role="status" class="rounded-xl border border-secondary bg-surface-raised p-3">
        {{ $t(`notices.${game.notice}`) }}
      </p>
      <p v-if="g.actionError.value" data-testid="action-error" role="alert" class="rounded-xl border border-danger bg-surface-raised p-3 text-danger">
        {{ $t(`errors.${['wrong_phase', 'wrong_role', 'stale_turn', 'network'].includes(g.actionError.value) ? g.actionError.value : 'generic'}`) }}
      </p>
      <div v-if="game.phase === 'game_over'" class="rounded-2xl border border-default bg-surface-raised p-3">
        <RevealCard final />
      </div>
    </div>

    <ActionDock>
      <RollPanel v-if="game.phase === 'roll'" />
      <BlizzardPanel v-else-if="game.phase === 'blizzard_pick'" />
      <template v-else-if="game.phase === 'betting' || game.phase === 'clip'">
        <DjDeck v-if="g.isDj.value" />
        <BetPanel v-else-if="game.phase === 'betting'" />
        <ListeningPanel v-else />
      </template>
      <RevealCard v-else-if="game.phase === 'reveal'" />
      <GiftCard v-else-if="game.phase === 'gift'" />
      <GameOverPanel v-else-if="game.phase === 'game_over'" />
    </ActionDock>
  </div>
</template>
