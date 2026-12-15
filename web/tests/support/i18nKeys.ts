type Json = string | { [key: string]: Json }

export function flattenKeys(messages: Json, prefix = ''): string[] {
  if (typeof messages === 'string') return [prefix]
  return Object.entries(messages).flatMap(([key, value]) =>
    flattenKeys(value, prefix ? `${prefix}.${key}` : key),
  )
}

export function missingKeys(reference: Json, other: Json): string[] {
  const have = new Set(flattenKeys(other))
  return flattenKeys(reference).filter((key) => !have.has(key))
}
