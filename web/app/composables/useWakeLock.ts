/**
 * Keeps the screen on while a game runs (R15, G31). Released when the page is hidden or the game ends,
 * requested again when the page is visible. A rejected or unsupported request never throws.
 */
export function useWakeLock() {
  let sentinel: WakeLockSentinel | null = null
  let wanted = false
  let listening = false
  const supported = ref(import.meta.client && 'wakeLock' in navigator && !!navigator.wakeLock)

  async function acquire() {
    if (!wanted || sentinel || !import.meta.client || !navigator.wakeLock) return
    if (document.visibilityState !== 'visible') return
    try {
      const lock = await navigator.wakeLock.request('screen')
      if (!wanted) {
        await lock.release().catch(() => undefined)
        return
      }
      sentinel = lock
      lock.addEventListener?.('release', () => {
        if (sentinel === lock) sentinel = null
      })
    } catch {
      sentinel = null
    }
  }

  async function release() {
    const lock = sentinel
    sentinel = null
    try {
      await lock?.release()
    } catch {
      /* already released */
    }
  }

  function onVisibility() {
    if (document.visibilityState === 'visible') void acquire()
    else void release()
  }

  function start() {
    wanted = true
    supported.value = import.meta.client && !!navigator.wakeLock
    if (!listening) {
      listening = true
      document.addEventListener('visibilitychange', onVisibility)
    }
    return acquire()
  }

  async function stop() {
    wanted = false
    if (listening) {
      listening = false
      document.removeEventListener('visibilitychange', onVisibility)
    }
    await release()
  }

  onScopeDispose(() => void stop())

  return { supported, start, stop }
}
