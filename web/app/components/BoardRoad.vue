<script setup lang="ts">
import type { PlayerView, SquareKind } from '~/types/game'
import { BOARD_HEIGHT, BOARD_SIZE, CELL, TREE_SQUARE, squarePosition } from '~/utils/board'
import { CATEGORY_STYLE, LEGEND_CATEGORIES } from '~/utils/categories'

const props = defineProps<{ squares: SquareKind[]; players: PlayerView[] }>()
const { t } = useI18n()
const { formatNumber } = useFormat()

// Show or hide the board. The player's choice is kept on the device. Without a choice the board
// folds into a summary when the space above the action dock is too small for it (Amendment A2).
const STORAGE_KEY = 'xmas-board'
function readChoice(): 'show' | 'hide' | null {
  try {
    const value = localStorage.getItem(STORAGE_KEY)
    return value === 'show' || value === 'hide' ? value : null
  } catch {
    return null
  }
}
const choice = ref<'show' | 'hide' | null>(readChoice())
const dockHeight = useState<number>('dock-height', () => 0)
const viewport = ref({ height: import.meta.client ? window.innerHeight : 800, rem: 16 })
// What the page shows above the board: names, a Double dip pill or an open legend change its height.
const panel = ref<HTMLElement | null>(null)
const above = ref(0)
let observer: ResizeObserver | undefined
function measure() {
  const rect = panel.value?.getBoundingClientRect()
  above.value = Math.round((rect?.top ?? 0) - (document.getElementById('main')?.getBoundingClientRect().top ?? 0))
  viewport.value = { height: window.innerHeight, rem: Number.parseFloat(getComputedStyle(document.documentElement).fontSize) || 16 }
}
onMounted(() => {
  measure()
  window.addEventListener('resize', measure)
  if (typeof ResizeObserver === 'undefined' || !panel.value?.closest('#main')) return
  observer = new ResizeObserver(measure)
  observer.observe(panel.value.closest('#main')!)
})
onBeforeUnmount(() => {
  window.removeEventListener('resize', measure)
  observer?.disconnect()
})
// The header and the gaps around the board take 4.5rem. A board narrower than 14rem is not readable.
const AROUND_BOARD = 4.5
const MIN_BOARD_WIDTH = 14
const DEFAULT_ABOVE = 10.5
const tooSmall = computed(() => {
  const { height, rem } = viewport.value
  const space = height - dockHeight.value - (above.value || DEFAULT_ABOVE * rem) - AROUND_BOARD * rem
  return space < (MIN_BOARD_WIDTH * rem * BOARD_HEIGHT) / 100
})
const legendOpen = ref(false)
// An open legend keeps the board open. Folding would hide the legend, make room again and repeat without end.
const compact = computed(() => (choice.value ? choice.value === 'hide' : tooSmall.value && !legendOpen.value))

// The player asked for the board on a small screen: show it at full width and let the page scroll.
const fullWidth = computed(() => choice.value === 'show' && tooSmall.value)

function toggleBoard() {
  choice.value = compact.value ? 'show' : 'hide'
  try {
    localStorage.setItem(STORAGE_KEY, choice.value)
  } catch {
    /* the choice still applies for this visit */
  }
}

function where(player: PlayerView): string {
  return player.position === 0 ? t('board.start') : formatNumber(player.position)
}

const pct = (x: number, y: number) => ({
  left: `${x}%`,
  top: `${(y / BOARD_HEIGHT) * 100}%`,
})

const road = computed(() => {
  const points = Array.from({ length: TREE_SQUARE }, (_, i) => squarePosition(i))
  const tree = squarePosition(TREE_SQUARE)
  return [...points, tree].map((p, i) => `${i === 0 ? 'M' : 'L'}${p.x.toFixed(2)} ${p.y.toFixed(2)}`).join(' ')
})

const squareList = computed(() =>
  Array.from({ length: BOARD_SIZE }, (_, i) => ({ index: i, kind: (props.squares[i] ?? 'song') as SquareKind, ...squarePosition(i) })),
)

function playerText(player: PlayerView): string {
  if (player.position === 0) return t('board.playerAtStart', { name: player.name, start: t('board.start') })
  return t('board.playerAt', {
    name: player.name,
    square: formatNumber(player.position),
    total: formatNumber(TREE_SQUARE),
    category: t(`categories.${player.square_category}`),
  })
}

const PIECE_WIDTH = 13
function piecePlace(player: PlayerView) {
  const base = squarePosition(player.position)
  const together = props.players.every((p) => p.position === player.position)
  // Pieces stand above their square, so the number or the Start label stays readable.
  let x = base.x + (player.seat === 0 ? -CELL * 0.08 : CELL * 0.08)
  if (together) {
    // Side by side with a gap, moved as a pair so neither leaves the board.
    const half = PIECE_WIDTH / 2 + 0.8
    const left = Math.max(base.x - half, PIECE_WIDTH / 2 + 0.5)
    x = player.seat === 0 ? left : left + PIECE_WIDTH + 1.6
  }
  return { x, y: base.y - CELL * 0.68 }
}
</script>

