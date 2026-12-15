/** Number formats follow the language of the device (R19). Years are never formatted. */
export function useFormat() {
  const { locale } = useLanguage()
  const formatNumber = (value: number) => new Intl.NumberFormat(locale.value).format(value)
  return { formatNumber }
}
