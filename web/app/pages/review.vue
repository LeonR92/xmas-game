<script setup lang="ts">
import { PAGE_SIZE } from '~/composables/useReview'
import { REVIEW_STATUSES, type ReviewStatus, type SongQuery } from '~/types/review'

useHead({ meta: [{ name: 'robots', content: 'noindex, nofollow' }] })

const route = useRoute()
const router = useRouter()
const review = useReview()
const player = useAdminPlayer()
const host = ref<HTMLElement | null>(null)
const search = ref(typeof route.query.q === 'string' ? route.query.q : '')

const status = computed<ReviewStatus | ''>(() => {
  const value = route.query.status
  return REVIEW_STATUSES.includes(value as ReviewStatus) ? (value as ReviewStatus) : ''
})
const pageNumber = computed(() => Math.max(1, Number.parseInt(String(route.query.page ?? '1'), 10) || 1))
const query = computed<SongQuery>(() => ({
  status: status.value,
  q: typeof route.query.q === 'string' ? route.query.q : '',
  offset: (pageNumber.value - 1) * PAGE_SIZE,
  limit: PAGE_SIZE,
}))

watch(
  () => [review.authed.value, status.value, query.value.q, pageNumber.value].join('|'),
  () => {
    if (review.authed.value) void review.load(query.value)
  },
  { immediate: true },
)

function go(next: { status?: string; q?: string; page?: number }) {
  const merged = { status: status.value, q: query.value.q, page: 1, ...next }
  void router.push({
    query: {
      ...(merged.status ? { status: merged.status } : {}),
      ...(merged.q ? { q: merged.q } : {}),
      ...(merged.page > 1 ? { page: String(merged.page) } : {}),
    },
  })
}

let timer: ReturnType<typeof setTimeout> | undefined
watch(search, (value) => {
  clearTimeout(timer)
  timer = setTimeout(() => go({ q: value.trim() }), 300)
})
onBeforeUnmount(() => clearTimeout(timer))

const total = computed(() => review.total.value)
const from = computed(() => (total.value === 0 ? 0 : query.value.offset + 1))
const to = computed(() => Math.min(total.value, query.value.offset + PAGE_SIZE))

function playSong(id: number) {
  const song = review.items.value.find((s) => s.id === id)
  if (song && host.value) void player.play(host.value, song.id, song.video_id, song.start_seconds)
}

async function mark(id: number, value: ReviewStatus) {
  const index = review.items.value.findIndex((s) => s.id === id)
  if (!(await review.mark(id, value))) return
  // Keep going through the list: the next row's first control gets focus.
  await nextTick()
  const target = review.items.value[index + 1] ?? review.items.value[index]
  if (!target) return
  const row = document.querySelector<HTMLElement>(`[data-testid="row-${target.id}"]`)
  row?.querySelector<HTMLElement>(`[data-testid="play-${target.id}"], button, a[href]`)?.focus()
}

const currentTitle = computed(() => review.items.value.find((s) => s.id === player.currentId.value)?.title ?? '')
</script>

