import type { Seat } from '~/types/game'

const key = (code: string) => `xmas-seat-${code.toUpperCase()}`

/** The seat token of this device for one room (G4). Corrupt data counts as "no seat". */
export function loadSeat(code: string): Seat | null {
  try {
    const raw = localStorage.getItem(key(code))
    if (!raw) return null
    const data = JSON.parse(raw) as Partial<Seat>
    if (typeof data.token === 'string' && typeof data.seat === 'number' && typeof data.name === 'string') {
      return { code: code.toUpperCase(), seat: data.seat, name: data.name, token: data.token }
    }
  } catch {
    /* storage blocked or corrupt */
  }
  return null
}

export function saveSeat(seat: Seat) {
  try {
    localStorage.setItem(key(seat.code), JSON.stringify(seat))
  } catch {
    /* storage blocked: the game still works until the page reloads */
  }
}

export function forgetSeat(code: string) {
  try {
    localStorage.removeItem(key(code))
  } catch {
    /* ignore */
  }
}
