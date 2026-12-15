import type { ReviewSummary } from '~/types/review'
import { request } from './http'

const header = (passphrase: string) => ({ 'X-Admin-Passphrase': passphrase })

/** Checks the passphrase and gives the counts per status. 403 = wrong, 429 = too many tries, 404 = off. */
export function fetchSummary(passphrase: string): Promise<ReviewSummary> {
  return request<ReviewSummary>('/api/review/summary', { headers: header(passphrase) })
}
