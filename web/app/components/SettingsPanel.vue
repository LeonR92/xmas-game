<script setup lang="ts">
import { THEMES } from '~/utils/themes'
import { LANGUAGES } from '~/utils/language'

const { theme, set: setTheme } = useTheme()
const { locale, set: setLanguage } = useLanguage()

const LANGUAGE_NAMES: Record<string, string> = { de: 'Deutsch', en: 'English', hu: 'Magyar' }
</script>

<template>
  <section
    id="settings-panel"
    data-testid="settings-panel"
    class="mx-auto w-full max-w-xl rounded-2xl border border-default bg-surface-raised p-4"
    :aria-label="$t('settings.title')"
  >
    <fieldset class="mb-4">
      <legend class="mb-2 font-display text-xl text-secondary">{{ $t('settings.theme') }}</legend>
      <div class="grid gap-2 sm:grid-cols-2">
        <label
          v-for="id in THEMES"
          :key="id"
          class="flex min-h-11 cursor-pointer items-center gap-3 rounded-xl border-2 border-default px-3 py-2 has-[:checked]:border-secondary has-[:checked]:bg-elevated"
        >
          <input
            type="radio"
            name="theme"
            class="size-5 accent-[var(--ui-secondary)]"
            :data-testid="`theme-option-${id}`"
            :value="id"
            :checked="theme === id"
            @change="setTheme(id)"
          >
          <span :data-theme-swatch="id" class="flex shrink-0 gap-1" aria-hidden="true">
            <span class="size-4 rounded-full border border-ink bg-primary-700" />
            <span class="size-4 rounded-full border border-ink bg-secondary-400" />
          </span>
          <span>{{ $t(`settings.themes.${id}`) }}</span>
        </label>
      </div>
    </fieldset>
    <fieldset>
      <legend class="mb-2 font-display text-xl text-secondary">{{ $t('settings.language') }}</legend>
      <div class="grid gap-2 sm:grid-cols-3">
        <label
          v-for="code in LANGUAGES"
          :key="code"
          class="flex min-h-11 cursor-pointer items-center gap-3 rounded-xl border-2 border-default px-3 py-2 has-[:checked]:border-secondary has-[:checked]:bg-elevated"
        >
          <input
            type="radio"
            name="language"
            class="size-5 accent-[var(--ui-secondary)]"
            :data-testid="`lang-option-${code}`"
            :value="code"
            :checked="locale === code"
            :lang="code"
            @change="setLanguage(code)"
          >
          <span :lang="code">{{ LANGUAGE_NAMES[code] }}</span>
        </label>
      </div>
    </fieldset>
  </section>
</template>
