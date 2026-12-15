import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from '~/services/apiError'
import { fetchSummary } from '~/services/reviewService'
import { fetchSongs, patchSong } from '~/services/songService'
import type { ReviewSong, SongPage } from '../../app/types/review'
import { FakePlayer } from '../support/fakeYoutube'
import { byId, mountApp, settle, t } from '../support/harness'
import { SONGS, song } from '../support/review'

vi.mock('~/services/reviewService', () => ({ fetchSummary: vi.fn() }))
vi.mock('~/services/songService', () => ({ fetchSongs: vi.fn(), patchSong: vi.fn() }))

const summary = vi.mocked(fetchSummary)
const list = vi.mocked(fetchSongs)
const patch = vi.mocked(patchSong)
const PASS = 'letmein'

function page(items: ReviewSong[] = SONGS): SongPage {
  return { total: items.length, items }
}

beforeEach(() => {
  sessionStorage.clear()
  summary.mockReset().mockResolvedValue({ total: 5, by_status: { needs_check: 2, unreviewed: 1, broken: 1, good: 1 } })
  list.mockReset().mockImplementation(async () => page())
  patch.mockReset().mockImplementation(async (_pass, id, change) => ({ ...(SONGS.find((s) => s.id === id) ?? song(id)), ...change }))
})

async function login(wrapper: Awaited<ReturnType<typeof mountApp>>, pass = PASS) {
  await byId(wrapper, 'passphrase-input').setValue(pass)
  await byId(wrapper, 'login-button').trigger('click')
  await settle()
}

async function openList() {
  const wrapper = await mountApp('/review', { attach: true })
  await login(wrapper)
  return wrapper
}

describe('review login (R15, G29)', () => {
  it('shows a login form with a visible label and no list before login', async () => {
    const wrapper = await mountApp('/review')
    expect(wrapper.find('label[for="passphrase"]').text()).toBe(t('review.passphrase'))
    expect(byId(wrapper, 'passphrase-input').attributes('type')).toBe('password')
    expect(byId(wrapper, 'review-list').exists()).toBe(false)
    expect(list).not.toHaveBeenCalled()
  })

  it('403 shows "Wrong passphrase", keeps the field and stores nothing', async () => {
    summary.mockRejectedValue(new ApiError('forbidden', 403))
    const wrapper = await mountApp('/review')
    await login(wrapper, 'nope')
    expect(byId(wrapper, 'login-error').text()).toBe(t('review.errors.wrong'))
    expect((byId(wrapper, 'passphrase-input').element as HTMLInputElement).value).toBe('nope')
    expect(sessionStorage.length).toBe(0)
    expect(localStorage.length).toBe(0)
    expect(list).not.toHaveBeenCalled()
  })

  it('429 shows a wait message and keeps the field', async () => {
    summary.mockRejectedValue(new ApiError('too_many', 429))
    const wrapper = await mountApp('/review')
    await login(wrapper, 'again')
    expect(byId(wrapper, 'login-error').text()).toBe(t('review.errors.wait'))
    expect((byId(wrapper, 'passphrase-input').element as HTMLInputElement).value).toBe('again')
  })

  it('404 says the review is switched off, and a network error says so', async () => {
    summary.mockRejectedValueOnce(new ApiError('not_found', 404))
    const wrapper = await mountApp('/review')
    await login(wrapper)
    expect(byId(wrapper, 'login-error').text()).toBe(t('review.errors.off'))
    summary.mockRejectedValueOnce(new ApiError('network', 0))
    await byId(wrapper, 'login-button').trigger('click')
    await settle()
    expect(byId(wrapper, 'login-error').text()).toBe(t('errors.network'))
  })

  it('success sends the passphrase to the service, keeps it in sessionStorage only and shows the list', async () => {
    const wrapper = await openList()
    expect(summary).toHaveBeenCalledWith(PASS)
    expect(sessionStorage.getItem('xmas-review-pass')).toBe(PASS)
    expect(localStorage.length).toBe(0)
    expect(byId(wrapper, 'review-list').exists()).toBe(true)
    expect(byId(wrapper, 'passphrase-input').exists()).toBe(false)
    expect(list.mock.calls[0]![0]).toBe(PASS)
  })

  it('stays logged in for the tab after a reload (sessionStorage)', async () => {
    sessionStorage.setItem('xmas-review-pass', PASS)
    const wrapper = await mountApp('/review')
    expect(byId(wrapper, 'review-list').exists()).toBe(true)
  })

  it('goes back to the login when the list answers 403', async () => {
    sessionStorage.setItem('xmas-review-pass', 'stale')
    list.mockRejectedValue(new ApiError('forbidden', 403))
    const wrapper = await mountApp('/review')
    expect(byId(wrapper, 'passphrase-input').exists()).toBe(true)
    expect(sessionStorage.getItem('xmas-review-pass')).toBeNull()
    expect(byId(wrapper, 'login-error').text()).toBe(t('review.errors.wrong'))
  })

  it('never puts the passphrase in the URL', async () => {
    await openList()
    expect(window.location.href).not.toContain(PASS)
    expect(useRoute().fullPath).not.toContain(PASS)
  })

  it('asks search engines not to index the page', async () => {
    await mountApp('/review')
    await vi.waitFor(() => expect(document.head.querySelector('meta[name="robots"]')?.getAttribute('content')).toContain('noindex'))
  })
})

