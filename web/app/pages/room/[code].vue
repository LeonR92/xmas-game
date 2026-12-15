<script setup lang="ts">
import { loadSeat } from '~/utils/seatStorage'

const route = useRoute()
const code = computed(() => String(route.params.code ?? '').toUpperCase())
const socket = useSocket()
const game = useGame()
const wakeLock = useWakeLock()
const board = useBoard()

function start() {
  const seat = loadSeat(code.value)
  if (!seat) {
    void navigateTo({ path: '/', query: { code: code.value } }, { replace: true })
    return
  }
  game.reset()
  socket.connect(code.value, seat.token, { onState: game.applyState, onError: game.applyError })
}

onMounted(() => {
  start()
  void board.load()
})
onBeforeUnmount(() => socket.disconnect())

// The screen stays on while a game runs (R15). Not in the lobby, not after the game.
watch(
  () => game.game.value?.phase,
  (phase) => {
    if (phase && phase !== 'waiting' && phase !== 'game_over') void wakeLock.start()
    else void wakeLock.stop()
  },
  { immediate: true },
)
</script>

<template>
  <div>
    <ConnectionBanner />
    <RoomError v-if="socket.fatal.value" :reason="socket.fatal.value" @retry="socket.retryNow()" />
    <template v-else-if="game.game.value">
      <LobbyView v-if="game.game.value.phase === 'waiting'" />
      <GameView v-else />
    </template>
    <div v-else data-testid="room-loading" class="flex flex-col gap-4" aria-busy="true">
      <p class="sr-only" role="status">{{ $t('connection.connecting') }}</p>
      <USkeleton class="h-16 w-full" />
      <USkeleton class="h-72 w-full" />
      <USkeleton class="h-32 w-full" />
    </div>
  </div>
</template>