<template>
  <section aria-labelledby="board-title">
    <h2 id="board-title" class="sr-only">{{ $t('board.title') }}</h2>
    <ul data-testid="board-players" class="sr-only">
      <li v-for="player in players" :key="player.seat" :data-testid="`board-player-${player.seat}`">{{ playerText(player) }}</li>
    </ul>
    <div class="mb-1 flex items-center justify-between gap-2">
      <UButton
        v-if="!compact"
        data-testid="legend-toggle"
        color="neutral"
        variant="ghost"
        size="md"
        class="min-h-11 px-0 text-ink-muted"
        aria-controls="board-legend"
        :aria-expanded="legendOpen"
        :label="$t('board.legend')"
        :trailing-icon="legendOpen ? 'i-heroicons-chevron-up' : 'i-heroicons-chevron-down'"
        @click="legendOpen = !legendOpen"
      />
      <span v-else />
      <slot name="actions" />
      <UButton
        data-testid="board-toggle"
        color="neutral"
        variant="ghost"
        size="md"
        class="min-h-11 px-0 text-ink-muted"
        aria-controls="board-panel"
        :aria-expanded="!compact"
        :label="compact ? $t('board.show') : $t('board.hide')"
        :icon="compact ? 'i-heroicons-eye' : 'i-heroicons-eye-slash'"
        @click="toggleBoard"
      />
    </div>
    <ul v-show="legendOpen && !compact" id="board-legend" class="mb-2 grid grid-cols-2 gap-x-3 gap-y-1 text-sm">
      <li v-for="category in LEGEND_CATEGORIES" :key="category" :data-testid="`legend-${category}`" class="flex items-center gap-2" :class="CATEGORY_STYLE[category].text">
        <UIcon :name="CATEGORY_STYLE[category].icon" class="size-5 shrink-0" aria-hidden="true" />
        <span class="text-ink">{{ $t(`categories.${category}`) }}</span>
      </li>
    </ul>
    <div id="board-panel" ref="panel">
    <p v-if="compact" data-testid="board-summary" aria-hidden="true" class="flex flex-wrap items-center gap-x-4 gap-y-1 rounded-xl border border-default bg-surface-raised px-4 py-3">
      <template v-for="(player, i) in players" :key="player.seat">
        <span v-if="i > 0" class="hidden sm:inline">{{ ' · ' }}</span>
        <span class="inline-flex items-center gap-2">
          <SleighArt v-if="player.seat === 0" class="h-5 w-8 shrink-0" />
          <ReindeerArt v-else class="h-5 w-6 shrink-0" />
          <span class="font-bold">{{ `${player.name} ${where(player)}` }}</span>
        </span>
      </template>
    </p>
    <div v-else data-testid="board-visual" aria-hidden="true" class="@container relative w-full overflow-hidden rounded-xl border border-default bg-(--ground)" :style="{ aspectRatio: `100 / ${BOARD_HEIGHT}`, width: fullWidth ? '100%' : `min(100%, max(${MIN_BOARD_WIDTH}rem, calc((100dvh - var(--dock-h, 0px) - ${above}px - ${AROUND_BOARD}rem) * ${100 / BOARD_HEIGHT})))`, marginInline: 'auto' }">
      <VillageArt />
      <svg class="absolute inset-0 size-full" :viewBox="`0 0 100 ${BOARD_HEIGHT}`" preserveAspectRatio="none" aria-hidden="true" focusable="false">
        <path :d="road" fill="none" class="stroke-(--road-edge)" stroke-width="13" stroke-linecap="round" stroke-linejoin="round" />
        <path :d="road" fill="none" class="stroke-(--road)" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" />
        <path :d="road" fill="none" class="stroke-ink" stroke-opacity="0.45" stroke-width="1" stroke-dasharray="2 3" stroke-linecap="round" />
      </svg>
      <template v-for="square in squareList" :key="square.index">
        <div
          v-if="square.index < TREE_SQUARE"
          :data-testid="`square-${square.index}`"
          class="absolute flex -translate-x-1/2 -translate-y-1/2 flex-col items-center justify-center rounded-full border-2 bg-surface"
          :class="square.index === 0 ? 'border-ink' : CATEGORY_STYLE[square.kind].border"
          :style="{ ...pct(square.x, square.y), width: '13.4%', aspectRatio: '1' }"
        >
          <PresentArt v-if="square.kind === 'gift_box'" class="size-[50%]" />
          <UIcon v-else :name="square.index === 0 ? CATEGORY_STYLE.start.icon : CATEGORY_STYLE[square.kind].icon" class="size-[46%]" :class="CATEGORY_STYLE[square.kind].text" />
          <span :data-testid="square.index === 0 ? 'start-label' : undefined" class="leading-none text-ink" :style="{ fontSize: square.index === 0 ? '3.2cqw' : '4.2cqw' }">{{ square.index === 0 ? $t('board.start') : formatNumber(square.index) }}</span>
        </div>
        <div v-else :data-testid="`square-${square.index}`" class="absolute -translate-x-1/2 -translate-y-1/2" :style="{ ...pct(square.x, square.y + 8), width: '18%' }">
          <TreeArt class="w-full" />
        </div>
      </template>
      <div
        v-for="player in players"
        :key="player.seat"
        :data-testid="`piece-${player.seat}`"
        class="absolute z-10 flex w-[13%] -translate-x-1/2 -translate-y-1/2 flex-col items-center motion-safe:transition-transform motion-safe:duration-500"
        :style="pct(piecePlace(player).x, piecePlace(player).y)"
      >
        <SleighArt v-if="player.seat === 0" class="w-full drop-shadow" />
        <ReindeerArt v-else class="w-[75%] drop-shadow" />
        <span class="max-w-full truncate rounded bg-ink px-1 font-bold leading-tight text-surface" style="font-size: 3.4cqw">{{ player.name }}</span>
      </div>
    </div>
    </div>
  </section>
</template>
