import type { RefObject } from 'react'
import type { Layout } from 'react-grid-layout'

import { resolveLayout } from '../layout'
import type { CharacterSheet, LayoutItem, SheetAttack, SheetFields, SheetItem, SheetPatch } from './types'

/*
Every save trigger on the character sheet lives in this file.

Each edit computes the next sheet from `sheetRef`, then calls `commit(next, patch)`, which stores it in
`sheetRef`, shows the change immediately and queues `patch` for autosave (see useAutosave.ts).
Components never queue saves themselves: they call these.

Amounts are capped here by the rules (current HP at max HP, slots used at slots available, ...), the same way
the server caps them (backend/app/services/limits.py), so the screen always shows what gets saved.
*/

export interface SheetEdits {
	// --- Character fields ---
	setField: <K extends keyof SheetFields>(name: K, value: SheetFields[K]) => void
	setHitDiceSpent: (die: number, spent: number) => void

	// --- Layout ---
	setLayout: (layout: Layout) => void
	resetLayout: () => void

	// --- Lists (each replaces the whole list) ---
	setAttacks: (attacks: SheetAttack[]) => void
	setItems: (items: SheetItem[]) => void

	// --- Spells and resources ---
	chooseSpell: (previousId: number | null, nextId: number | null) => void
	setSpellPrepared: (spellId: number, prepared: boolean) => void
	setSlotsUsed: (level: number, used: number) => void
	setPactSlotsUsed: (used: number) => void
	setResourceUsed: (key: string, used: number) => void

	// --- Not edits: nothing is saved ---
	flush: () => Promise<void>                          // Sends queued changes now; resolves when nothing is left
	replaceSheet: (sheet: CharacterSheet) => void  // After a rest or level up, which return the new sheet
}

function clamp(value: number, max: number): number {
	return Math.max(0, Math.min(value, max))
}

// Only the stored keys, so react-grid-layout's extra keys (moved, static, ...) don't count as changes.
function normalizeLayout(layout: readonly LayoutItem[]): LayoutItem[] {
	return layout
		.map(({ i, x, y, w, h }) => ({ i, x, y, w, h }))
		.sort((a, b) => a.i.localeCompare(b.i))
}

function sameLayout(a: readonly LayoutItem[], b: readonly LayoutItem[]): boolean {
	return JSON.stringify(normalizeLayout(a)) === JSON.stringify(normalizeLayout(b))
}

export function createSheetEdits(
	sheetRef: RefObject<CharacterSheet | null>,
	onChange: (next: CharacterSheet, patch: SheetPatch) => void,
	flush: () => Promise<void>,
): SheetEdits {
	// Edits only run after the sheet has loaded, since nothing is rendered before then.
	const current = () => sheetRef.current as CharacterSheet

	function commit(next: CharacterSheet, patch: SheetPatch) {
		sheetRef.current = next
		onChange(next, patch)
	}

	return {
		// --- Character fields ---
		setField(name, value) {
			const sheet = current()
			if (name === 'current_hp') {
				value = clamp(value as number, sheet.computed.max_hp) as typeof value
			}
			const next = { ...sheet, fields: { ...sheet.fields, [name]: value } }
			// The name is required: show a cleared name while typing, but don't save it.
			if (name === 'name' && String(value).trim() === '') {
				commit(next, {})
				return
			}
			commit(next, { fields: { [name]: value } })
		},

		setHitDiceSpent(die, spent) {
			const sheet = current()
			const used = clamp(spent, sheet.computed.hit_dice[die] ?? 0)
			commit(
				{ ...sheet, hit_dice_spent: { ...sheet.hit_dice_spent, [die]: used } },
				{ hit_dice_spent: { [die]: used } },
			)
		},

		// --- Layout ---
		setLayout(layout) {
			const sheet = current()
			// react-grid-layout reports the layout on mount too; only real moves and resizes are saved.
			if (sameLayout(layout, resolveLayout(sheet.layout))) {
				return
			}
			const normalized = normalizeLayout(layout)
			commit({ ...sheet, layout: normalized }, { layout: normalized })
		},

		resetLayout() {
			commit({ ...current(), layout: null }, { layout: null })
		},

		// --- Lists ---
		setAttacks(attacks) {
			commit({ ...current(), attacks }, { attacks })
		},

		setItems(items) {
			commit({ ...current(), items }, { items })
		},

		// --- Spells and resources ---
		// Adds (previousId null), replaces, or removes (nextId null) one known spell.
		chooseSpell(previousId, nextId) {
			const sheet = current()
			let spells = sheet.spells.filter((spell) => spell.spell_id !== previousId)
			if (nextId !== null && !spells.some((spell) => spell.spell_id === nextId)) {
				spells = [...spells, { spell_id: nextId, prepared: false }]
			}
			commit({ ...sheet, spells }, { spells })
		},

		setSpellPrepared(spellId, prepared) {
			const sheet = current()
			const spells = sheet.spells.map((spell) => (spell.spell_id === spellId ? { ...spell, prepared } : spell))
			commit({ ...sheet, spells }, { spells })
		},

		setSlotsUsed(level, used) {
			const sheet = current()
			const capped = clamp(used, sheet.computed.spell_slots[level] ?? 0)
			commit(
				{ ...sheet, spell_slots_used: { ...sheet.spell_slots_used, [level]: capped } },
				{ spell_slots_used: { [level]: capped } },
			)
		},

		setPactSlotsUsed(used) {
			const sheet = current()
			const capped = clamp(used, sheet.computed.pact_slots?.count ?? 0)
			commit({ ...sheet, pact_slots_used: capped }, { pact_slots_used: capped })
		},

		setResourceUsed(key, used) {
			const sheet = current()
			const resources = sheet.computed.resources.map((resource) => (
				resource.key === key ? { ...resource, used: clamp(used, resource.max) } : resource
			))
			const capped = resources.find((resource) => resource.key === key)?.used ?? 0
			commit({ ...sheet, computed: { ...sheet.computed, resources } }, { resources_used: { [key]: capped } })
		},

		// --- Not edits ---
		flush,

		replaceSheet(sheet) {
			commit(sheet, {})
		},
	}
}
