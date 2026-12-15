export const MAX_NAME = 20
export const CODE_PATTERN = /^[A-HJ-NP-Z]{4}$/

export function cleanName(value: string): string {
  return value.trim()
}

/** Returns an i18n error key or null (G1). The server validates again. */
export function nameError(value: string): string | null {
  const name = cleanName(value)
  if (name.length < 1) return 'errors.name_required'
  if (name.length > MAX_NAME) return 'errors.name_too_long'
  return null
}

export function cleanCode(value: string): string {
  return value.trim().toUpperCase()
}

/** A malformed code is "room not found" (G2). */
export function codeError(value: string): string | null {
  return CODE_PATTERN.test(cleanCode(value)) ? null : 'errors.room_not_found'
}
