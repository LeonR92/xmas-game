<script setup lang="ts">
const review = useReview()
const value = ref('')

const message = computed(() => {
  const failure = review.loginFailure.value
  if (!failure) return null
  return failure === 'network' ? 'errors.network' : `review.errors.${failure}`
})

async function submit() {
  // Success clears the field. An error never does.
  if (await review.login(value.value)) value.value = ''
}
</script>

<template>
  <form class="flex flex-col gap-4 rounded-2xl border border-default bg-surface-raised p-5" novalidate @submit.prevent>
    <h1 class="text-3xl text-secondary">{{ $t('review.title') }}</h1>
    <p class="text-ink-muted">{{ $t('review.hint') }}</p>
    <div class="flex flex-col gap-1">
      <label for="passphrase" class="font-bold">{{ $t('review.passphrase') }}</label>
      <UInput
        id="passphrase"
        v-model="value"
        data-testid="passphrase-input"
        type="password"
        class="w-full"
        :ui="{ base: 'min-h-12' }"
        autocomplete="current-password"
        enterkeyhint="go"
        @keydown.enter.prevent="submit"
      />
    </div>
    <UButton
      type="button"
      data-testid="login-button"
      size="xl"
      color="secondary"
      block
      icon="i-heroicons-lock-open"
      class="min-h-12"
      :loading="review.loggingIn.value"
      :disabled="review.loggingIn.value"
      :label="$t('review.login')"
      @click="submit"
    />
    <p v-if="message" data-testid="login-error" role="alert" class="flex items-start gap-2 rounded-xl border border-danger p-3 text-danger">
      <UIcon name="i-heroicons-exclamation-triangle" class="mt-0.5 size-5 shrink-0" aria-hidden="true" />
      <span>{{ $t(message) }}</span>
    </p>
  </form>
</template>
