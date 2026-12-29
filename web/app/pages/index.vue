<script setup lang="ts">
import { ERAS, type Era } from '~/utils/eras'
import { cleanCode, codeError, nameError } from '~/utils/validation'

const route = useRoute()
const { create, join, status, error, clearError } = useRoom()

const name = ref('')
const era = ref<Era>('mix')
const code = ref(typeof route.query.code === 'string' ? cleanCode(route.query.code) : '')
const localError = ref<string | null>(null)
const busy = computed(() => status.value === 'loading')
const message = computed(() => {
  const key = localError.value ?? (error.value ? `errors.${error.value}` : null)
  return key
})

function check(requireCode: boolean): boolean {
  const problem = nameError(name.value) ?? (requireCode ? codeError(code.value) : null)
  localError.value = problem
  return problem === null
}

async function afterSeat(seat: { code: string } | null) {
  if (seat) await navigateTo(`/room/${seat.code}`)
}

async function onCreate() {
  clearError()
  if (!check(false)) return
  await afterSeat(await create(name.value, era.value))
}

async function onJoin() {
  clearError()
  if (!check(true)) return
  await afterSeat(await join(code.value, name.value))
}

onMounted(() => clearError())
</script>

<template>
  <div class="flex flex-col gap-6">
    <section class="text-center">
      <TreeArt class="mx-auto mb-2 h-20 w-16 sm:h-24 sm:w-20" />
      <h1 class="text-4xl text-secondary">{{ $t('start.title') }}</h1>
      <p class="mt-2 text-balance text-ink-muted sm:text-lg">{{ $t('start.subtitle') }}</p>
    </section>

    <form class="flex flex-col gap-5 rounded-2xl border border-default bg-surface-raised p-5" novalidate @submit.prevent>
      <UFormField :label="$t('start.nameLabel')" size="xl">
        <UInput
          v-model="name"
          data-testid="name-input"
          class="w-full"
          :ui="{ base: 'min-h-12' }"
          autocomplete="nickname"
          enterkeyhint="go"
          maxlength="40"
          :placeholder="$t('start.namePlaceholder')"
          :aria-invalid="message !== null && (localError === 'errors.name_required' || localError === 'errors.name_too_long')"
          size="xl"
          @keydown.enter.prevent="onCreate"
        />
      </UFormField>

      <fieldset class="min-w-0">
        <legend class="mb-2 font-medium">{{ $t('start.eraLabel') }}</legend>
        <div class="flex flex-wrap gap-2">
          <label
            v-for="id in ERAS"
            :key="id"
            class="flex min-h-11 max-w-full flex-auto cursor-pointer items-center justify-center gap-2 rounded-lg border-2 border-default px-3 has-[:checked]:border-secondary has-[:checked]:font-bold has-[:checked]:bg-elevated"
          >
            <input v-model="era" type="radio" name="era" :value="id" :data-testid="`era-option-${id}`" class="size-4 accent-[var(--ui-secondary)]">
            {{ $t(`start.eras.${id}`) }}
          </label>
        </div>
      </fieldset>

      <div class="flex flex-col gap-2">
        <UButton
          type="button"
          data-testid="new-room-button"
          size="xl"
          color="secondary"
          block
          icon="i-heroicons-sparkles"
          class="min-h-12"
          :loading="busy"
          :disabled="busy"
          :label="busy ? $t('start.working') : $t('start.newRoom')"
          @click="onCreate"
        />
        <p class="text-center text-sm text-ink-muted">{{ $t('start.newRoomHint') }}</p>
      </div>

      <div class="flex items-center gap-3 text-ink-muted" role="separator">
        <span class="h-px flex-1 bg-ink-muted/40" aria-hidden="true" />
        <span>{{ $t('start.or') }}</span>
        <span class="h-px flex-1 bg-ink-muted/40" aria-hidden="true" />
      </div>

      <UFormField :label="$t('start.joinHeading')" :description="$t('start.codeHint')" size="xl">
        <UInput
          v-model="code"
          data-testid="code-input"
          class="retro w-full uppercase"
          :ui="{ base: 'min-h-12' }"
          autocomplete="off"
          autocapitalize="characters"
          spellcheck="false"
          maxlength="4"
          enterkeyhint="go"
          :aria-label="$t('start.codeLabel')"
          size="xl"
          @keydown.enter.prevent="onJoin"
        />
      </UFormField>
      <UButton
        type="button"
        data-testid="join-button"
        size="xl"
        color="secondary"
        variant="outline"
        block
        icon="i-heroicons-arrow-right-end-on-rectangle"
        class="min-h-12"
        :loading="busy"
        :disabled="busy"
        :label="$t('start.join')"
        @click="onJoin"
      />

      <p v-if="message" data-testid="form-error" role="alert" class="flex items-start gap-2 rounded-xl border border-danger px-4 py-3 text-danger">
        <UIcon name="i-heroicons-exclamation-triangle" class="mt-0.5 size-5 shrink-0" aria-hidden="true" />
        <span>{{ $t(message) }}</span>
      </p>
    </form>
  </div>
</template>