describe('review list (T48 frontend)', () => {
  it('shows the songs in the order the server returned them, with all facts', async () => {
    const wrapper = await openList()
    const rows = wrapper.findAll('[data-testid^="row-"][data-song]')
    expect(rows.map((r) => r.attributes('data-song'))).toEqual(['1', '2', '3', '4', '5'])
    const first = rows[0]!
    expect(first.text()).toContain('Artist 1')
    expect(first.text()).toContain('Title 1')
    expect(first.text()).toContain('1985')
    expect(first.text()).toContain('mid')
    expect(first.text()).toContain('31')
    expect(byId(first, 'status-1').text()).toContain(t('review.statuses.needs_check'))
    expect(byId(wrapper, 'status-5').text()).toContain(t('review.statuses.good'))
  })

  it('shows the pipeline reasons in a quiet line', async () => {
    const wrapper = await openList()
    const reasons = byId(wrapper, 'reasons-1').text()
    expect(reasons).toContain(t('review.reasons.yearMismatch').replace('{list}', '1985').replace('{mb}', '1984'))
    expect(reasons).toContain(t('review.reasons.confidence').replace('{value}', t('review.values.low')))
    expect(reasons).toContain(t('review.reasons.embed').replace('{value}', 'ok'))
    expect(byId(wrapper, 'reasons-3').exists()).toBe(false)
  })

  it('shows counts per status', async () => {
    const wrapper = await openList()
    const bar = byId(wrapper, 'review-summary').text()
    expect(bar).toContain('5')
    for (const s of ['needs_check', 'unreviewed', 'broken', 'good']) expect(bar).toContain(t(`review.statuses.${s}`))
    expect(byId(wrapper, 'count-needs_check').text()).toContain('2')
  })

  it('has a loading, an empty and an error state with retry', async () => {
    sessionStorage.setItem('xmas-review-pass', PASS)
    let resolve!: (p: SongPage) => void
    list.mockReturnValueOnce(new Promise((r) => (resolve = r)))
    const wrapper = await mountApp('/review')
    expect(byId(wrapper, 'review-loading').exists()).toBe(true)
    resolve(page([]))
    await settle()
    expect(byId(wrapper, 'review-empty').text()).toBe(t('review.empty'))

    list.mockRejectedValueOnce(new ApiError('network', 0))
    await byId(wrapper, 'search-input').setValue('x')
    await settle()
    await vi.waitFor(() => expect(byId(wrapper, 'review-error').exists()).toBe(true))
    await byId(wrapper, 'review-retry').trigger('click')
    await settle()
    expect(byId(wrapper, 'review-error').exists()).toBe(false)
  })

  it('keeps the current rows while the next request runs', async () => {
    const wrapper = await openList()
    list.mockReturnValueOnce(new Promise(() => undefined))
    await byId(wrapper, 'status-filter-broken').trigger('click')
    expect(wrapper.findAll('[data-song]').length).toBeGreaterThan(0)
  })
})

