import { describe, expect, it } from 'vitest'
import { pickLanguage } from '../../app/utils/language'

describe('pickLanguage (T56, G39, G40)', () => {
  it.each([
    [['de-DE'], 'de'],
    [['de-AT'], 'de'],
    [['en-GB'], 'en'],
    [['hu-HU'], 'hu'],
    [['fr-FR'], 'en'],
    [[], 'en'],
    [['xx-YY', 'zz'], 'en'],
    [['fr-FR', 'hu'], 'hu'],
    [['HU'], 'hu'],
  ])('%j -> %s', (languages, expected) => {
    expect(pickLanguage(languages)).toBe(expected)
  })
})
