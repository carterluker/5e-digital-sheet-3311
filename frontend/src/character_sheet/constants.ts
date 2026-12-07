export const ABILITIES = ['Strength', 'Dexterity', 'Constitution', 'Intelligence', 'Wisdom', 'Charisma']

export const SKILLS = [
	'Acrobatics (Dex)', 'Animal Handling (Wis)', 'Arcana (Int)', 'Athletics (Str)',
	'Deception (Cha)', 'History (Int)', 'Insight (Wis)', 'Intimidation (Cha)',
	'Investigation (Int)', 'Medicine (Wis)', 'Nature (Int)', 'Perception (Wis)',
	'Performance (Cha)', 'Persuasion (Cha)', 'Religion (Int)', 'Sleight of Hand (Dex)',
	'Stealth (Dex)', 'Survival (Wis)',
]

export const CURRENCIES = [
	{ label: 'CP', name: 'copper' },
	{ label: 'SP', name: 'silver' },
	{ label: 'EP', name: 'electrum' },
	{ label: 'GP', name: 'gold' },
	{ label: 'PP', name: 'platinum' },
] as const

export const SPELL_LEVELS = [1, 2, 3, 4, 5, 6, 7, 8, 9]
