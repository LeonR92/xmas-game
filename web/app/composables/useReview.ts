import { ApiError } from '~/services/apiError'
import { fetchSummary } from '~/services/reviewService'
import { fetchSongs, patchSong } from '~/services/songService'
import type { ReviewSong, ReviewStatus, ReviewSummary, SongPatch, SongQuery } from '~/types/review'

const KEY = 'xmas-review-pass'
export const PAGE_SIZE = 50

/** The passphrase lives in sessionStorage only: gone when the tab closes, never in the URL. */
function stored(): string {
  try {
    return sessionStorage.getItem(KEY) ?? ''
  } catch {
    return ''
  }
}

export type LoginError = 'wrong' | 'wait' | 'off' | 'network'

function loginError(error: unknown): LoginError {
  if (error instanceof ApiError) {
    if (error.status === 403) return 'wrong'
    if (error.status === 429) return 'wait'
    if (error.status === 404) return 'off'
  }
  return 'network'
}

/** State of the review page. HTTP goes through reviewService and songService. */
export function useReview() {
  const passphrase = useState<string>('review-pass', stored)
  const authed = computed(() => passphrase.value !== '')
  const loginFailure = useState<LoginError | null>('review-login-error', () => null)
  const loggingIn = useState('review-logging-in', () => false)
  const summary = useState<ReviewSummary | null>('review-summary', () => null)
  const items = useState<ReviewSong[]>('review-items', () => [])
  const total = useState('review-total', () => 0)
  const status = useState<'idle' | 'loading' | 'error' | 'ready'>('review-status', () => 'idle')
  const saving = useState<Record<number, boolean>>('review-saving', () => ({}))
  const rowErrors = useState<Record<number, string>>('review-row-errors', () => ({}))
  const lastChange = new Map<number, SongPatch>()
  let loadToken = 0

  function reset() {
    items.value = []
    total.value = 0
    summary.value = null
    status.value = 'idle'
    saving.value = {}
    rowErrors.value = {}
  }

  function logout(failure: LoginError | null = null) {
    try {
      sessionStorage.removeItem(KEY)
    } catch {
      /* ignore */
    }
    passphrase.value = ''
    loginFailure.value = failure
    reset()
  }

  async function login(value: string): Promise<boolean> {
    if (loggingIn.value) return false
    loggingIn.value = true
    loginFailure.value = null
    try {
      summary.value = await fetchSummary(value)
      try {
        sessionStorage.setItem(KEY, value)
      } catch {
        /* the session still works until reload */
      }
      passphrase.value = value
      return true
    } catch (error) {
      loginFailure.value = loginError(error)
      return false
    } finally {
      loggingIn.value = false
    }
  }

  async function load(query: SongQuery) {
    const token = ++loadToken
    status.value = 'loading'
    try {
      const [page, counts] = await Promise.all([
        fetchSongs(passphrase.value, query),
        fetchSummary(passphrase.value).catch(() => summary.value),
      ])
      if (token !== loadToken) return
      items.value = page.items
      total.value = page.total
      summary.value = counts
      rowErrors.value = {}
      status.value = 'ready'
    } catch (error) {
      if (token !== loadToken) return
      if (error instanceof ApiError && error.status === 403) return logout('wrong')
      status.value = 'error'
    }
  }

  async function change(id: number, patch: SongPatch): Promise<boolean> {
    if (saving.value[id]) return false
    lastChange.set(id, patch)
    saving.value = { ...saving.value, [id]: true }
    const { [id]: _drop, ...rest } = rowErrors.value
    rowErrors.value = rest
    try {
      const updated = await patchSong(passphrase.value, id, patch)
      items.value = items.value.map((s) => (s.id === id ? updated : s))
      return true
    } catch (error) {
      if (error instanceof ApiError && error.status === 403) logout('wrong')
      else rowErrors.value = { ...rowErrors.value, [id]: error instanceof ApiError ? error.code : 'generic' }
      return false
    } finally {
      saving.value = { ...saving.value, [id]: false }
    }
  }

  const mark = (id: number, review_status: ReviewStatus) => change(id, { review_status })
  const setStart = (id: number, start_seconds: number) => change(id, { start_seconds })
  const retry = (id: number) => {
    const patch = lastChange.get(id)
    return patch ? change(id, patch) : Promise.resolve(false)
  }

  return { passphrase, authed, loginFailure, loggingIn, summary, items, total, status, saving, rowErrors, login, logout, load, mark, setStart, retry }
}
