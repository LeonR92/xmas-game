<script setup lang="ts">
import type { ReviewSong, ReviewStatus } from '~/types/review'

const props = defineProps<{
  song: ReviewSong
  saving: boolean
  error: string | null
  canUseTime: boolean
  save: (seconds: number) => Promise<boolean>
}>()
const emit = defineEmits<{ play: []; mark: [status: ReviewStatus]; retry: []; 'use-time': [done: (seconds: number | null) => void] }>()
const { t } = useI18n()

const STATUS_STYLE: Record<ReviewStatus, { icon: string; text: string }> = {
  needs_check: { icon: 'i-heroicons-exclamation-triangle', text: 'text-secondary' },
  unreviewed: { icon: 'i-heroicons-question-mark-circle', text: 'text-ink-muted' },
  broken: { icon: 'i-heroicons-x-mark', text: 'text-danger' },
  good: { icon: 'i-heroicons-check', text: 'text-success' },
}

const editing = ref(false)
const startValue = ref('')
const startError = ref(false)

const reasons = computed(() => {
  const p = props.song.pipeline
  if (!p) return []
  const out: string[] = []
  if (p.year_status === 'mismatch' || p.year_diff) {
    out.push(t('review.reasons.yearMismatch', { list: String(props.song.year), mb: String(p.mb_year ?? '?') }))
  }
  if (p.confidence) out.push(t('review.reasons.confidence', { value: te(`review.values.${p.confidence}`) ? t(`review.values.${p.confidence}`) : p.confidence }))
  if (p.embed_status) out.push(t('review.reasons.embed', { value: p.embed_status }))
  if (p.play_status) out.push(t('review.reasons.playTest', { value: p.play_status }))
  const other = p.flags.filter((f) => f !== 'year_mismatch')
  if (other.length) out.push(t('review.reasons.flags', { value: other.join(', ') }))
  return out
})

function te(key: string) {
  return useNuxtApp().$i18n.te(key)
}

function openEditor() {
  startValue.value = String(props.song.start_seconds)
  startError.value = false
  editing.value = true
}

async function saveStart() {
  if (!/^\d+$/.test(startValue.value.trim())) {
    startError.value = true
    return
  }
  startError.value = false
  if (await props.save(Number.parseInt(startValue.value, 10))) editing.value = false
}

function useTime() {
  emit('use-time', (seconds) => {
    if (seconds !== null) startValue.value = String(seconds)
  })
}

const label = (action: string) => `${action}: ${props.song.artist} - ${props.song.title}`
</script>

<template>
  <li
    :data-testid="`row-${song.id}`"
    :data-song="song.id"
    :aria-busy="saving"
    class="flex flex-col gap-2 rounded-2xl border border-default bg-surface-raised p-3"
  >
    <div class="flex flex-wrap items-start justify-between gap-2">
      <div class="min-w-0 flex-1 basis-48">
        <p class="text-lg font-bold">{{ song.title }}</p>
        <p>{{ song.artist }}</p>
        <p class="text-sm text-ink-muted">
          <span class="retro text-xs">{{ song.year }}</span>
          · {{ song.tags.join(', ') }} · {{ $t('review.start', { seconds: song.start_seconds }) }}
        </p>
      </div>
      <span
        :data-testid="`status-${song.id}`"
        class="inline-flex min-h-8 items-center gap-1 rounded-full border-2 border-current px-3 text-sm font-bold"
        :class="STATUS_STYLE[song.review_status].text"
      >
        <UIcon :name="STATUS_STYLE[song.review_status].icon" class="size-4" aria-hidden="true" />
        {{ $t(`review.statuses.${song.review_status}`) }}
      </span>
    </div>

    <p v-if="reasons.length" :data-testid="`reasons-${song.id}`" class="text-sm text-ink-muted">{{ reasons.join(' · ') }}</p>

    <div class="flex flex-wrap gap-2">
      <UButton
        v-if="song.video_id"
        :data-testid="`play-${song.id}`"
        color="secondary"
        size="lg"
        class="min-h-11"
        icon="i-heroicons-play"
        :aria-label="label($t('review.play'))"
        :label="$t('review.play')"
        @click="emit('play')"
      />
      <UButton
        v-else-if="song.fallback_url"
        :data-testid="`fallback-${song.id}`"
        :to="song.fallback_url"
        target="_blank"
        rel="noopener noreferrer"
        color="secondary"
        variant="outline"
        size="lg"
        class="min-h-11"
        icon="i-heroicons-arrow-top-right-on-square"
        :label="$t('deck.fallback')"
      />
      <UButton
        :data-testid="`good-${song.id}`"
        color="success"
        variant="outline"
        size="lg"
        class="min-h-11"
        icon="i-heroicons-check"
        :loading="saving"
        :disabled="saving"
        :aria-label="label($t('review.good'))"
        :label="$t('review.good')"
        @click="emit('mark', 'good')"
      />
      <UButton
        :data-testid="`broken-${song.id}`"
        color="error"
        variant="outline"
        size="lg"
        class="min-h-11"
        icon="i-heroicons-x-mark"
        :disabled="saving"
        :aria-label="label($t('review.broken'))"
        :label="$t('review.broken')"
        @click="emit('mark', 'broken')"
      />
      <UButton
        :data-testid="`edit-start-${song.id}`"
        color="neutral"
        variant="outline"
        size="lg"
        class="min-h-11"
        icon="i-heroicons-clock"
        :aria-expanded="editing"
        :aria-label="label($t('review.editStart'))"
        :label="$t('review.editStart')"
        @click="editing ? (editing = false) : openEditor()"
      />
    </div>

    <div v-if="editing" class="flex flex-col gap-2 rounded-xl border border-default p-3">
      <label :for="`start-${song.id}`" class="text-sm font-bold">{{ $t('review.startLabel') }}</label>
      <div class="flex flex-wrap items-center gap-2">
        <UInput
          :id="`start-${song.id}`"
          v-model="startValue"
          :data-testid="`start-input-${song.id}`"
          inputmode="numeric"
          pattern="[0-9]*"
          :ui="{ base: 'min-h-11 w-28' }"
          :aria-invalid="startError"
          @keydown.enter.prevent="saveStart"
        />
        <UButton
          :data-testid="`use-time-${song.id}`"
          color="neutral"
          variant="outline"
          class="min-h-11"
          icon="i-heroicons-clock"
          :disabled="!canUseTime"
          :label="$t('review.useTime')"
          @click="useTime"
        />
        <UButton
          :data-testid="`save-start-${song.id}`"
          color="secondary"
          class="min-h-11"
          :loading="saving"
          :disabled="saving"
          :label="$t('review.saveStart')"
          @click="saveStart"
        />
      </div>
      <p v-if="startError" :data-testid="`start-error-${song.id}`" role="alert" class="text-danger">{{ $t('review.errors.start_invalid') }}</p>
    </div>

    <div v-if="error" :data-testid="`row-error-${song.id}`" role="alert" class="flex flex-wrap items-center gap-2 rounded-xl border border-danger px-4 py-3 text-danger">
      <span>{{ $t(error === 'network' ? 'errors.network' : 'errors.generic') }}</span>
      <UButton
        :data-testid="`row-retry-${song.id}`"
        color="error"
        variant="outline"
        class="min-h-11"
        icon="i-heroicons-arrow-path"
        :label="$t('review.retry')"
        @click="emit('retry')"
      />
    </div>
  </li>
</template>
