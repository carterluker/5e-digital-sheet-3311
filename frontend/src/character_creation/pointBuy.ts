// Mirrors backend/app/schemas/Characters.py.

export const ABILITIES = ['strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma'] as const
export type Ability = typeof ABILITIES[number]

export type AbilityScores = Record<Ability, number>

// Point buy (2024 rules): every score starts at 8 and may be raised to 15 using a budget of 27 points.
export const POINT_BUY_COSTS: Record<number, number> = { 8: 0, 9: 1, 10: 2, 11: 3, 12: 4, 13: 5, 14: 7, 15: 9 }
export const POINT_BUY_BUDGET = 27
export const POINT_BUY_MIN = 8
export const POINT_BUY_MAX = 15

export const STARTING_SCORES: AbilityScores = {
    strength: 8, dexterity: 8, constitution: 8, intelligence: 8, wisdom: 8, charisma: 8,
}

export function pointsSpent(scores: AbilityScores): number {
    return ABILITIES.reduce((total, ability) => total + POINT_BUY_COSTS[scores[ability]], 0)
}

export function abilityLabel(ability: string): string {
    return ability.charAt(0).toUpperCase() + ability.slice(1)
}
