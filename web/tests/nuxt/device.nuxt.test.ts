import { describe, expect, it, vi } from 'vitest'
import { clearNuxtState } from '#app'
import { useFormat } from '~/composables/useFormat'
import { byId, mountApp, openGame, push, settle, t } from '../support/harness'
import { clip, makeState, reveal } from '../support/states'
import { useAnnouncer } from '#imports'
import { useLanguage } from '~/composables/useLanguage'
import { useTheme } from '~/composables/useTheme'
import { RULES } from '~/utils/rules'

function setVisibility(state: 'visible' | 'hidden') {
  Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => state })
  document.dispatchEvent(new Event('visibilitychange'))
}

function installWakeLock(request: ReturnType<typeof vi.fn>) {
  Object.defineProperty(navigator, 'wakeLock', { configurable: true, value: { request } })
}

function sentinel() {
  const listeners: Array<() => void> = []
  return {
    released: false,
    release: vi.fn(async function (this: any) {
      this.released = true
    }),
    addEventListener: (_: string, fn: () => void) => listeners.push(fn),
  }
}

describe('Wake Lock (T49, R15 device behavior, G31)', () => {
  it('requests the lock while a game runs', async () => {
    const lock = sentinel()
    const request = vi.fn().mockResolvedValue(lock)
    installWakeLock(request)
    await openGame(clip('guesser'))
    expect(request).toHaveBeenCalledWith('screen')
  })

  it('releases when the page is hidden and requests again when visible', async () => {
    const first = sentinel()
    const second = sentinel()
    const request = vi.fn().mockResolvedValueOnce(first).mockResolvedValueOnce(second)
    installWakeLock(request)
    await openGame(clip('guesser'))
    setVisibility('hidden')
    await settle()
    expect(first.release).toHaveBeenCalled()
    setVisibility('visible')
    await settle()
    expect(request).toHaveBeenCalledTimes(2)
  })

  it('releases the lock at game over and does not request it again', async () => {
    const lock = sentinel()
    const request = vi.fn().mockResolvedValue(lock)
    installWakeLock(request)
    const { socket } = await openGame(clip('guesser'))
    await push(socket, makeState({ phase: 'game_over', winner: 0, allowed_actions: ['rematch'] }))
    expect(lock.release).toHaveBeenCalled()
    setVisibility('visible')
    await settle()
    expect(request).toHaveBeenCalledTimes(1)
  })

  it('does not crash when the request is rejected', async () => {
    installWakeLock(vi.fn().mockRejectedValue(new DOMException('denied', 'NotAllowedError')))
    const { wrapper } = await openGame(clip('guesser'))
    await settle()
    expect(byId(wrapper, 'listening').exists()).toBe(true)
  })

  it('does not crash when the API is not supported', async () => {
    Object.defineProperty(navigator, 'wakeLock', { configurable: true, value: undefined })
    const { wrapper } = await openGame(clip('guesser'))
    expect(byId(wrapper, 'listening').exists()).toBe(true)
  })

  it('does not request the lock in the lobby', async () => {
    const request = vi.fn().mockResolvedValue(sentinel())
    installWakeLock(request)
    await openGame(makeState({ phase: 'waiting', turn: 0, guesser: null, dj: null, allowed_actions: [], you: { seat: 0, role: null } }))
    expect(request).not.toHaveBeenCalled()
  })
})

describe('themes (T52, T53, R18)', () => {
  it('uses Bordeaux Christmas on first load with empty storage', async () => {
    await mountApp('/')
    expect(document.documentElement.getAttribute('data-theme')).toBe('bordeaux')
    expect(useTheme().theme.value).toBe('bordeaux')
  })

  it('applies a picked theme at once, keeps it, and uses it after a reload', async () => {
    const wrapper = await mountApp('/')
    await byId(wrapper, 'settings-button').trigger('click')
    await byId(wrapper, 'theme-option-candy').setValue(true)
    expect(document.documentElement.getAttribute('data-theme')).toBe('candy')
    expect(localStorage.getItem('xmas-theme')).toBe('candy')
    // reload: state is gone, storage stays
    clearNuxtState()
    document.documentElement.removeAttribute('data-theme')
    await mountApp('/')
    expect(document.documentElement.getAttribute('data-theme')).toBe('candy')
  })

  it.each(['hotpink', '', '{"a":1}', 'CANDY'])('falls back to Bordeaux for a corrupt stored value %j', async (value) => {
    localStorage.setItem('xmas-theme', value)
    await mountApp('/')
    expect(document.documentElement.getAttribute('data-theme')).toBe('bordeaux')
  })

  it('offers exactly the four themes with names', async () => {
    const wrapper = await mountApp('/')
    await byId(wrapper, 'settings-button').trigger('click')
    for (const id of ['bordeaux', 'pine', 'candy', 'neon']) {
      expect(byId(wrapper, `theme-option-${id}`).exists()).toBe(true)
    }
    expect(wrapper.text()).toContain(t('settings.themes.bordeaux'))
  })
})

