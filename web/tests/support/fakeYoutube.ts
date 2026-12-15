/** A stand-in for the YouTube IFrame API. Records every call the app makes. */
export class FakePlayer {
  static instances: FakePlayer[] = []

  static reset() {
    FakePlayer.instances = []
  }

  static last(): FakePlayer {
    const player = FakePlayer.instances.at(-1)
    if (!player) throw new Error('The YouTube player was not created')
    return player
  }

  calls: Array<[string, ...unknown[]]> = []
  iframe: HTMLIFrameElement
  private time = 0

  constructor(
    host: HTMLElement | string,
    public options: {
      videoId?: string
      playerVars?: Record<string, unknown>
      events?: {
        onReady?: (event: unknown) => void
        onStateChange?: (event: { data: number }) => void
        onError?: (event: { data: number }) => void
      }
    },
  ) {
    FakePlayer.instances.push(this)
    this.iframe = document.createElement('iframe')
    this.iframe.setAttribute('src', 'https://www.youtube.com/embed/fake')
    this.iframe.style.width = '100%'
    this.iframe.style.height = '100%'
    const element = typeof host === 'string' ? document.getElementById(host) : host
    element?.replaceWith(this.iframe)
    queueMicrotask(() => this.options.events?.onReady?.({ target: this }))
  }

  private log(name: string, ...args: unknown[]) {
    this.calls.push([name, ...args])
  }

  callsOf(name: string) {
    return this.calls.filter((c) => c[0] === name)
  }

  getIframe() {
    return this.iframe
  }

  getCurrentTime() {
    return this.time
  }

  seekTo(seconds: number, allowSeekAhead?: boolean) {
    this.time = seconds
    this.log('seekTo', seconds, allowSeekAhead)
  }

  playVideo() {
    this.log('playVideo')
    this.options.events?.onStateChange?.({ data: 1 })
  }

  pauseVideo() {
    this.log('pauseVideo')
    this.options.events?.onStateChange?.({ data: 2 })
  }

  stopVideo() {
    this.log('stopVideo')
  }

  loadVideoById(arg: unknown) {
    this.log('loadVideoById', arg)
  }

  cueVideoById(arg: unknown) {
    this.log('cueVideoById', arg)
  }

  destroy() {
    this.log('destroy')
  }

  // test control
  emitError(code: number) {
    this.options.events?.onError?.({ data: code })
  }
}

export function installFakeYouTube() {
  ;(window as any).YT = {
    Player: FakePlayer,
    PlayerState: { UNSTARTED: -1, ENDED: 0, PLAYING: 1, PAUSED: 2, BUFFERING: 3, CUED: 5 },
  }
}

export function removeFakeYouTube() {
  delete (window as any).YT
}
