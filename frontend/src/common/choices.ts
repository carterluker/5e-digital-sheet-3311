// Player choices, as returned by the creation-choices and level-up endpoints (backend/app/schemas/Choices.py).

export type ChoiceType = 'skill' | 'expertise' | 'ability' | 'spell' | 'feature' | 'feat'

export interface ChoiceOption {
	key: string
	name: string
	available: boolean  // false: already proficient or already known, so it can't be picked
}

export interface Choice {
	id: number
	selector_key: string
	choice_type: ChoiceType
	label: string
	count: number
	source: string
	options: ChoiceOption[]
}

export type Selections = Record<number, string[]>  // Choice id -> picked option keys

/** How many picks a choice needs: its count, or fewer when fewer options can be picked. Ability choices may
 * pick the same ability more than once, so they always need their full count. */
export function requiredPicks(choice: Choice): number {
	if (choice.choice_type === 'ability') {
		return choice.count
	}
	return Math.min(choice.count, choice.options.filter((option) => option.available).length)
}

/** Whether every choice has all of its picks. */
export function selectionsComplete(choices: Choice[], selections: Selections): boolean {
	return choices.every((choice) => (selections[choice.id] ?? []).length === requiredPicks(choice))
}

/** Only the selections for choices that are still offered. */
export function keepOffered(choices: Choice[], selections: Selections): Selections {
	const ids = new Set(choices.map((choice) => choice.id))
	return Object.fromEntries(Object.entries(selections).filter(([id]) => ids.has(Number(id))))
}
