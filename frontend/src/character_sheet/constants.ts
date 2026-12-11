// Keys match the backend's Ability and Skill enums (computed.abilities / computed.skills).

export const ABILITIES = [
	{ key: 'strength', label: 'Strength' },
	{ key: 'dexterity', label: 'Dexterity' },
	{ key: 'constitution', label: 'Constitution' },
	{ key: 'intelligence', label: 'Intelligence' },
	{ key: 'wisdom', label: 'Wisdom' },
	{ key: 'charisma', label: 'Charisma' },
] as const

export const SKILLS = [
	{ key: 'acrobatics', label: 'Acrobatics (Dex)' },
	{ key: 'animal_handling', label: 'Animal Handling (Wis)' },
	{ key: 'arcana', label: 'Arcana (Int)' },
	{ key: 'athletics', label: 'Athletics (Str)' },
	{ key: 'deception', label: 'Deception (Cha)' },
	{ key: 'history', label: 'History (Int)' },
	{ key: 'insight', label: 'Insight (Wis)' },
	{ key: 'intimidation', label: 'Intimidation (Cha)' },
	{ key: 'investigation', label: 'Investigation (Int)' },
	{ key: 'medicine', label: 'Medicine (Wis)' },
	{ key: 'nature', label: 'Nature (Int)' },
	{ key: 'perception', label: 'Perception (Wis)' },
	{ key: 'performance', label: 'Performance (Cha)' },
	{ key: 'persuasion', label: 'Persuasion (Cha)' },
	{ key: 'religion', label: 'Religion (Int)' },
	{ key: 'sleight_of_hand', label: 'Sleight of Hand (Dex)' },
	{ key: 'stealth', label: 'Stealth (Dex)' },
	{ key: 'survival', label: 'Survival (Wis)' },
] as const

export const CURRENCIES = [
	{ label: 'CP', name: 'copper' },
	{ label: 'SP', name: 'silver' },
	{ label: 'EP', name: 'electrum' },
	{ label: 'GP', name: 'gold' },
	{ label: 'PP', name: 'platinum' },
] as const

export const SPELL_LEVELS = [1, 2, 3, 4, 5, 6, 7, 8, 9]

/** Shows a bonus with its sign: +3, +0, -1. */
export function formatBonus(bonus: number): string {
	return bonus >= 0 ? `+${bonus}` : `${bonus}`
}

/** Converts a key to title case, e.g. "sleight_of_hand" to "Sleight Of Hand". */
export function titleCase(key: string): string {
	return key.split('_').map((word) => word.charAt(0).toUpperCase() + word.slice(1)).join(' ')
}

// --- List Helpers ---

export function replaceAt<T>(list: readonly T[], index: number, value: T): T[] {
	return list.map((existing, position) => (position === index ? value : existing))
}

export function removeAt<T>(list: readonly T[], index: number): T[] {
	return list.filter((_, position) => position !== index)
}
