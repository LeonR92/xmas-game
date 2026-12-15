import { flushPromises } from '@vue/test-utils'
import { mountSuspended } from '@nuxt/test-utils/runtime'
import { afterEach, beforeEach, vi } from 'vitest'
import { useNuxtApp } from '#app'
import App from '~/app.vue'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { FakeWebSocket } from './fakeSocket'
import { FakePlayer, installFakeYouTube, removeFakeYouTube } from './fakeYoutube'
import type { StateView } from '../../app/types/game'

// The i18n module compiles locale JSON inside the Nuxt test environment, so read the raw file.
const en = JSON.parse(readFileSync(resolve(process.cwd(), 'i18n/locales/en.json'), 'utf8'))

// The fakes live here, not in the global setup file, so the test and the app share one module instance.
beforeEach(async () => {
  await useNuxtApp().$i18n.setLocale('en')
  FakeWebSocket.reset()
  FakePlayer.reset()
  vi.stubGlobal('WebSocket', FakeWebSocket)
  installFakeYouTube()
})

const mounted: Array<{ unmount: () => void }> = []

afterEach(() => {
  // Unmount the app of this test so its timers, sockets and listeners do not leak into the next one.
  for (const wrapper of mounted.splice(0)) wrapper.unmount()
  removeFakeYouTube()
})

/** English text by key path, for example t('game.roll'). Tests assert what a user reads. */
export function t(path: string): string {
  const value = path.split('.').reduce<any>((node, part) => node?.[part], en)
  if (typeof value !== 'string') throw new Error(`Missing English text: ${path}`)
  return value
}

export function storeSeat(code = 'ABCD', seat = 0, name = 'Anna', token = `token-${seat}`) {
  localStorage.setItem(`xmas-seat-${code}`, JSON.stringify({ code, seat, name, token }))
  return token
}

export async function settle() {
  await flushPromises()
  await vi.dynamicImportSettled()
  await flushPromises()
}

export async function mountApp(route = '/', options: { attach?: boolean } = {}) {
  const wrapper = await mountSuspended(App, { route, ...(options.attach ? { attachTo: document.body } : {}) })
  mounted.push(wrapper)
  await settle()
  return wrapper
}

/** Opens the room page as one seat, completes the connection and delivers the first state. */
export async function openGame(state: StateView, options: { seat?: number; name?: string } = {}) {
  const seat = options.seat ?? state.you.seat
  const name = options.name ?? (seat === 0 ? 'Anna' : 'Ben')
  const token = storeSeat(state.code, seat, name)
  const wrapper = await mountApp(`/room/${state.code}`)
  const socket = FakeWebSocket.last()
  socket.open()
  await settle()
  socket.serverSend(state)
  await settle()
  return { wrapper, socket, token }
}

export async function push(socket: FakeWebSocket, state: StateView) {
  socket.serverSend(state)
  await settle()
}

export const byId = (wrapper: { find: (s: string) => any }, id: string) => wrapper.find(`[data-testid="${id}"]`)

/** Waits for the app to open its WebSocket, for example after the router moved to the room page. */
export async function nextSocket(): Promise<FakeWebSocket> {
  await vi.waitFor(() => {
    if (FakeWebSocket.instances.length === 0) throw new Error('No WebSocket was opened yet')
  })
  return FakeWebSocket.last()
}
