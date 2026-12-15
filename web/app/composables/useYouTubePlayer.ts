interface YTPlayer {
  seekTo(seconds: number, allowSeekAhead: boolean): void
  playVideo(): void
  pauseVideo(): void
  cueVideoById(arg: { videoId: string }): void
  loadVideoById(arg: { videoId: string; startSeconds: number }): void
  getCurrentTime(): number
  getIframe(): HTMLIFrameElement
  destroy(): void
}

interface YTApi {
  Player: new (
    host: HTMLElement,
    options: {
      videoId: string
      playerVars: Record<string, string | number>
      events: {
        onReady: () => void
        onStateChange: (event: { data: number }) => void
        onError: (event: { data: number }) => void
      }
    },
  ) => YTPlayer
}

declare global {
  interface Window {
    YT?: YTApi
    onYouTubeIframeAPIReady?: () => void
  }
}

const API_URL = 'https://www.youtube.com/iframe_api'
const PLAYING = 1
let apiPromise: Promise<void> | null = null

export function loadYouTubeApi(): Promise<void> {
  if (window.YT?.Player) return Promise.resolve()
  apiPromise ??= new Promise<void>((resolve, reject) => {
    const previous = window.onYouTubeIframeAPIReady
    window.onYouTubeIframeAPIReady = () => {
      previous?.()
      resolve()
    }
    const script = document.createElement('script')
    script.src = API_URL
    script.async = true
    script.onerror = () => {
      apiPromise = null
      reject(new Error('The YouTube player script did not load'))
    }
    document.head.appendChild(script)
  })
  return apiPromise
}

/**
 * The covered YouTube player of the DJ device (R6). The iframe cannot be focused or tapped.
 * A clip starts at a given second, plays, and pauses after its length.
 */
export function useYouTubePlayer() {
  const ready = ref(false)
  const playing = ref(false)
  const errorCode = ref<number | null>(null)

  let player: YTPlayer | null = null
  let currentVideo = ''
  let timer: ReturnType<typeof setTimeout> | undefined
  let pendingSeconds: number | null = null
  let queued: (() => void) | null = null
  let destroyed = false

  function lockIframe() {
    try {
      const frame = player?.getIframe()
      if (!frame) return
      frame.setAttribute('tabindex', '-1')
      frame.setAttribute('aria-hidden', 'true')
      frame.style.pointerEvents = 'none'
    } catch {
      /* the frame is not ready yet */
    }
  }

  function arm() {
    const seconds = pendingSeconds
    pendingSeconds = null
    if (seconds === null) return
    clearTimeout(timer)
    timer = setTimeout(() => player?.pauseVideo(), seconds * 1000)
  }

  function onStateChange(event: { data: number }) {
    playing.value = event.data === PLAYING
    if (event.data === PLAYING) arm()
  }

  async function mount(container: HTMLElement, videoId: string) {
    currentVideo = videoId
    try {
      await loadYouTubeApi()
    } catch {
      errorCode.value = -1
      return
    }
    if (destroyed || !window.YT) return
    const host = document.createElement('div')
    container.appendChild(host)
    player = new window.YT.Player(host, {
      videoId,
      playerVars: { controls: 0, disablekb: 1, fs: 0, playsinline: 1, rel: 0, modestbranding: 1, iv_load_policy: 3, origin: window.location.origin },
      events: {
        onReady: () => {
          ready.value = true
          lockIframe()
          queued?.()
          queued = null
        },
        onStateChange,
        onError: (event) => {
          errorCode.value = event.data
          playing.value = false
          clearTimeout(timer)
        },
      },
    })
    lockIframe()
  }

  function load(videoId: string) {
    if (videoId === currentVideo) return
    currentVideo = videoId
    errorCode.value = null
    clearTimeout(timer)
    playing.value = false
    player?.cueVideoById({ videoId })
  }

  /** Seek to `start`, play, and pause after `seconds`. Call it from a tap so autoplay rules allow it. */
  function playClip(start: number, seconds: number) {
    const run = () => {
      pendingSeconds = seconds
      if (playing.value) arm()
      player?.seekTo(start, true)
      player?.playVideo()
    }
    if (ready.value) run()
    else queued = run
  }

  function stop() {
    clearTimeout(timer)
    pendingSeconds = null
    if (ready.value) player?.pauseVideo()
  }

  function destroy() {
    destroyed = true
    clearTimeout(timer)
    try {
      player?.destroy()
    } catch {
      /* ignore */
    }
    player = null
  }

  onScopeDispose(destroy)

  return { ready, playing, errorCode, mount, load, playClip, stop, destroy }
}