describe('languages (T56, T57, R19)', () => {
  function browserLanguages(list: string[]) {
    vi.spyOn(navigator, 'languages', 'get').mockReturnValue(list)
    vi.spyOn(navigator, 'language', 'get').mockReturnValue(list[0] ?? '')
  }

  it.each([
    [['de-DE'], 'de'],
    [['de-AT'], 'de'],
    [['en-GB'], 'en'],
    [['hu-HU'], 'hu'],
    [['fr-FR'], 'en'],
    [[], 'en'],
    [['xx'], 'en'],
  ])('first load with %j shows %s', async (languages, expected) => {
    browserLanguages(languages)
    await mountApp('/')
    expect(useLanguage().locale.value).toBe(expected)
    expect(document.documentElement.getAttribute('lang')).toBe(expected)
  })

  it('shows all text in Hungarian after the player picks it, and keeps the choice', async () => {
    browserLanguages(['en-GB'])
    const wrapper = await mountApp('/')
    await byId(wrapper, 'settings-button').trigger('click')
    await byId(wrapper, 'lang-option-hu').setValue(true)
    await settle()
    expect(wrapper.text()).toContain('Új szoba')
    expect(wrapper.text()).not.toContain('New room')
    expect(localStorage.getItem('xmas-lang')).toBe('hu')
    clearNuxtState()
    await mountApp('/')
    expect(useLanguage().locale.value).toBe('hu')
  })

  it('a stored language wins over the browser language', async () => {
    browserLanguages(['de-DE'])
    localStorage.setItem('xmas-lang', 'hu')
    await mountApp('/')
    expect(useLanguage().locale.value).toBe('hu')
  })

  it('ignores a corrupt stored language and uses the browser language', async () => {
    browserLanguages(['de-DE'])
    localStorage.setItem('xmas-lang', 'klingon')
    await mountApp('/')
    expect(useLanguage().locale.value).toBe('de')
  })

  it('keeps title, artist and year unchanged in Hungarian and Hungarian number format (R19)', async () => {
    localStorage.setItem('xmas-lang', 'hu')
    const { wrapper } = await openGame(reveal('guesser'))
    expect(byId(wrapper, 'reveal-title').text()).toBe('Africa')
    expect(byId(wrapper, 'reveal-artist').text()).toBe('Toto')
    expect(byId(wrapper, 'reveal-year').text()).toBe('1982')
    const { formatNumber } = useFormat()
    expect(formatNumber(1234.5)).toBe('1234,5')
    localStorage.setItem('xmas-lang', 'de')
    clearNuxtState()
    await mountApp('/')
    expect(useFormat().formatNumber(1234.5)).toBe('1.234,5')
  })
})

describe('live region announcements (T61, T82, R20)', () => {
  const said = () => useAnnouncer().message.value

  it('has a polite live region in the app', async () => {
    const wrapper = await mountApp('/')
    const region = byId(wrapper, 'live-region')
    expect(region.attributes('aria-live')).toBe('polite')
    expect(region.attributes('role')).toBe('status')
  })

  it('announces the turn change to guesser and DJ', async () => {
    const { socket, wrapper } = await openGame(clip('guesser'))
    expect(said()).toBe(t('announce.yourTurn'))
    await push(socket, makeState({ turn: 2, guesser: 1, dj: 0, you: { seat: 0, role: 'dj' }, allowed_actions: [] }))
    expect(said()).toContain('Ben')
    expect(said()).toContain(t('announce.turnOf').replace('{name}', 'Ben'))
    expect(byId(wrapper, 'live-region').text()).toBe(said())
  })

  it('does not repeat the announcement when the same state arrives again', async () => {
    const { socket } = await openGame(clip('guesser'))
    useAnnouncer().message.value = ''
    await push(socket, clip('guesser'))
    expect(said()).toBe('')
  })

  it('announces the turn without song data on both devices', async () => {
    for (const role of ['guesser', 'dj'] as const) {
      await openGame(clip(role))
      for (const secret of ['Africa', 'Toto', '1982']) expect(said()).not.toContain(secret)
    }
  })

  it('announces the gift card with its title and text (G11)', async () => {
    const { socket } = await openGame(clip('guesser'))
    await push(socket, makeState({ phase: 'gift', gift_card: 'encore', allowed_actions: ['continue'] }))
    expect(said()).toContain(t('gift.cards.encore.title'))
    expect(said()).toContain(t('gift.cards.encore.description'))
  })

  it('announces the sleigh boost text with the number from the rules constant', async () => {
    const { socket } = await openGame(clip('guesser'))
    await push(socket, makeState({ phase: 'gift', gift_card: 'sleigh_boost', allowed_actions: ['continue'] }))
    expect(said()).toContain(t('gift.cards.sleigh_boost.title'))
    expect(said()).toContain(String(RULES.sleighBoost))
  })

  it('announces the reveal with the song for both players', async () => {
    const { socket } = await openGame(clip('guesser'))
    await push(socket, reveal('guesser'))
    expect(said()).toContain('Africa')
    expect(said()).toContain('Toto')
    expect(said()).toContain('1982')
    expect(said()).toContain(t('reveal.results.both'))
  })
})
