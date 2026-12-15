import { describe, expect, it, vi } from 'vitest'
import { mountSuspended } from '@nuxt/test-utils/runtime'
import BoardRoad from '~/components/BoardRoad.vue'
import SvgArt from '~/components/SvgArt.vue'
import SleighArt from '~/components/art/SleighArt.vue'
import PresentArt from '~/components/art/PresentArt.vue'
import TreeArt from '~/components/art/TreeArt.vue'
import { byId, mountApp, openGame, t } from '../support/harness'
import type { SquareKind } from '../../app/types/game'
import { clip, makeState, player, reveal } from '../support/states'

const players = (a: number, b: number, ca: SquareKind = 'song', cb: SquareKind = 'start') => [
  player(0, 'Anna', a, ca),
  player(1, 'Ben', b, cb),
]
const squares: SquareKind[] = ['start', ...Array.from({ length: 29 }, (): SquareKind => 'song'), 'tree']

describe('board text alternative (T62, R20, G43)', () => {
  it('reads "Anna: square 12 of 30, Song"', async () => {
    const { wrapper } = await openGame(makeState({ players: players(12, 0, 'song', 'start') }))
    expect(byId(wrapper, 'board-player-0').text()).toBe('Anna: square 12 of 30, Song')
  })

  it('reads square 0 as Start', async () => {
    const { wrapper } = await openGame(makeState({ players: players(12, 0, 'song', 'start') }))
    expect(byId(wrapper, 'board-player-1').text()).toBe(`Ben: ${t('board.start')}`)
  })

  it('reads square 30 as the tree', async () => {
    const { wrapper } = await openGame(makeState({ players: players(30, 0, 'tree', 'start') }))
    expect(byId(wrapper, 'board-player-0').text()).toBe('Anna: square 30 of 30, Christmas tree')
  })

  it('uses the Hungarian template with the category name', async () => {
    localStorage.setItem('xmas-lang', 'hu')
    const { wrapper } = await openGame(makeState({ players: players(12, 0, 'song', 'start') }))
    expect(byId(wrapper, 'board-player-0').text()).toBe('Anna: 12. mező a 30-ból, Dal')
  })

  it('uses the German template', async () => {
    localStorage.setItem('xmas-lang', 'de')
    const { wrapper } = await openGame(makeState({ players: players(12, 0, 'song', 'start') }))
    expect(byId(wrapper, 'board-player-0').text()).toBe('Anna: Feld 12 von 30, Song')
  })

  it('hides the drawn board from screen readers so the text list is the alternative', async () => {
    const wrapper = await mountSuspended(BoardRoad, { props: { squares, players: players(3, 5) } })
    expect(wrapper.find('[data-testid="board-visual"]').attributes('aria-hidden')).toBe('true')
    expect(wrapper.find('[data-testid="board-players"]').attributes('aria-hidden')).toBeUndefined()
  })

  it('draws 31 squares with a text label for each of the three square kinds in the legend (T79)', async () => {
    const wrapper = await mountSuspended(BoardRoad, { props: { squares, players: players(0, 0, 'start', 'start') } })
    expect(wrapper.findAll('[data-testid^="square-"]')).toHaveLength(31)
    for (const category of ['song', 'christmas_bonus', 'gift_box']) {
      expect(wrapper.find(`[data-testid="legend-${category}"]`).text()).toContain(t(`categories.${category}`))
    }
  })

  it('shows a wrapped present on gift squares', async () => {
    const wrapper = await mountSuspended(BoardRoad, {
      props: { squares: squares.map((s, i): SquareKind => (i === 4 ? 'gift_box' : s)), players: players(0, 0, 'start', 'start') },
    })
    expect(wrapper.find('[data-testid="square-4"] [data-art="present"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="square-5"] [data-art="present"]').exists()).toBe(false)
  })

  it('shows the pieces: a sleigh and a reindeer with the player name', async () => {
    const wrapper = await mountSuspended(BoardRoad, { props: { squares, players: players(3, 3) } })
    expect(wrapper.find('[data-testid="piece-0"] [data-art="sleigh"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="piece-1"] [data-art="reindeer"]').exists()).toBe(true)
    expect(wrapper.find('[data-testid="piece-0"]').text()).toContain('Anna')
  })
})