describe('filters live in the URL (T48, Back works)', () => {
  it('reads status, search and page from the URL on load', async () => {
    sessionStorage.setItem('xmas-review-pass', PASS)
    await mountApp('/review?status=broken&q=abba&page=2')
    expect(list).toHaveBeenCalledWith(PASS, { status: 'broken', q: 'abba', offset: 50, limit: 50 })
  })

  it('writes the status and the search into the query and asks the service again', async () => {
    const wrapper = await openList()
    await byId(wrapper, 'status-filter-needs_check').trigger('click')
    await settle()
    expect(useRoute().query.status).toBe('needs_check')
    expect(list).toHaveBeenLastCalledWith(PASS, { status: 'needs_check', q: '', offset: 0, limit: 50 })
    expect(byId(wrapper, 'status-filter-needs_check').attributes('aria-pressed')).toBe('true')
    await byId(wrapper, 'search-input').setValue('toto')
    await vi.waitFor(() => expect(useRoute().query.q).toBe('toto'))
    expect(list).toHaveBeenLastCalledWith(PASS, { status: 'needs_check', q: 'toto', offset: 0, limit: 50 })
    await byId(wrapper, 'status-filter-all').trigger('click')
    await settle()
    expect(useRoute().query.status).toBeUndefined()
  })

  it('pages with a limit of 50', async () => {
    list.mockImplementation(async () => ({ total: 120, items: SONGS }))
    const wrapper = await openList()
    expect(byId(wrapper, 'page-prev').attributes('disabled')).toBeDefined()
    await byId(wrapper, 'page-next').trigger('click')
    await settle()
    expect(useRoute().query.page).toBe('2')
    expect(list).toHaveBeenLastCalledWith(PASS, { status: '', q: '', offset: 50, limit: 50 })
    expect(byId(wrapper, 'page-info').text()).toContain('51')
    expect(byId(wrapper, 'page-info').text()).toContain('100')
    expect(byId(wrapper, 'page-info').text()).toContain('120')
  })
})

