<script setup lang="ts">
useTheme().init()
useLanguage().init()
const { message } = useAnnouncer()
</script>

<template>
  <UApp>
    <a
      href="#main"
      class="sr-only focus:not-sr-only focus:fixed focus:left-2 focus:top-2 focus:z-50 focus:flex focus:min-h-11 focus:items-center focus:rounded-lg focus:bg-secondary focus:px-4 focus:text-inverted"
    >
      {{ $t('app.skip') }}
    </a>
    <SnowFall />
    <AppHeader />
    <main id="main" tabindex="-1" class="relative z-10 mx-auto w-full max-w-xl px-4 pb-4 pt-2 outline-none [overflow-wrap:anywhere]">
      <NuxtPage />
    </main>
    <div data-testid="live-region" role="status" aria-live="polite" aria-atomic="true" class="sr-only">{{ message }}</div>
  </UApp>
</template>
