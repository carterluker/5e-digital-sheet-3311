// Mirrors backend/app/schemas/Sheet.py.

export interface SheetFields {
	name: string
	alignment: string | null
	experience: number
	current_hp: number
	temp_hp: number
	hit_dice_spent: number
	heroic_inspiration: boolean
	death_save_successes: number
	death_save_failures: number

	copper: number
	silver: number
	electrum: number
	gold: number
	platinum: number

	age: string
	height: string
	weight: string
	eyes: string
	skin: string
	hair: string

	personality_traits: string
	ideals: string
	bonds: string
	flaws: string
	appearance: string
	backstory: string
	allies_organizations: string
	organization_name: string
	organization_symbol: string
	features_traits: string
	additional_features: string
	other_proficiencies: string
	equipment: string
	treasure: string
	attacks_notes: string
}

type FieldNamesOfType<T> = { [K in keyof SheetFields]: SheetFields[K] extends T ? K : never }[keyof SheetFields]

export type TextFieldName = FieldNamesOfType<string | null>
export type NumberFieldName = FieldNamesOfType<number>
export type BooleanFieldName = FieldNamesOfType<boolean>

export interface LayoutItem {
	i: string
	x: number
	y: number
	w: number
	h: number
}

export interface SheetSpell {
	spell_id: number
	prepared: boolean
}

export interface SheetAttack {
	name: string
	attack_bonus: string
	damage: string
}

export interface SheetClassLevel {
	class_name: string
	subclass_name: string | null
	levels: number
}

export interface AbilityStats {
	score: number
	modifier: number
	save: number
	save_proficient: boolean
}

export interface SkillStats {
	ability: string
	bonus: number
	proficient: boolean
	expertise: boolean
}

export interface SpellcastingStats {
	class_name: string
	ability: string
	save_dc: number
	attack_bonus: number
}

export interface ResourceStats {
	key: string
	name: string
	max: number
	used: number
	recharge: string
}

// Computed by the backend (services/derived.py). Read-only on the sheet.
export interface ComputedStats {
	level: number
	proficiency_bonus: number
	abilities: Record<string, AbilityStats>   // Ability key (e.g. "strength") -> stats
	skills: Record<string, SkillStats>        // Skill key (e.g. "sleight_of_hand") -> stats
	passive_perception: number
	initiative: number
	speed: number
	armor_class: number
	max_hp: number
	hit_dice: Record<number, number>          // Die size -> count
	spellcasting: SpellcastingStats[]
	spell_slots: Record<number, number>       // Spell level -> slots
	pact_slots: { level: number; count: number } | null
	resources: ResourceStats[]
	proficiencies: Record<string, string[]>   // "armor", "weapon", "tool", "language" -> names
	senses: { name: string; range: number }[]
	resistances: string[]
}

export interface CharacterSheet {
	id: number
	fields: SheetFields
	computed: ComputedStats

	// Display-only
	player_name: string
	species: string | null
	background: string | null
	class_levels: SheetClassLevel[]

	layout: LayoutItem[] | null          // null = default layout
	spells: SheetSpell[]
	attacks: SheetAttack[]
	spell_slots_used: Record<number, number>  // Spell level -> slots expended
}

// Body of PATCH /api/characters/{id}/sheet/. Only the sections present are saved.
export interface SheetPatch {
	fields?: Partial<SheetFields>
	layout?: LayoutItem[] | null         // null resets to the default layout
	spells?: SheetSpell[]                // Replaces the whole list
	attacks?: SheetAttack[]              // Replaces the whole list
	spell_slots_used?: Record<number, number>
}
