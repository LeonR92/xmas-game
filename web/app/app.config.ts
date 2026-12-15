export default defineAppConfig({
  ui: {
    colors: {
      // Palettes are defined once per theme in assets/css/themes.css.
      primary: 'festive',
      secondary: 'carol',
      neutral: 'carol',
      success: 'carol',
      info: 'carol',
      warning: 'carol',
      error: 'carol',
    },
    // Heroicons only (D12).
    icons: {
      arrowLeft: 'i-heroicons-arrow-left',
      arrowRight: 'i-heroicons-arrow-right',
      check: 'i-heroicons-check',
      chevronDown: 'i-heroicons-chevron-down',
      close: 'i-heroicons-x-mark',
      error: 'i-heroicons-exclamation-triangle',
      loading: 'i-heroicons-arrow-path',
    },
    button: {
      compoundVariants: [
        // Keep the label readable on hover and press in every theme.
        { color: 'primary', variant: 'solid', class: 'hover:bg-primary/90 active:bg-primary/90' },
        { color: 'secondary', variant: 'solid', class: 'hover:bg-secondary/90 active:bg-secondary/90' },
        // Judge buttons: the full token color as a 2px ring, so Correct and Wrong weigh the same.
        { color: 'success', variant: 'outline', class: 'ring-2 ring-success hover:bg-success/10' },
        { color: 'error', variant: 'outline', class: 'ring-2 ring-error hover:bg-error/10' },
      ],
    },
  },
})
