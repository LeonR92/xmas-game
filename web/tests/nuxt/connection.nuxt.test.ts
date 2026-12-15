import { describe, expect, it, vi } from 'vitest'
import { FakeWebSocket } from '../support/fakeSocket'
import { byId, mountApp, openGame, push, settle, storeSeat, t } from '../support/harness'
import { clip, makeState } from '../support/states'

describe('connection, reconnect and offline (R2, R16, D-offline)', () => {
  it('shows a loading state until the first state arrives, then the game', async () => {
    storeSeat('ABCD', 0, 'Anna', 'tok0')
    const wrapper = await mountApp('/room/ABCD')
    expect(byId(wrapper, 'room-loading').exists()).toBe(true)
    const socket = FakeWebSocket.last()
    socket.open()
    await settle()
    expect(socket.sent).toEqual([{ type: 'hello', token: 'tok0' }])
    await push(socket, clip('guesser'))
    expect(byId(wrapper, 'room-loading').exists()).toBe(false)
    expect(byId(wrapper, 'listening').exists()).toBe(true)
  })

  it('shows the offline banner, reconnects with backoff and re-sends hello (T8 client side)', async () => {
    vi.useFakeTimers()
    const { wrapper, socket } = await openGame(clip('guesser'))
    expect(byId(wrapper, 'connection-banner').exists()).toBe(false)

    socket.serverClose(1006)
    await settle()
    expect(byId(wrapper, 'connection-banner').text()).toContain(t('connection.reconnecting'))
    // the last state stays on screen while we reconnect
    expect(byId(wrapper, 'listening').exists()).toBe(true)

    expect(FakeWebSocket.instances).toHaveLength(1)
    await vi.advanceTimersByTimeAsync(1000)
    expect(FakeWebSocket.instances).toHaveLength(2)
    FakeWebSocket.last().serverClose(1006) // second attempt fails
    await vi.advanceTimersByTimeAsync(1999)
    expect(FakeWebSocket.instances).toHaveLength(2)
    await vi.advanceTimersByTimeAsync(1)
    expect(FakeWebSocket.instances).toHaveLength(3)

    const third = FakeWebSocket.last()
    third.open()
    await settle()
    expect(third.sent[0]).toEqual({ type: 'hello', token: 'token-0' })
    await push(third, makeState({ turn: 2, guesser: 1, dj: 0, you: { seat: 0, role: 'dj' }, allowed_actions: [] }))
    expect(byId(wrapper, 'connection-banner').exists()).toBe(false)
    expect(byId(wrapper, 'turn-banner').text()).toContain('Ben')
  })

  it('starts the backoff again after a successful connection', async () => {
    vi.useFakeTimers()
    const { socket } = await openGame(clip('guesser'))
    socket.serverClose(1006)
    await vi.advanceTimersByTimeAsync(1000)
    FakeWebSocket.last().serverClose(1006)
    await vi.advanceTimersByTimeAsync(2000)
    const ok = FakeWebSocket.last()
    ok.open()
    await settle()
    ok.serverSend(clip('guesser'))
    await settle()
    ok.serverClose(1006)
    await vi.advanceTimersByTimeAsync(999)
    const before = FakeWebSocket.instances.length
    await vi.advanceTimersByTimeAsync(1)
    expect(FakeWebSocket.instances.length).toBe(before + 1)
  })

  it('reconnects at once when the network returns and shows offline while it is gone', async () => {
    vi.useFakeTimers()
    const { wrapper, socket } = await openGame(clip('guesser'))
    window.dispatchEvent(new Event('offline'))
    socket.serverClose(1006)
    await settle()
    expect(byId(wrapper, 'connection-banner').text()).toContain(t('connection.offline'))
    await vi.advanceTimersByTimeAsync(60_000)
    expect(FakeWebSocket.instances).toHaveLength(1)
    window.dispatchEvent(new Event('online'))
    await vi.advanceTimersByTimeAsync(0)
    expect(FakeWebSocket.instances).toHaveLength(2)
  })

  it('lets the player retry at once', async () => {
    vi.useFakeTimers()
    const { wrapper, socket } = await openGame(clip('guesser'))
    socket.serverClose(1006)
    await settle()
    await byId(wrapper, 'retry-button').trigger('click')
    expect(FakeWebSocket.instances).toHaveLength(2)
  })

  it('shows the other player as offline and keeps the game waiting (G3, G5)', async () => {
    const state = clip('guesser')
    state.players[1]!.connected = false
    const { wrapper } = await openGame(state)
    expect(byId(wrapper, 'peer-offline').text()).toContain(t('connection.peerOffline').replace('{name}', 'Ben'))
  })

  it('shows "room not found" with a New room link after close 4404 and does not reconnect (G32)', async () => {
    vi.useFakeTimers()
    storeSeat('ABCD')
    const wrapper = await mountApp('/room/ABCD')
    const socket = FakeWebSocket.last()
    socket.open()
    socket.serverClose(4404)
    await settle()
    expect(byId(wrapper, 'room-error').text()).toContain(t('errors.room_not_found'))
    expect(byId(wrapper, 'new-room-link').attributes('href')).toBe('/')
    await vi.advanceTimersByTimeAsync(60_000)
    expect(FakeWebSocket.instances).toHaveLength(1)
  })

  it('shows an error after close 4401 (bad token) and does not reconnect', async () => {
    vi.useFakeTimers()
    storeSeat('ABCD')
    const wrapper = await mountApp('/room/ABCD')
    const socket = FakeWebSocket.last()
    socket.open()
    socket.serverClose(4401)
    await settle()
    expect(byId(wrapper, 'room-error').text()).toContain(t('errors.bad_token'))
    await vi.advanceTimersByTimeAsync(60_000)
    expect(FakeWebSocket.instances).toHaveLength(1)
  })

  it('handles replacement by a newer tab (4000) without fighting for the seat', async () => {
    vi.useFakeTimers()
    const { wrapper, socket } = await openGame(clip('guesser'))
    socket.serverClose(4000)
    await settle()
    expect(byId(wrapper, 'room-error').text()).toContain(t('errors.replaced'))
    await vi.advanceTimersByTimeAsync(60_000)
    expect(FakeWebSocket.instances).toHaveLength(1)
    await byId(wrapper, 'retry-button').trigger('click')
    expect(FakeWebSocket.instances).toHaveLength(2)
  })

  it('goes to the join form with the code when this device has no seat for the room', async () => {
    const wrapper = await mountApp('/room/ABCD')
    expect(FakeWebSocket.instances).toHaveLength(0)
    expect(byId(wrapper, 'code-input').exists()).toBe(true)
    expect((byId(wrapper, 'code-input').element as HTMLInputElement).value).toBe('ABCD')
  })

  it('shows a server error message next to the action that failed', async () => {
    const { wrapper, socket } = await openGame(clip('guesser'))
    socket.serverSend({ type: 'error', code: 'wrong_phase', message: 'x' })
    await settle()
    expect(byId(wrapper, 'action-error').text()).toBe(t('errors.wrong_phase'))
  })

  it('sends a ping while the connection is open', async () => {
    vi.useFakeTimers()
    const { socket } = await openGame(clip('guesser'))
    await vi.advanceTimersByTimeAsync(25_000)
    expect(socket.messages('ping').length).toBeGreaterThan(0)
  })
})
