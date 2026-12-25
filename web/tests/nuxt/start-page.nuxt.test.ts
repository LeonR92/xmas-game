import { beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiError } from '~/services/apiError'
import { createRoom, joinRoom } from '~/services/roomService'
import { FakeWebSocket } from '../support/fakeSocket'
import { byId, mountApp, nextSocket, settle, t } from '../support/harness'
import { lobbyState } from '../support/states'

vi.mock('~/services/roomService', () => ({
  createRoom: vi.fn(),
  joinRoom: vi.fn(),
  fetchRoomState: vi.fn(),
}))

const create = vi.mocked(createRoom)
const join = vi.mocked(joinRoom)

beforeEach(() => {
  create.mockReset()
  join.mockReset()
})

async function fill(wrapper: any, id: string, value: string) {
  const input = byId(wrapper, id)
  await input.setValue(value)
}

describe('start page: create a room (R1, T2)', () => {
  it('creates a room and shows the code in the lobby', async () => {
    create.mockResolvedValue({ code: 'WXYZ', seat: 0, name: 'Anna', token: 'tok-a' })
    const wrapper = await mountApp('/')
    await fill(wrapper, 'name-input', '  Anna ')
    await byId(wrapper, 'new-room-button').trigger('click')
    await settle()

    expect(create).toHaveBeenCalledWith('Anna', 'mix')
    const socket = await nextSocket()
    expect(socket.url).toContain('/ws/rooms/WXYZ')
    socket.open()
    await settle()
    expect(socket.sent[0]).toEqual({ type: 'hello', token: 'tok-a' })
    socket.serverSend({ ...lobbyState(1), code: 'WXYZ' })
    await settle()
    expect(byId(wrapper, 'room-code').text()).toBe('WXYZ')
    expect(wrapper.text()).toContain(t('lobby.waitingForSecond'))
    expect(JSON.parse(localStorage.getItem('xmas-seat-WXYZ')!)).toMatchObject({ token: 'tok-a', seat: 0 })
  })

  it('shows both names when the second player has joined', async () => {
    create.mockResolvedValue({ code: 'WXYZ', seat: 0, name: 'Anna', token: 'tok-a' })
    const wrapper = await mountApp('/')
    await fill(wrapper, 'name-input', 'Anna')
    await byId(wrapper, 'new-room-button').trigger('click')
    await settle()
    const socket = await nextSocket()
    socket.open()
    socket.serverSend({ ...lobbyState(2), code: 'WXYZ' })
    await settle()
    const players = byId(wrapper, 'lobby-players').text()
    expect(players).toContain('Anna')
    expect(players).toContain('Ben')
  })

  it('refuses an empty name and does not call the service', async () => {
    const wrapper = await mountApp('/')
    await byId(wrapper, 'new-room-button').trigger('click')
    await settle()
    expect(create).not.toHaveBeenCalled()
    expect(byId(wrapper, 'form-error').text()).toBe(t('errors.name_required'))
  })

  it('refuses a name longer than 20 characters (G1)', async () => {
    const wrapper = await mountApp('/')
    await fill(wrapper, 'name-input', 'A'.repeat(21))
    await byId(wrapper, 'new-room-button').trigger('click')
    await settle()
    expect(create).not.toHaveBeenCalled()
    expect(byId(wrapper, 'form-error').text()).toBe(t('errors.name_too_long'))
  })

  it('blocks a double submit and shows a pending state', async () => {
    let resolve!: (v: any) => void
    create.mockReturnValue(new Promise((r) => (resolve = r)))
    const wrapper = await mountApp('/')
    await fill(wrapper, 'name-input', 'Anna')
    const button = byId(wrapper, 'new-room-button')
    await button.trigger('click')
    await button.trigger('click')
    await settle()
    expect(create).toHaveBeenCalledTimes(1)
    expect(button.attributes('disabled')).toBeDefined()
    resolve({ code: 'WXYZ', seat: 0, name: 'Anna', token: 't' })
    await settle()
  })

  it('shows a network error, keeps the name and lets the player retry', async () => {
    create.mockRejectedValueOnce(new ApiError('network', 0))
    create.mockResolvedValueOnce({ code: 'WXYZ', seat: 0, name: 'Anna', token: 't' })
    const wrapper = await mountApp('/')
    await fill(wrapper, 'name-input', 'Anna')
    await byId(wrapper, 'new-room-button').trigger('click')
    await settle()
    expect(byId(wrapper, 'form-error').text()).toBe(t('errors.network'))
    expect((byId(wrapper, 'name-input').element as HTMLInputElement).value).toBe('Anna')
    await byId(wrapper, 'new-room-button').trigger('click')
    await settle()
    expect(create).toHaveBeenCalledTimes(2)
    expect((await nextSocket()).url).toContain('/ws/rooms/WXYZ')
  })
})

describe('start page: join a room (R1, T6)', () => {
  it('joins with the code in upper case', async () => {
    join.mockResolvedValue({ code: 'ABCD', seat: 1, name: 'Ben', token: 'tok-b' })
    const wrapper = await mountApp('/')
    await fill(wrapper, 'name-input', 'Ben')
    await fill(wrapper, 'code-input', 'abcd')
    await byId(wrapper, 'join-button').trigger('click')
    await settle()
    expect(join).toHaveBeenCalledWith('ABCD', 'Ben')
    expect((await nextSocket()).url).toContain('/ws/rooms/ABCD')
  })

  it.each([
    ['room_full', 'errors.room_full'],
    ['room_not_found', 'errors.room_not_found'],
  ])('shows %s and stays on the form', async (code, key) => {
    join.mockRejectedValue(new ApiError(code, 409))
    const wrapper = await mountApp('/')
    await fill(wrapper, 'name-input', 'Ben')
    await fill(wrapper, 'code-input', 'ABCD')
    await byId(wrapper, 'join-button').trigger('click')
    await settle()
    expect(byId(wrapper, 'form-error').text()).toBe(t(key))
    expect(byId(wrapper, 'code-input').exists()).toBe(true)
    expect((byId(wrapper, 'code-input').element as HTMLInputElement).value).toBe('ABCD')
    expect(FakeWebSocket.instances).toHaveLength(0)
  })

  it('refuses a malformed code before it asks the server', async () => {
    const wrapper = await mountApp('/')
    await fill(wrapper, 'name-input', 'Ben')
    await fill(wrapper, 'code-input', 'AB')
    await byId(wrapper, 'join-button').trigger('click')
    await settle()
    expect(join).not.toHaveBeenCalled()
    expect(byId(wrapper, 'form-error').text()).toBe(t('errors.room_not_found'))
  })

  it('prefills the code from a shared link', async () => {
    const wrapper = await mountApp('/?code=wxyz')
    expect((byId(wrapper, 'code-input').element as HTMLInputElement).value).toBe('WXYZ')
  })
})

describe('start page: music choice', () => {
  it('creates the room with the chosen era', async () => {
    create.mockResolvedValue({ code: 'WXYZ', seat: 0, name: 'Anna', token: 'tok-a' })
    const wrapper = await mountApp('/')
    await fill(wrapper, 'name-input', 'Anna')
    await byId(wrapper, 'era-option-90s').setValue(true)
    await byId(wrapper, 'new-room-button').trigger('click')
    await settle()
    expect(create).toHaveBeenCalledWith('Anna', '90s')
  })
})
