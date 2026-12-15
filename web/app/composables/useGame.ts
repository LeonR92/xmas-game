import type { ActionDraft, Category, ClientAction, JudgeResult, StateView } from '~/types/game'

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
  const { formatNumber } = useFormat()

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

  // ---- announcements for the live region (R20). Song data only after the reveal. --------------
  function categoryName(category: string | null) {
    return category ? $i18n.t(`categories.${category}`) : ''
  }

  function describe(previous: StateView | null, next: StateView): string | null {
    const turnChanged = previous === null || previous.turn !== next.turn
    const phaseChanged = previous === null || previous.phase !== next.phase
    const nextRole = next.you.role
    const guesserName = next.players.find((p) => p.seat === next.guesser)?.name ?? ''
    if (!turnChanged && !phaseChanged) return null
    switch (next.phase) {
      case 'roll':
        return nextRole === 'guesser'
          ? $i18n.t('announce.yourTurn')
          : $i18n.t('announce.turnOf', { name: guesserName })
      case 'blizzard_pick':
        return nextRole === 'dj'
          ? $i18n.t('announce.blizzardDj')
          : $i18n.t('announce.blizzardGuesser', { name: $i18n.t('roles.dj') })
      case 'betting':
        return $i18n.t('announce.category', {
          roll: formatNumber(next.last_roll ?? 0),
          category: categoryName(next.category),
        })
      case 'clip':
        return nextRole === 'guesser' ? $i18n.t('announce.clipStarted') : $i18n.t('announce.clipDj')
      case 'gift':
        return next.gift_card
          ? $i18n.t('announce.gift', {
              title: $i18n.t(`gift.cards.${next.gift_card}.title`),
              description: $i18n.t(`gift.cards.${next.gift_card}.description`),
            })
          : null
      case 'reveal': {
        const song = next.song
        if (!song) return null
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
    roll: () => act({ type: 'roll' }),
    bet: () => act({ type: 'bet', amount: 1 }),
    play: () => act({ type: 'play' }),
    nextStage: () => act({ type: 'next_stage' }),
    judge: (result: JudgeResult) => act({ type: 'judge', result }),
    nextSong: () => act({ type: 'next_song' }),
    continueTurn: () => act({ type: 'continue' }),
    chooseCategory: (category: Category) => act({ type: 'choose_category', category }),
    rematch: () => act({ type: 'rematch' }),
  }
}
