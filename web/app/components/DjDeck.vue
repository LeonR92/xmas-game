<script setup lang="ts">
import { isDjSong } from '~/types/game'
import { INTRO_SECONDS, LAST_INTRO_STAGE } from '~/utils/intro'

const g = useGame()
const player = useYouTubePlayer()
const reduced = useReducedMotion()
const { formatNumber } = useFormat()

const host = ref<HTMLElement | null>(null)
const peek = ref(false)
const trouble = ref(false)
let mounted = false

const song = computed(() => {
  const value = g.game.value?.song
  return value && isDjSong(value) ? value : null
})
const phase = computed(() => g.game.value?.phase)
const stage = computed(() => g.game.value?.stage ?? 1)
const isSprint = computed(() => g.game.value?.category === 'intro_sprint')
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
  ensurePlayer(id)
})
watch(() => g.game.value?.turn, () => {
  peek.value = false
  trouble.value = false
})

// The clip starts inside the tap handler, so the browser allows the sound.
function play() {
  const s = song.value
  if (!s) return
  player.playClip(s.clip_start_seconds, s.clip_duration_seconds)
  if (g.can('play')) g.play()
}

function replay() {
  const s = song.value
  if (!s) return
  player.playClip(s.clip_start_seconds, s.clip_duration_seconds)
}

function nextStage() {
  const s = song.value
  if (!s) return
  player.playClip(0, INTRO_SECONDS[stage.value + 1] ?? s.clip_duration_seconds)
  g.nextStage()
}
</script>

<template>
  <section v-if="g.game.value" data-testid="dj-panel" class="flex flex-col gap-2" aria-labelledby="deck-title">
    <CategoryPanel />
    <div class="relative overflow-hidden rounded-xl border-2 border-secondary bg-surface-raised">
      <div ref="host" data-testid="player-host" class="absolute inset-0 z-0" />
      <div data-testid="deck-overlay" class="relative z-10 flex flex-wrap items-center justify-center gap-x-4 gap-y-1 bg-surface-raised p-2">
        <h2 id="deck-title" class="sr-only">{{ $t('deck.title') }}</h2>
        <CassetteArt :spinning="player.playing.value && !reduced" class="h-14 w-24 shrink-0" />
        <div class="flex min-w-0 flex-col items-center gap-1">
          <p v-if="isSprint" data-testid="stage-label" class="text-sm text-ink-muted">
            {{ $t('deck.stage', { stage: formatNumber(stage), total: formatNumber(LAST_INTRO_STAGE) }) }}
          </p>
          <p v-if="g.game.value.bet" data-testid="bet-placed" class="flex items-center gap-1 text-sm text-secondary">
            <UIcon name="i-heroicons-film" class="size-4" aria-hidden="true" />
            {{ $t('deck.betPlaced', { name: g.guesser.value?.name ?? '' }) }}
          </p>
          <div class="flex flex-wrap items-center justify-center gap-2">
            <UButton
              v-if="phase === 'betting'"
              data-testid="play-button"
              size="lg"
              color="secondary"
              icon="i-heroicons-play"
              class="min-h-12 px-6"
              :disabled="g.pending.value || !song"
              :label="$t('deck.play')"
              @click="play"
            />
            <template v-else-if="phase === 'clip'">
              <UButton
                data-testid="replay-button"
                size="lg"
                color="secondary"
                icon="i-heroicons-arrow-path"
                class="min-h-12"
                :disabled="!song"
                :label="$t('deck.replay')"
                @click="replay"
              />
              <UButton
                v-if="g.can('next_stage')"
                data-testid="next-stage-button"
                size="lg"
                color="secondary"
                variant="outline"
                icon="i-heroicons-forward"
                class="min-h-12"
                :disabled="g.pending.value"
                :label="$t('deck.nextStage')"
                @click="nextStage"
              />
            </template>
          </div>
        </div>
      </div>
    </div>

    <div v-if="phase === 'clip'" class="flex flex-col gap-1">
      <h3 class="sr-only">{{ $t('deck.judge') }}</h3>
      <p class="text-center text-xs text-ink-muted">{{ $t('deck.judgeHint', { name: g.guesser.value?.name ?? '' }) }}</p>
      <div class="grid grid-cols-2 gap-2">
        <UButton
          v-for="result in g.game.value.judge_options"
          :key="result"
          :data-testid="`judge-${result}`"
          size="lg"
          class="min-h-12 justify-center"
          :color="result === 'wrong' ? 'neutral' : 'secondary'"
          :variant="result === 'wrong' ? 'outline' : 'solid'"
          :icon="result === 'wrong' ? 'i-heroicons-x-mark' : 'i-heroicons-check'"
          :disabled="g.pending.value"
          :label="$t(`judge.${result}`)"
          @click="g.judge(result)"
        />
      </div>
    </div>

    <div class="flex flex-wrap items-center gap-2">
      <UButton
        data-testid="peek-toggle"
        color="neutral"
        variant="outline"
        size="md"
        class="min-h-11"
        :icon="peek ? 'i-heroicons-eye-slash' : 'i-heroicons-eye'"
        :aria-expanded="peek"
        aria-controls="song-peek"
        :label="peek ? $t('deck.hidePeek') : $t('deck.peek')"
        @click="peek = !peek"
      />
      <UButton
        v-if="!hasProblem && phase === 'clip'"
        data-testid="trouble-toggle"
        color="neutral"
        variant="link"
        class="min-h-11"
        :label="$t('deck.trouble')"
        @click="trouble = true"
      />
    </div>
    <div v-if="peek && song" id="song-peek" data-testid="song-peek" class="rounded-xl border border-default p-2">
      <p class="text-lg font-bold [overflow-wrap:anywhere]">{{ song.title }}</p>
      <p class="[overflow-wrap:anywhere]">{{ song.artist }}</p>
      <p class="retro mt-1 text-sm text-secondary">{{ song.year }}</p>
    </div>

    <div v-if="hasProblem" data-testid="trouble-panel" class="flex flex-col gap-2 rounded-xl border border-danger p-2">
      <p class="flex items-start gap-2 text-danger">
        <UIcon name="i-heroicons-exclamation-triangle" class="mt-0.5 size-5 shrink-0" aria-hidden="true" />
        {{ $t('deck.playerError') }}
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
        class="min-h-11"
        icon="i-heroicons-arrow-top-right-on-square"
        :label="$t('deck.fallback')"
      />
      <UButton
        v-if="g.can('next_song')"
        data-testid="next-song-button"
        color="secondary"
        size="lg"
        class="min-h-11"
        icon="i-heroicons-forward"
        :disabled="g.pending.value"
        :label="$t('deck.nextSong')"
        @click="g.nextSong()"
      />
    </div>
  </section>
</template>