describe('SVG text alternatives (T66, R20)', () => {
  it('gives an informative SVG an accessible name', async () => {
    const wrapper = await mountSuspended(PresentArt, { props: { label: 'A wrapped present' } })
    const svg = wrapper.find('svg')
    expect(svg.attributes('role')).toBe('img')
    expect(svg.attributes('aria-label')).toBe('A wrapped present')
    expect(svg.attributes('aria-hidden')).toBeUndefined()
  })

  it('hides a decorative SVG from screen readers', async () => {
    const wrapper = await mountSuspended(PresentArt)
    const svg = wrapper.find('svg')
    expect(svg.attributes('aria-hidden')).toBe('true')
    expect(svg.attributes('role')).toBeUndefined()
    expect(svg.attributes('focusable')).toBe('false')
  })

  it.each([
    ['sleigh', SleighArt],
    ['tree', TreeArt],
  ])('applies the same rule to the %s art', async (_name, component) => {
    const named = await mountSuspended(component as any, { props: { label: 'x' } })
    expect(named.find('svg').attributes('role')).toBe('img')
    const plain = await mountSuspended(component as any)
    expect(plain.find('svg').attributes('aria-hidden')).toBe('true')
  })

  it('names the Christmas tree on the game over screen', async () => {
    const { wrapper } = await openGame(makeState({ phase: 'game_over', winner: 0, allowed_actions: ['rematch'] }))
    const named = wrapper.findAll('svg[role="img"]')
    expect(named.length).toBeGreaterThan(0)
    expect(named[0]!.attributes('aria-label')).toBe(t('board.treeLabel'))
  })

  it.each([
    ['guesser clip', () => clip('guesser')],
    ['dj clip', () => clip('dj')],
    ['reveal', () => reveal('guesser')],
    ['gift', () => makeState({ phase: 'gift', gift_card: 'encore', allowed_actions: ['continue'] })],
  ])('every SVG in the %s screen is either named or hidden', async (_name, state) => {
    const { wrapper } = await openGame(state())
    for (const svg of wrapper.findAll('svg')) {
      const ok = svg.attributes('aria-hidden') === 'true' || svg.attributes('role') === 'img'
      expect(ok, svg.html().slice(0, 80)).toBe(true)
    }
  })

  it('SvgArt wrapper exists for custom drawings', async () => {
    const wrapper = await mountSuspended(SvgArt, { props: { label: 'Snowman' }, slots: { default: '<circle r="4" />' } })
    expect(wrapper.find('svg').attributes('aria-label')).toBe('Snowman')
  })
})

describe('collapsible board (A2, T68)', () => {
  const summary = (wrapper: { find: (s: string) => { text: () => string } }) => wrapper.find('[data-testid="board-summary"]').text()

  it('shows the board by default and hides it to a one-line summary with both positions', async () => {
    const wrapper = await mountSuspended(BoardRoad, { props: { squares, players: players(12, 9, 'song', 'song') } })
    const toggle = wrapper.find('[data-testid="board-toggle"]')
    expect(toggle.attributes('aria-expanded')).toBe('true')
    expect(toggle.attributes('aria-controls')).toBe('board-panel')
    expect(wrapper.find('[data-testid="board-visual"]').exists()).toBe(true)
    await toggle.trigger('click')
    expect(toggle.attributes('aria-expanded')).toBe('false')
    expect(wrapper.find('[data-testid="board-visual"]').exists()).toBe(false)
    expect(summary(wrapper)).toBe('Anna 12 · Ben 9')
    expect(toggle.text()).toBe(t('board.show'))
    expect(localStorage.getItem('xmas-board')).toBe('hide')
    await toggle.trigger('click')
    expect(wrapper.find('[data-testid="board-visual"]').exists()).toBe(true)
    expect(toggle.text()).toBe(t('board.hide'))
    expect(localStorage.getItem('xmas-board')).toBe('show')
  })

  it('reads square 0 as Start in the summary, localized', async () => {
    localStorage.setItem('xmas-board', 'hide')
    const wrapper = await mountSuspended(BoardRoad, { props: { squares, players: players(0, 9, 'start', 'song') } })
    expect(summary(wrapper)).toBe('Anna Start · Ben 9')
  })

  it('keeps the stored choice and ignores a corrupt value', async () => {
    localStorage.setItem('xmas-board', 'hide')
    const hidden = await mountSuspended(BoardRoad, { props: { squares, players: players(1, 2, 'song', 'song') } })
    expect(hidden.find('[data-testid="board-visual"]').exists()).toBe(false)
    localStorage.setItem('xmas-board', 'sideways')
    const shown = await mountSuspended(BoardRoad, { props: { squares, players: players(1, 2, 'song', 'song') } })
    expect(shown.find('[data-testid="board-visual"]').exists()).toBe(true)
  })

  it('has a legend toggle next to the board toggle, above the board', async () => {
    const wrapper = await mountSuspended(BoardRoad, { props: { squares, players: players(1, 2, 'song', 'song') } })
    const legend = wrapper.find('[data-testid="legend-toggle"]')
    expect(legend.attributes('aria-expanded')).toBe('false')
    await legend.trigger('click')
    expect(legend.attributes('aria-expanded')).toBe('true')
    const html = wrapper.html()
    expect(html.indexOf('data-testid="legend-toggle"')).toBeLessThan(html.indexOf('data-testid="board-visual"'))
  })
})

