import { afterEach, beforeEach, vi } from 'vitest'
import { clearNuxtState } from '#app'

// The board comes from the backend in production. Tests serve the same fixed layout.
vi.mock('~/services/boardService', async () => {
  const { BOARD } = await import('./board')
  return { fetchBoard: async () => BOARD }
})

beforeEach(() => {
  localStorage.clear()
  document.documentElement.removeAttribute('data-theme')
  clearNuxtState()
})

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})
