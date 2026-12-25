export const ERAS = ['80s', '90s', '00s', 'modern', 'mix'] as const
export type Era = (typeof ERAS)[number]
