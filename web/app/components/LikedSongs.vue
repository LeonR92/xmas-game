<template>
  <section data-testid="liked-songs" class="rounded-2xl border border-default bg-surface-raised p-4" aria-labelledby="liked-title">
    <h2 id="liked-title" class="text-xl text-secondary">{{ $t('liked.title') }}</h2>
    <LikedList class="mt-2" />
  </section>
</template>
