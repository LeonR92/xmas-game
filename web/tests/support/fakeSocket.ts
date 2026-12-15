type Listener = (event: any) => void

/** A WebSocket the tests control. The app talks to it exactly as it would to the real server. */
export class FakeWebSocket {
  static instances: FakeWebSocket[] = []
  static readonly CONNECTING = 0
  static readonly OPEN = 1
  static readonly CLOSING = 2
  static readonly CLOSED = 3

  static reset() {
    FakeWebSocket.instances = []
  }

  static last(): FakeWebSocket {
    const socket = FakeWebSocket.instances.at(-1)
    if (!socket) throw new Error('No WebSocket was opened')
    return socket
  }

  readyState = 0
  sent: any[] = []
  closedByClient: number | null = null
  private listeners: Record<string, Listener[]> = {}

  constructor(public url: string) {
    FakeWebSocket.instances.push(this)
  }

  addEventListener(type: string, listener: Listener) {
    ;(this.listeners[type] ??= []).push(listener)
  }

  removeEventListener(type: string, listener: Listener) {
    this.listeners[type] = (this.listeners[type] ?? []).filter((l) => l !== listener)
  }

  private emit(type: string, event: any) {
    for (const listener of this.listeners[type] ?? []) listener(event)
  }

  send(data: string) {
    if (this.readyState !== FakeWebSocket.OPEN) throw new Error('send on a socket that is not open')
    this.sent.push(JSON.parse(data))
  }

  close(code = 1000) {
    this.closedByClient = code
    if (this.readyState === FakeWebSocket.CLOSED) return
    this.readyState = FakeWebSocket.CLOSED
    this.emit('close', { code, reason: '' })
  }

  // ---- test controls ---------------------------------------------------------------------
  open() {
    this.readyState = FakeWebSocket.OPEN
    this.emit('open', {})
  }

  serverSend(payload: unknown) {
    this.emit('message', { data: JSON.stringify(payload) })
  }

  serverClose(code: number) {
    this.readyState = FakeWebSocket.CLOSED
    this.emit('close', { code, reason: '' })
  }

  messages(type: string) {
    return this.sent.filter((m) => m.type === type)
  }
}
