<script setup lang="ts">
import { isDjSong } from '~/types/game'

const g = useGame()
const player = useYouTubePlayer()
const reduced = useReducedMotion()

const host = ref<HTMLElement | null>(null)
const peek = ref(false)
const trouble = ref(false)
const started = ref(false)
let mounted = false

const song = computed(() => {
  const value = g.game.value?.song
  return value && isDjSong(value) ? value : null
})
const hasProblem = computed(() => trouble.value || player.errorCode.value !== null || !song.value?.video_id)

function ensurePlayer(videoId: string | undefined) {
  if (!videoId || !host.value) return
  if (!mounted) {
    mounted = true
    void player.mount(host.value, videoId)
  } else {
    player.load(videoId)
  }
}

onMounted(() => ensurePlayer(song.value?.video_id))
watch(() => song.value?.video_id, (id) => {
  trouble.value = false
  started.value = false
  ensurePlayer(id)
})
watch(() => g.game.value?.turn, () => {
  peek.value = false
  trouble.value = false
  started.value = false
})

// The clip starts inside the tap handler, so the browser allows the sound. The server needs no message.
function play() {
  const s = song.value
  if (!s) return
  player.playClip(s.clip_start_seconds, s.clip_duration_seconds)
  started.value = true
}
</script>

<template>
  <section v-if="g.game.value" data-testid="dj-panel" class="flex flex-col gap-2 short:grid short:grid-cols-2 short:gap-x-4" aria-labelledby="deck-title">
    <CategoryPanel class="short:col-span-2" />
    <div class="relative overflow-hidden rounded-xl border border-default bg-surface-raised">
      <div ref="host" data-testid="player-host" class="absolute inset-0 z-0" />
      <div data-testid="deck-overlay" class="relative z-10 flex flex-wrap items-center justify-center gap-x-4 gap-y-2 bg-surface-raised p-3">
        <h2 id="deck-title" class="sr-only">{{ $t('deck.title') }}</h2>
        <CassetteArt :spinning="player.playing.value && !reduced" class="h-14 w-24 shrink-0 max-[22.4rem]:h-10 max-[22.4rem]:w-16" />
        <div class="flex min-w-0 flex-col items-center gap-1">
          <div class="flex flex-wrap items-center justify-center gap-2">
            <UButton
              :data-testid="started ? 'replay-button' : 'play-button'"
              size="xl"
              color="secondary"
              :variant="hasProblem ? 'outline' : 'solid'"
              :icon="started ? 'i-heroicons-arrow-path' : 'i-heroicons-play'"
              class="min-h-12 px-6"
              :disabled="!song"
              :label="started ? $t('deck.replay') : $t('deck.play')"
              @click="play"
            />
          </div>
        </div>
      </div>
    </div>

    <div class="flex flex-col gap-1 short:justify-center">
      <h3 class="sr-only">{{ $t('deck.judge') }}</h3>
      <p class="text-center text-xs text-ink-muted">{{ $t('deck.judgeHint', { name: g.guesser.value?.name ?? '' }) }}</p>
      <div class="grid grid-cols-3 gap-2">
        <UButton
          v-for="result in g.game.value.judge_options"
          :key="result"
          :data-testid="`judge-${result}`"
          size="lg"
          class="min-h-12 justify-center gap-1.5 px-2 text-sm font-bold max-[22.4rem]:flex-col max-[22.4rem]:gap-0.5 sm:text-base"
          :ui="{ label: 'w-min min-w-0 [overflow-wrap:break-word] sm:w-auto short:w-min' }"
          :color="result === 'none' ? 'error' : 'success'"
          variant="outline"
          :icon="result === 'none' ? 'i-heroicons-x-mark' : 'i-heroicons-check'"
          :disabled="g.pending.value"
          :label="$t(`judge.${result}`)"
          @click="g.judge(result)"
        />
      </div>
    </div>

    <div class="flex flex-wrap items-center justify-between gap-x-2 short:col-span-2">
      <UButton
        data-testid="peek-toggle"
        color="neutral"
        variant="ghost"
        size="md"
        class="min-h-11 px-0 text-ink-muted"
        :icon="peek ? 'i-heroicons-eye-slash' : 'i-heroicons-eye'"
        :aria-expanded="peek"
        aria-controls="song-peek"
        :label="peek ? $t('deck.hidePeek') : $t('deck.peek')"
        @click="peek = !peek"
      />
      <UButton
        v-if="!hasProblem"
        data-testid="trouble-toggle"
        color="neutral"
        variant="ghost"
        class="min-h-11 px-0 text-ink-muted"
        :label="$t('deck.trouble')"
        @click="trouble = true"
      />
    </div>
    <div v-if="peek && song" id="song-peek" data-testid="song-peek" class="rounded-xl border border-default bg-surface px-4 py-3 short:col-span-2">
      <p class="text-lg font-bold [overflow-wrap:anywhere]">{{ song.title }}</p>
      <p class="[overflow-wrap:anywhere]">{{ song.artist }}</p>
      <p class="retro mt-1 text-sm text-secondary">{{ song.year }}</p>
    </div>

    <div v-if="hasProblem" data-testid="trouble-panel" class="flex flex-col gap-3 rounded-xl border border-danger px-4 py-3 short:col-span-2">
      <p class="flex items-start gap-2 text-danger">
        <UIcon name="i-heroicons-exclamation-triangle" class="mt-0.5 size-5 shrink-0" aria-hidden="true" />
        {{ $t('deck.playerError') }}
        <span v-if="player.errorCode.value !== null">({{ player.errorCode.value }})</span>
      </p>
      <UButton
        v-if="song?.fallback_url"
        data-testid="fallback-link"
        :to="song.fallback_url"
        target="_blank"
        rel="noopener noreferrer"
        color="secondary"
        variant="outline"
        size="lg"
        class="min-h-11 justify-center"
        icon="i-heroicons-arrow-top-right-on-square"
        :label="$t('deck.fallback')"
      />
      <UButton
        v-if="g.can('next_song')"
        data-testid="next-song-button"
        color="secondary"
        size="lg"
        class="min-h-11 justify-center"
        icon="i-heroicons-forward"
        :disabled="g.pending.value"
        :label="$t('deck.nextSong')"
        @click="g.nextSong()"
      />
    </div>
  </section>
</template>