describe('marking songs and editing the start time', () => {
  it('marks a song Good, blocks a double submit, updates the row and moves focus to the next row', async () => {
    const wrapper = await openList()
    let release!: () => void
    patch.mockImplementationOnce(
      (_p, id, change) => new Promise((r) => (release = () => r({ ...song(id), ...change }))),
    )
    const good = byId(wrapper, 'good-3')
    await good.trigger('click')
    await good.trigger('click')
    expect(patch).toHaveBeenCalledTimes(1)
    expect(patch).toHaveBeenCalledWith(PASS, 3, { review_status: 'good' })
    expect(good.attributes('disabled')).toBeDefined()
    expect(byId(wrapper, 'row-3').attributes('aria-busy')).toBe('true')
    release()
    await settle()
    expect(byId(wrapper, 'status-3').text()).toContain(t('review.statuses.good'))
    expect(document.activeElement?.getAttribute('data-testid')).toBe('play-4')
  })

  it('moves focus to the fallback link when the next song has no video ID', async () => {
    const wrapper = await openList()
    await byId(wrapper, 'good-1').trigger('click')
    await settle()
    expect(document.activeElement?.getAttribute('data-testid')).toBe('fallback-2')
  })

  it('marks a song Broken', async () => {
    const wrapper = await openList()
    await byId(wrapper, 'broken-3').trigger('click')
    await settle()
    expect(patch).toHaveBeenCalledWith(PASS, 3, { review_status: 'broken' })
    expect(byId(wrapper, 'status-3').text()).toContain(t('review.statuses.broken'))
  })

  it('keeps focus on the last row when the last song is marked', async () => {
    const wrapper = await openList()
    await byId(wrapper, 'good-5').trigger('click')
    await settle()
    expect(document.activeElement?.getAttribute('data-testid')).toBe('play-5')
  })

  it('edits the start time with a numeric input and saves whole seconds', async () => {
    const wrapper = await openList()
    await byId(wrapper, 'edit-start-3').trigger('click')
    const input = byId(wrapper, 'start-input-3')
    expect(input.attributes('inputmode')).toBe('numeric')
    expect((input.element as HTMLInputElement).value).toBe('33')
    await input.setValue('77')
    await byId(wrapper, 'save-start-3').trigger('click')
    await settle()
    expect(patch).toHaveBeenCalledWith(PASS, 3, { start_seconds: 77 })
    expect(byId(wrapper, 'row-3').text()).toContain('77')
    expect(byId(wrapper, 'start-input-3').exists()).toBe(false)
  })

  it.each(['-3', 'abc', '4.5', ''])('refuses the start time %j without asking the server (G30)', async (value) => {
    const wrapper = await openList()
    await byId(wrapper, 'edit-start-3').trigger('click')
    await byId(wrapper, 'start-input-3').setValue(value)
    await byId(wrapper, 'save-start-3').trigger('click')
    await settle()
    expect(patch).not.toHaveBeenCalled()
    expect(byId(wrapper, 'start-error-3').text()).toBe(t('review.errors.start_invalid'))
  })

  it('takes the current playback time of the player for the start time', async () => {
    const wrapper = await openList()
    await byId(wrapper, 'play-3').trigger('click')
    await settle()
    FakePlayer.last().seekTo(55.7, true)
    await byId(wrapper, 'edit-start-3').trigger('click')
    await byId(wrapper, 'use-time-3').trigger('click')
    expect((byId(wrapper, 'start-input-3').element as HTMLInputElement).value).toBe('55')
  })

  it('shows an error next to the row and lets the person retry', async () => {
    const wrapper = await openList()
    patch.mockRejectedValueOnce(new ApiError('network', 0))
    await byId(wrapper, 'good-3').trigger('click')
    await settle()
    expect(byId(wrapper, 'row-error-3').text()).toContain(t('errors.network'))
    expect(byId(wrapper, 'status-3').text()).toContain(t('review.statuses.unreviewed'))
    expect(byId(wrapper, 'row-error-4').exists()).toBe(false)
    await byId(wrapper, 'row-retry-3').trigger('click')
    await settle()
    expect(patch).toHaveBeenCalledTimes(2)
    expect(patch).toHaveBeenLastCalledWith(PASS, 3, { review_status: 'good' })
    expect(byId(wrapper, 'row-error-3').exists()).toBe(false)
    expect(byId(wrapper, 'status-3').text()).toContain(t('review.statuses.good'))
  })
})

describe('playing a song (one shared player)', () => {
  it('plays at the start time and uses the one player for the next song', async () => {
    const wrapper = await openList()
    await byId(wrapper, 'play-1').trigger('click')
    await settle()
    expect(FakePlayer.instances).toHaveLength(1)
    const player = FakePlayer.last()
    expect(player.options.videoId).toBe('vid1')
    expect(player.options.playerVars).toMatchObject({ start: 31 })
    await byId(wrapper, 'play-3').trigger('click')
    await settle()
    expect(FakePlayer.instances).toHaveLength(1)
    expect(JSON.stringify(player.callsOf('loadVideoById'))).toContain('vid3')
    expect(JSON.stringify(player.callsOf('loadVideoById'))).toContain('33')
  })

  it('shows the fallback link instead of Play when there is no video ID', async () => {
    const wrapper = await openList()
    expect(byId(wrapper, 'play-2').exists()).toBe(false)
    const link = byId(wrapper, 'fallback-2')
    expect(link.attributes('href')).toBe('https://music.youtube.com/search?q=song2')
    expect(link.attributes('target')).toBe('_blank')
  })
})
