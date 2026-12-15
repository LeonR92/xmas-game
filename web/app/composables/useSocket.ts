import type { ClientAction, StateView } from '~/types/game'

export type SocketStatus = 'idle' | 'connecting' | 'open' | 'reconnecting' | 'offline' | 'closed'
export type FatalReason = 'bad_token' | 'room_not_found' | 'replaced'

export interface SocketHandlers {
  onState: (state: StateView) => void
  onError: (code: string) => void
}

const PING_MS = 25_000
const BACKOFF_START_MS = 1000
const BACKOFF_MAX_MS = 15_000
const FATAL_CODES: Record<number, FatalReason> = { 4401: 'bad_token', 4404: 'room_not_found', 4000: 'replaced' }

// One connection per page. It holds a browser object, so it lives outside the reactive state.
let socket: WebSocket | null = null
let target: { code: string; token: string } | null = null
let handlers: SocketHandlers | null = null
let retryTimer: ReturnType<typeof setTimeout> | undefined
let pingTimer: ReturnType<typeof setInterval> | undefined
let attempt = 0
let networkDown = false
let listening = false

function socketUrl(code: string): string {
  const base = useRuntimeConfig().public.apiBase as string
  const origin = base || window.location.origin
  return `${origin.replace(/^http/, 'ws')}/ws/rooms/${encodeURIComponent(code)}`
}

/**
 * The WebSocket client: hello with the seat token, ping, automatic reconnect with backoff,
 * and the status the UI shows. It reconnects on its own and sends hello again (R2, R16).
 */
export function useSocket() {
  const status = useState<SocketStatus>('socket-status', () => 'idle')
  const fatal = useState<FatalReason | null>('socket-fatal', () => null)

  function clearTimers() {
    clearTimeout(retryTimer)
    clearInterval(pingTimer)
    retryTimer = undefined
    pingTimer = undefined
  }

  function open() {
    if (!target) return
    clearTimers()
    status.value = attempt === 0 ? 'connecting' : 'reconnecting'
    const created = new WebSocket(socketUrl(target.code))
    socket = created
    created.addEventListener('open', () => {
      if (socket !== created || !target) return
      attempt = 0
      status.value = 'open'
      created.send(JSON.stringify({ type: 'hello', token: target.token }))
      pingTimer = setInterval(() => {
        if (created.readyState === WebSocket.OPEN) created.send(JSON.stringify({ type: 'ping' }))
      }, PING_MS)
    })
    created.addEventListener('message', (event: MessageEvent) => {
      if (socket !== created) return
      let message: { type?: string; code?: string } & Partial<StateView>
      try {
        message = JSON.parse(String(event.data))
      } catch {
        return
      }
      if (message.type === 'state') handlers?.onState(message as StateView)
      else if (message.type === 'error') handlers?.onError(message.code ?? 'generic')
    })
    created.addEventListener('close', (event: CloseEvent) => {
      if (socket !== created) return
      socket = null
      clearInterval(pingTimer)
      const reason = FATAL_CODES[event.code]
      if (reason) {
        fatal.value = reason
        status.value = 'closed'
        return
      }
      scheduleReconnect()
    })
  }

  function scheduleReconnect() {
    if (!target) return
    if (networkDown) {
      status.value = 'offline'
      return
    }
    status.value = 'reconnecting'
    const delay = Math.min(BACKOFF_START_MS * 2 ** attempt, BACKOFF_MAX_MS)
    attempt += 1
    clearTimeout(retryTimer)
    retryTimer = setTimeout(open, delay)
  }

  function retryNow() {
    if (!target) return
    if (socket && socket.readyState <= WebSocket.OPEN && fatal.value === null) return
    fatal.value = null
    clearTimers()
    open()
  }

  function onOnline() {
    networkDown = false
    retryNow()
  }

  function onOffline() {
    networkDown = true
    clearTimeout(retryTimer)
    if (status.value !== 'closed') status.value = 'offline'
  }

  function onVisible() {
    if (document.visibilityState === 'visible' && target && fatal.value === null && !networkDown) retryNow()
  }

  function listen() {
    if (listening) return
    listening = true
    window.addEventListener('online', onOnline)
    window.addEventListener('offline', onOffline)
    document.addEventListener('visibilitychange', onVisible)
  }

  function connect(code: string, token: string, next: SocketHandlers) {
    disconnect()
    target = { code, token }
    handlers = next
    fatal.value = null
    attempt = 0
    networkDown = false
    listen()
    open()
  }

  function disconnect() {
    clearTimers()
    if (listening) {
      listening = false
      window.removeEventListener('online', onOnline)
      window.removeEventListener('offline', onOffline)
      document.removeEventListener('visibilitychange', onVisible)
    }
    const old = socket
    socket = null
    target = null
    handlers = null
    old?.close(1000)
    status.value = 'idle'
  }

  function send(action: ClientAction): boolean {
    if (!socket || socket.readyState !== WebSocket.OPEN) return false
    socket.send(JSON.stringify(action))
    return true
  }

  return { status, fatal, connect, disconnect, retryNow, send }
}
