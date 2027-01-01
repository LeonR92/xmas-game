// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2026-12-01',
  ssr: false,
  devtools: { enabled: false },
  modules: ['@nuxt/ui', '@nuxtjs/i18n', '@nuxt/eslint'],
  css: ['~/assets/css/main.css'],
  // components/art/TreeArt.vue is <TreeArt>, not <ArtTreeArt>.
  components: [{ path: '~/components', pathPrefix: false }],
  ui: {
    colorMode: false,
    fonts: false,
  },
  icon: {
    // Heroicons only, bundled into the client build. No runtime calls to a CDN.
    provider: 'none',
    clientBundle: {
      scan: true,
      // Icons chosen by name in code (utils/categories.ts, RulesDialog.vue, Nuxt UI defaults in app.config.ts).
      icons: [
        'heroicons:musical-note', 'heroicons:sparkles', 'heroicons:gift', 'heroicons:flag', 'heroicons:star',
        'heroicons:arrow-path', 'heroicons:x-mark', 'heroicons:check', 'heroicons:chevron-down', 'heroicons:lock-open', 'heroicons:lock-closed', 'heroicons:clock', 'heroicons:magnifying-glass', 'heroicons:chevron-up',
        'heroicons:exclamation-triangle', 'heroicons:signal-slash', 'heroicons:cog-6-tooth', 'heroicons:book-open',
        'heroicons:play', 'heroicons:forward', 'heroicons:eye', 'heroicons:eye-slash', 'heroicons:link',
        'heroicons:user', 'heroicons:arrow-right', 'heroicons:arrow-right-end-on-rectangle',
        'heroicons:arrow-top-right-on-square', 'heroicons:speaker-wave', 'heroicons:question-mark-circle',
        'heroicons:heart', 'heroicons:heart-solid',
      ],
      includeCustomCollections: false,
    },
    fallbackToApi: false,
    serverBundle: false,
  },
  i18n: {
    strategy: 'no_prefix',
    defaultLocale: 'en',
    // Language detection and persistence are in useLanguage (T56, T57).
    detectBrowserLanguage: false,
    locales: [
      { code: 'de', name: 'Deutsch', language: 'de-DE' },
      { code: 'en', name: 'English', language: 'en-GB' },
      { code: 'hu', name: 'Magyar', language: 'hu-HU' },
    ],
    // English fills any key that a language file lacks (i18n.config.ts).
    vueI18n: './i18n.config.ts',
  },
  runtimeConfig: {
    public: {
      // Empty means same origin. Dev proxy and the Caddy proxy forward /api and /ws.
      apiBase: '',
    },
  },
  nitro: {
    devProxy: {
      '/api': { target: 'http://localhost:8000/api', changeOrigin: true },
      '/ws': { target: 'ws://localhost:8000/ws', ws: true, changeOrigin: true },
    },
  },
  app: {
    head: {
      title: 'Xmas Hits',
      // Sets the stored theme and language before the first paint, so there is no flash.
      script: [
        {
          innerHTML:
            "try{var d=document.documentElement,t=localStorage.getItem('xmas-theme');" +
            "d.setAttribute('data-theme',['bordeaux','pine','candy','neon'].indexOf(t)>-1?t:'bordeaux');" +
            "var l=localStorage.getItem('xmas-lang');if(['de','en','hu'].indexOf(l)>-1)d.setAttribute('lang',l)}catch(e){document.documentElement.setAttribute('data-theme','bordeaux')}",
        },
      ],
      meta: [
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { name: 'theme-color', content: '#2a0d14' },
      ],
    },
  },
  vite: {
    server: { allowedHosts: true },
  },
  eslint: { config: { stylistic: false } },
})