<template>
  <div class="flex flex-col gap-4">
    <ReviewLogin v-if="!review.authed.value" />
    <template v-else>
      <header class="flex flex-wrap items-center justify-between gap-2">
        <h1 class="text-3xl text-secondary">{{ $t('review.title') }}</h1>
        <UButton color="neutral" variant="ghost" class="min-h-11" icon="i-heroicons-lock-closed" :label="$t('review.logout')" @click="review.logout()" />
      </header>

      <section v-if="review.summary.value" data-testid="review-summary" :aria-label="$t('review.summaryLabel')" class="grid grid-cols-2 gap-2">
        <p class="col-span-2 text-ink-muted">{{ $t('review.total', { count: review.summary.value.total }) }}</p>
        <p
          v-for="s in REVIEW_STATUSES"
          :key="s"
          :data-testid="`count-${s}`"
          class="flex items-center justify-between gap-2 rounded-xl border border-default bg-surface-raised px-3 py-2"
        >
          <span class="min-w-0">{{ $t(`review.statuses.${s}`) }}</span>
          <span class="shrink-0 font-bold text-secondary">{{ review.summary.value.by_status[s] ?? 0 }}</span>
        </p>
      </section>

      <section class="flex flex-col gap-2" :aria-label="$t('review.filters')">
        <div class="flex flex-wrap gap-2">
          <UButton
            data-testid="status-filter-all"
            :variant="status === '' ? 'solid' : 'outline'"
            color="secondary"
            class="min-h-11"
            :aria-pressed="status === ''"
            :label="$t('review.filterAll')"
            @click="go({ status: '', page: 1 })"
          />
          <UButton
            v-for="s in REVIEW_STATUSES"
            :key="s"
            :data-testid="`status-filter-${s}`"
            :variant="status === s ? 'solid' : 'outline'"
            color="secondary"
            class="min-h-11"
            :aria-pressed="status === s"
            :label="$t(`review.statuses.${s}`)"
            @click="go({ status: s, page: 1 })"
          />
        </div>
        <label for="song-search" class="text-sm font-bold">{{ $t('review.search') }}</label>
        <UInput id="song-search" v-model="search" data-testid="search-input" type="search" class="w-full" :ui="{ base: 'min-h-12' }" icon="i-heroicons-magnifying-glass" />
      </section>

      <section v-show="player.currentId.value !== null" class="sticky top-0 z-20 rounded-xl border-2 border-secondary bg-surface-raised p-3">
        <p class="mb-1 truncate text-sm">{{ $t('review.nowPlaying', { title: currentTitle }) }}</p>
        <div ref="host" data-testid="review-player" class="aspect-video max-h-40 w-full overflow-hidden rounded-lg bg-surface [&_iframe]:size-full" />
        <p v-if="player.failed.value" class="text-danger" role="alert">{{ $t('deck.playerError') }}</p>
      </section>

      <div v-if="review.status.value === 'loading' && review.items.value.length === 0" data-testid="review-loading" aria-busy="true" class="flex flex-col gap-3">
        <p class="sr-only" role="status">{{ $t('review.loading') }}</p>
        <USkeleton v-for="n in 3" :key="n" class="h-32 w-full" />
      </div>
      <div v-else-if="review.status.value === 'error'" data-testid="review-error" role="alert" class="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-danger p-4">
        <p class="text-danger">{{ $t('review.loadError') }}</p>
        <UButton data-testid="review-retry" color="secondary" class="min-h-11" icon="i-heroicons-arrow-path" :label="$t('review.retry')" @click="review.load(query)" />
      </div>
      <p v-else-if="review.items.value.length === 0" data-testid="review-empty" class="rounded-2xl border border-default p-6 text-center">{{ $t('review.empty') }}</p>
      <ul v-else data-testid="review-list" class="flex flex-col gap-3" :aria-busy="review.status.value === 'loading'">
        <ReviewRow
          v-for="song in review.items.value"
          :key="song.id"
          :song="song"
          :saving="!!review.saving.value[song.id]"
          :error="review.rowErrors.value[song.id] ?? null"
          :can-use-time="player.currentId.value === song.id"
          :save="(seconds: number) => review.setStart(song.id, seconds)"
          @play="playSong(song.id)"
          @mark="(value) => mark(song.id, value)"
          @retry="review.retry(song.id)"
          @use-time="(done) => done(player.currentSecond(song.id))"
        />
      </ul>

      <nav v-if="total > 0" class="flex flex-wrap items-center justify-between gap-2" :aria-label="$t('review.paging')">
        <UButton data-testid="page-prev" color="neutral" variant="outline" class="min-h-11" icon="i-heroicons-arrow-left" :disabled="pageNumber <= 1" :label="$t('review.prev')" @click="go({ page: pageNumber - 1 })" />
        <p data-testid="page-info" class="text-sm">{{ $t('review.pageInfo', { from, to, total }) }}</p>
        <UButton data-testid="page-next" color="neutral" variant="outline" class="min-h-11" icon="i-heroicons-arrow-right" trailing :disabled="to >= total" :label="$t('review.next')" @click="go({ page: pageNumber + 1 })" />
      </nav>
    </template>
  </div>
</template>
