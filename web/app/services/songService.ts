import type { ReviewSong, SongPage, SongPatch, SongQuery } from '~/types/review'
import { request } from './http'

const header = (passphrase: string) => ({ 'X-Admin-Passphrase': passphrase })

export async function fetchSongs(passphrase: string, query: SongQuery): Promise<SongPage> {
  const params = new URLSearchParams({ offset: String(query.offset), limit: String(query.limit) })
  if (query.status) params.set('status', query.status)
  if (query.q) params.set('q', query.q)
  const page = await request<SongPage>(`/api/review/songs?${params}`, { headers: header(passphrase) })
  return { total: page.total, items: page.items }
}

export function patchSong(passphrase: string, id: number, change: SongPatch): Promise<ReviewSong> {
  return request<ReviewSong>(`/api/review/songs/${id}`, { method: 'PATCH', body: change, headers: header(passphrase) })
}
