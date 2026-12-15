import { loadYouTubeApi } from './useYouTubePlayer'

/** One visible YouTube player for the review page. A new song reuses it. */
export function useAdminPlayer() {
  const currentId = ref<number | null>(null)
  const failed = ref(false)
  let player: { loadVideoById(arg: { videoId: string; startSeconds: number }): void; getCurrentTime(): number; destroy(): void } | null = null

  async function play(host: HTMLElement, songId: number, videoId: string, start: number) {
    currentId.value = songId
    failed.value = false
    if (player) {
      player.loadVideoById({ videoId, startSeconds: start })
      return
    }
    try {
      await loadYouTubeApi()
    } catch {
      failed.value = true
      return
    }
    if (!window.YT || player) return
    const mount = document.createElement('div')
    host.appendChild(mount)
    player = new window.YT.Player(mount, {
      videoId,
      playerVars: { start, autoplay: 1, playsinline: 1, controls: 1, rel: 0, origin: window.location.origin },
      events: { onReady: () => undefined, onStateChange: () => undefined, onError: () => (failed.value = true) },
    }) as never
  }

  /** Whole seconds, or null when no song is loaded. */
  function currentSecond(songId: number): number | null {
    if (!player || currentId.value !== songId) return null
    return Math.floor(player.getCurrentTime())
  }

  onScopeDispose(() => {
    try {
      player?.destroy()
    } catch {
      /* ignore */
    }
    player = null
  })

  return { currentId, failed, play, currentSecond }
}
