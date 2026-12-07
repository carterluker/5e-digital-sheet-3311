import type { RefObject } from 'react'
import type { Layout } from 'react-grid-layout'

import { defaultLayout } from '../layout'
import type { CharacterSheet, LayoutItem, SheetAttack, SheetFields, SheetPatch } from './types'

/*
Every save trigger on the character sheet lives in this file.

Each edit computes the next sheet from `sheetRef`, then calls `commit(next, patch)`, which stores it in
`sheetRef`, shows the change immediately and queues `patch` for autosave (see useAutosave.ts).
Components never queue saves themselves: they call these.
*/

export interface SheetEdits {
	// --- Character fields ---
	setField: <K extends keyof SheetFields>(name: K, value: SheetFields[K]) => void

	// --- Layout ---
	setLayout: (layout: Layout) => void
	resetLayout: () => void

	// --- Attacks ---
	addAttack: () => void
	setAttack: (index: number, attack: SheetAttack) => void
	removeAttack: (index: number) => void

	// --- Spells ---
	chooseSpell: (previousId: number | null, nextId: number | null) => void
	setSpellPrepared: (spellId: number, prepared: boolean) => void
	setSlotsUsed: (level: number, used: number) => void

	// --- Not an edit: sends queued changes now (e.g. when an input loses focus) ---
	flush: () => void
}

const EMPTY_ATTACK: SheetAttack = { name: '', attack_bonus: '', damage: '' }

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
	flush: () => void,
): SheetEdits {
	// Edits only run after the sheet has loaded, since nothing is rendered before then.
	const current = () => sheetRef.current as CharacterSheet

	function commit(next: CharacterSheet, patch: SheetPatch) {
		sheetRef.current = next
		onChange(next, patch)
	}

	function commitAttacks(attacks: SheetAttack[]) {
		commit({ ...current(), attacks }, { attacks })
	}

	return {
		// --- Character fields ---
		setField(name, value) {
			const sheet = current()
			const next = { ...sheet, fields: { ...sheet.fields, [name]: value } }
			// The name is required: show a cleared name while typing, but don't save it.
			if (name === 'name' && String(value).trim() === '') {
				commit(next, {})
				return
			}
			commit(next, { fields: { [name]: value } })
		},

		// --- Layout ---
		setLayout(layout) {
			const sheet = current()
			// react-grid-layout reports the layout on mount too; only real moves and resizes are saved.
			if (sameLayout(layout, sheet.layout ?? defaultLayout)) {
				return
			}
			const normalized = normalizeLayout(layout)
			commit({ ...sheet, layout: normalized }, { layout: normalized })
		},

		resetLayout() {
			commit({ ...current(), layout: null }, { layout: null })
		},

		// --- Attacks ---
		addAttack() {
			commitAttacks([...current().attacks, EMPTY_ATTACK])
		},

		setAttack(index, attack) {
			commitAttacks(current().attacks.map((existing, n) => (n === index ? attack : existing)))
		},

		removeAttack(index) {
			commitAttacks(current().attacks.filter((_, n) => n !== index))
		},

		// --- Spells ---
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
			commit(
				{ ...sheet, spell_slots_used: { ...sheet.spell_slots_used, [level]: used } },
				{ spell_slots_used: { [level]: used } },
			)
		},

		flush,
	}
}
