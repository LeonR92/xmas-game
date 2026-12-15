import { TREE_SQUARE } from '~/utils/board'

/**
 * The numbers of the rules. The rules dialog, the card texts and the help texts read them from
 * here, so the texts in the language files carry placeholders and no digits (A4).
 * The server decides the real moves (backend/app/game/rules.py). Keep both in step.
 */
export interface Rules {
  treeSquare: number
  scoring: { both: number; one: number; none: number }
  christmasExtra: number
  sleighBoost: number
}

export const RULES: Rules = {
  treeSquare: TREE_SQUARE,
  scoring: { both: 3, one: 2, none: 1 },
  christmasExtra: 1,
  sleighBoost: 2,
}