function reduceMotion(reduce: boolean) {
  vi.stubGlobal('matchMedia', (query: string) => ({
    matches: reduce && query.includes('prefers-reduced-motion'),
    media: query,
    addEventListener() {},
    removeEventListener() {},
    addListener() {},
    removeListener() {},
    onchange: null,
    dispatchEvent: () => false,
  }))
}

describe('reduced motion (T63, R20)', () => {
  it('shows falling snow by default', async () => {
    reduceMotion(false)
    const wrapper = await mountApp('/')
    expect(byId(wrapper, 'snow').exists()).toBe(true)
    expect(byId(wrapper, 'snow').attributes('aria-hidden')).toBe('true')
  })

  it('removes snow when the device asks for reduced motion', async () => {
    reduceMotion(true)
    const wrapper = await mountApp('/')
    expect(byId(wrapper, 'snow').exists()).toBe(false)
  })

  it('stops the cassette reels and the listening animation', async () => {
    reduceMotion(false)
    const moving = await openGame(clip('guesser'))
    expect(moving.wrapper.find('[data-testid="listening"] .animate-listen').exists()).toBe(true)
    reduceMotion(true)
    const calm = await openGame(clip('guesser'))
    expect(calm.wrapper.find('[data-testid="listening"] .animate-listen').exists()).toBe(false)
    expect(calm.wrapper.find('[data-testid="listening"]').exists()).toBe(true)
  })

  it('stops the card flip', async () => {
    reduceMotion(true)
    const gift = await openGame(makeState({ phase: 'gift', gift_card: 'encore', allowed_actions: ['continue'] }))
    expect(gift.wrapper.find('.animate-flip').exists()).toBe(false)
    expect(byId(gift.wrapper, 'gift-title').text()).toBe(t('gift.cards.encore.title'))
  })

  it('flips the card when motion is allowed', async () => {
    reduceMotion(false)
    const gift = await openGame(makeState({ phase: 'gift', gift_card: 'encore', allowed_actions: ['continue'] }))
    expect(gift.wrapper.find('.animate-flip').exists()).toBe(true)
  })

  it('spins the reels on the DJ deck while the clip plays, and not when reduced', async () => {
    reduceMotion(false)
    const moving = await openGame(clip('dj'))
    expect(moving.wrapper.findAll('.animate-reel')).toHaveLength(0)
    await byId(moving.wrapper, 'play-button').trigger('click')
    expect(moving.wrapper.findAll('.animate-reel')).toHaveLength(2)
    reduceMotion(true)
    const calm = await openGame(clip('dj'))
    await byId(calm.wrapper, 'play-button').trigger('click')
    expect(calm.wrapper.findAll('.animate-reel')).toHaveLength(0)
  })
})
