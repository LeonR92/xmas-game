<script setup lang="ts">
/**
 * The action area, fixed at the bottom of the screen. It reports its height in --dock-h so the page
 * leaves room for it and the board shrinks to fit the rest of the screen (Amendment A1).
 */
const dock = ref<HTMLElement | null>(null)
const inner = ref<HTMLElement | null>(null)
const scrollable = ref(false)
let observer: ResizeObserver | undefined

function measure() {
  document.documentElement.style.setProperty('--dock-h', `${dock.value?.offsetHeight ?? 0}px`)
  scrollable.value = !!inner.value && inner.value.scrollHeight > inner.value.clientHeight + 1
}

onMounted(() => {
  measure()
  if (typeof ResizeObserver === 'undefined') return
  observer = new ResizeObserver(measure)
  if (dock.value) observer.observe(dock.value)
  if (inner.value) observer.observe(inner.value)
})
onBeforeUnmount(() => {
  observer?.disconnect()
  document.documentElement.style.removeProperty('--dock-h')
})
</script>

<template>
  <div
    ref="dock"
    data-testid="action-dock"
    role="region"
    :aria-label="$t('game.actions')"
    class="fixed inset-x-0 bottom-0 z-20 border-t-2 border-secondary bg-surface-raised pb-[env(safe-area-inset-bottom)]"
  >
    <div
      ref="inner"
      class="mx-auto flex max-h-[58dvh] max-w-xl flex-col gap-2 overflow-y-auto px-3 py-2"
      :tabindex="scrollable ? 0 : undefined"
    >
      <slot />
    </div>
  </div>
</template>
