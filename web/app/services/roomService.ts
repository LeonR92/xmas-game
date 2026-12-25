import type { Seat, StateView } from '~/types/game'
import type { Era } from '~/utils/eras'
import { request } from './http'

interface SeatResponse {
  code: string
  seat: number
  name: string
  token: string
}

const toSeat = (r: SeatResponse): Seat => ({ code: r.code, seat: r.seat, name: r.name, token: r.token })

export async function createRoom(name: string, era: Era): Promise<Seat> {
  return toSeat(await request<SeatResponse>('/api/rooms', { method: 'POST', body: { name, era } }))
}

export async function joinRoom(code: string, name: string): Promise<Seat> {
  return toSeat(
    await request<SeatResponse>(`/api/rooms/${encodeURIComponent(code)}/join`, { method: 'POST', body: { name } }),
  )
}

export async function fetchRoomState(code: string, token: string): Promise<StateView> {
  return request<StateView>(`/api/rooms/${encodeURIComponent(code)}/state`, {
    headers: { 'X-Seat-Token': token },
  })
}
