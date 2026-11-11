export type BonusMode = 'two_one' | 'one_one_one'

export interface BonusSelection {
    mode: BonusMode
    plusTwo: string  // Used in 'two_one' mode
    plusOne: string  // Used in 'two_one' mode
}

export const EMPTY_BONUS_SELECTION: BonusSelection = { mode: 'two_one', plusTwo: '', plusOne: '' }

/** Converts a selection into the {ability: bonus} map the API expects. Incomplete selections give {}. */
export function bonusesFor(selection: BonusSelection, abilityOptions: string[]): Record<string, number> {
    if (selection.mode === 'one_one_one') {
        return Object.fromEntries(abilityOptions.map((ability) => [ability, 1]))
    }
    if (!selection.plusTwo || !selection.plusOne || selection.plusTwo === selection.plusOne) {
        return {}
    }
    return { [selection.plusTwo]: 2, [selection.plusOne]: 1 }
}
