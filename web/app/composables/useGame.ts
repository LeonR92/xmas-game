import type { ActionDraft, ClientAction, JudgeResult, StateView } from '~/types/game'
import { RULES } from '~/utils/rules'

const PENDING_TIMEOUT_MS = 8000
let pendingTimer: ReturnType<typeof setTimeout> | undefined

/** The game state of this seat, derived values, and the actions the player can send. */
export function useGame() {
  const game = useState<StateView | null>('game', () => null)
  const pending = useState<boolean>('game-pending', () => false)
  const actionError = useState<string | null>('game-action-error', () => null)
  const socket = useSocket()
  const { polite } = useAnnouncer() // Nuxt's built-in announcer (live region)
  const { $i18n } = useNuxtApp()

  const mySeat = computed(() => game.value?.you.seat ?? -1)
  const role = computed(() => game.value?.you.role ?? null)
  const isGuesser = computed(() => role.value === 'guesser')
  const isDj = computed(() => role.value === 'dj')
  const me = computed(() => game.value?.players.find((p) => p.seat === mySeat.value) ?? null)
  const other = computed(() => game.value?.players.find((p) => p.seat !== mySeat.value) ?? null)
  const guesser = computed(() => game.value?.players.find((p) => p.seat === game.value?.guesser) ?? null)
  const dj = computed(() => game.value?.players.find((p) => p.seat === game.value?.dj) ?? null)
  const can = (action: string) => game.value?.allowed_actions.includes(action as never) ?? false

  function reset() {
    game.value = null
    pending.value = false
    actionError.value = null
  }

  function clearPending() {
    clearTimeout(pendingTimer)
    pending.value = false
  }

  // A like sets the wanted state, so a repeat is harmless. It does not block the other buttons.
  function like(liked: boolean) {
    const state = game.value
    if (!state) return
    actionError.value = socket.send({ type: 'like', turn: state.turn, liked }) ? null : 'network'
  }

  // ---- announcements for the live region (R20). Song data only after the reveal. --------------
  function describe(previous: StateView | null, next: StateView): string | null {
    const turnChanged = previous === null || previous.turn !== next.turn
    const phaseChanged = previous === null || previous.phase !== next.phase
    const guesserName = next.players.find((p) => p.seat === next.guesser)?.name ?? ''
    if (!turnChanged && !phaseChanged) return null
    switch (next.phase) {
      case 'clip':
        return next.you.role === 'guesser'
          ? $i18n.t('announce.yourTurn')
          : $i18n.t('announce.turnOf', { name: guesserName })
      case 'gift':
        return next.gift_card
          ? $i18n.t('announce.gift', {
              title: $i18n.t(`gift.cards.${next.gift_card}.title`),
              description: $i18n.t(`gift.cards.${next.gift_card}.description`, { steps: RULES.sleighBoost }),
            })
          : null
      case 'reveal': {
        const song = next.song
        if (!song) return next.notice ? $i18n.t(`notices.${next.notice}`) : null
        const result = next.result ? $i18n.t(`reveal.results.${next.result.result}`) : ''
        return $i18n.t('announce.reveal', { title: song.title, artist: song.artist, year: String(song.year), result })
      }
      case 'game_over': {
        const winner = next.players.find((p) => p.seat === next.winner)?.name ?? ''
        return $i18n.t('announce.gameOver', { name: winner })
      }
      default:
        return null
    }
  }

  function applyState(next: StateView) {
    const text = describe(game.value, next)
    game.value = next
    clearPending()
    actionError.value = null
    if (text) polite(text)
  }

  function applyError(code: string) {
    clearPending()
    actionError.value = code
  }

  function act(action: ActionDraft) {
    const state = game.value
    if (!state || pending.value) return false
    const message = (action.type === 'rematch' ? action : { ...action, turn: state.turn }) as ClientAction
    actionError.value = null
    if (!socket.send(message)) {
      actionError.value = 'network'
      return false
    }
    pending.value = true
    clearTimeout(pendingTimer)
    pendingTimer = setTimeout(() => (pending.value = false), PENDING_TIMEOUT_MS)
    return true
  }

  return {
    game,
    pending,
    actionError,
    mySeat,
    role,
    isGuesser,
    isDj,
    me,
    other,
    guesser,
    dj,
    can,
    reset,
    applyState,
    applyError,
    judge: (result: JudgeResult) => act({ type: 'judge', result }),
    giveUp: () => act({ type: 'give_up' }),
    nextSong: () => act({ type: 'next_song' }),
    like,
    continueTurn: () => act({ type: 'continue' }),
    rematch: () => act({ type: 'rematch' }),
  }
}
