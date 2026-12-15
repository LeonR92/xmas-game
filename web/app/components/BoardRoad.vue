<script setup lang="ts">
import type { PlayerView, SquareKind } from '~/types/game'
import { BOARD_HEIGHT, BOARD_SIZE, CELL, TREE_SQUARE, squarePosition } from '~/utils/board'
import { CATEGORY_STYLE, LEGEND_CATEGORIES } from '~/utils/categories'

const props = defineProps<{ squares: SquareKind[]; players: PlayerView[] }>()
const { t } = useI18n()
const { formatNumber } = useFormat()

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
  Array.from({ length: BOARD_SIZE }, (_, i) => ({ index: i, kind: (props.squares[i] ?? 'artist') as SquareKind, ...squarePosition(i) })),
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

function piecePlace(player: PlayerView) {
  const base = squarePosition(player.position)
  const together = props.players.every((p) => p.position === player.position)
  // Pieces stand above their square, so the number or the Start label stays readable.
  const shift = together ? (player.seat === 0 ? -CELL * 0.2 : CELL * 0.2) : player.seat === 0 ? -CELL * 0.08 : CELL * 0.08
  return { x: base.x + shift, y: base.y - CELL * 0.62 }
}
</script>

<template>
  <section class="rounded-2xl border border-default bg-surface-raised p-3" aria-labelledby="board-title">
    <h2 id="board-title" class="sr-only">{{ $t('board.title') }}</h2>
    <ul data-testid="board-players" class="sr-only">
      <li v-for="player in players" :key="player.seat" :data-testid="`board-player-${player.seat}`">{{ playerText(player) }}</li>
    </ul>
    <div data-testid="board-visual" aria-hidden="true" class="@container relative w-full overflow-hidden rounded-xl bg-primary-950/50" :style="{ aspectRatio: `100 / ${BOARD_HEIGHT}`, width: `min(100%, max(15rem, calc((100dvh - var(--dock-h, 0px) - 15rem) * ${100 / BOARD_HEIGHT})))`, marginInline: 'auto' }">
      <VillageArt />
      <svg class="absolute inset-0 size-full" :viewBox="`0 0 100 ${BOARD_HEIGHT}`" preserveAspectRatio="none" aria-hidden="true" focusable="false">
        <path :d="road" fill="none" class="stroke-ink" stroke-opacity="0.22" stroke-width="13" stroke-linecap="round" stroke-linejoin="round" />
        <path :d="road" fill="none" class="stroke-ink-muted" stroke-opacity="0.4" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" />
        <path :d="road" fill="none" class="stroke-ink" stroke-opacity="0.5" stroke-width="1" stroke-dasharray="2 3" stroke-linecap="round" />
      </svg>
      <template v-for="square in squareList" :key="square.index">
        <div
          v-if="square.index < TREE_SQUARE"
          :data-testid="`square-${square.index}`"
          class="absolute flex -translate-x-1/2 -translate-y-1/2 flex-col items-center justify-center rounded-lg border-2 bg-surface"
          :class="square.index === 0 ? 'border-ink' : CATEGORY_STYLE[square.kind].border"
          :style="{ ...pct(square.x, square.y), width: '11.6%', aspectRatio: '1' }"
        >
          <PresentArt v-if="square.kind === 'gift_box'" class="size-[56%]" />
          <UIcon v-else :name="square.index === 0 ? CATEGORY_STYLE.start.icon : CATEGORY_STYLE[square.kind].icon" class="size-[46%]" :class="CATEGORY_STYLE[square.kind].text" />
          <span :data-testid="square.index === 0 ? 'start-label' : undefined" class="leading-none text-ink" style="font-size: 3cqw">{{ square.index === 0 ? $t('board.start') : formatNumber(square.index) }}</span>
        </div>
        <div v-else :data-testid="`square-${square.index}`" class="absolute -translate-x-1/2 -translate-y-1/2" :style="{ ...pct(square.x - 4, square.y - 2), width: '24%' }">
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
        <span class="max-w-full truncate rounded bg-ink px-1 font-bold leading-tight text-surface" style="font-size: 2.6cqw">{{ player.name }}</span>
      </div>
    </div>
    <details class="mt-2">
      <summary class="flex min-h-11 cursor-pointer items-center text-sm text-ink-muted">{{ $t('board.legend') }}</summary>
    <ul class="mt-1 grid grid-cols-2 gap-x-3 gap-y-1 text-sm">
      <li v-for="category in LEGEND_CATEGORIES" :key="category" :data-testid="`legend-${category}`" class="flex items-center gap-2" :class="CATEGORY_STYLE[category].text">
        <UIcon :name="CATEGORY_STYLE[category].icon" class="size-5 shrink-0" aria-hidden="true" />
        <span class="text-ink">{{ $t(`categories.${category}`) }}</span>
      </li>
    </ul>
    </details>
  </section>
</template>
