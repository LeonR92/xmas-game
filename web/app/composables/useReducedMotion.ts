/** True when the device asks for reduced motion (R20). Follows changes while the component lives. */
export function useReducedMotion() {
  const reduced = ref(false)
  if (import.meta.client && typeof window.matchMedia === 'function') {
    const query = window.matchMedia('(prefers-reduced-motion: reduce)')
    reduced.value = query.matches
    const listener = (event: MediaQueryListEvent) => (reduced.value = event.matches)
    query.addEventListener?.('change', listener)
    onScopeDispose(() => query.removeEventListener?.('change', listener))
  }
  return reduced
}
