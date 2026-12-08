import { CountField, Panel, ReadOnlyValue } from './Primitives'
import { useSheet, type SpellOption } from '../sheet/SheetContext'
import { formatBonus, titleCase } from '../constants'
import type { CharacterSheet } from '../sheet/types'

// Known cantrips and prepared level 1+ spells, for the limits in computed.spell_access.
function spellCounts(sheet: CharacterSheet, spellOptions: SpellOption[] | null) {
	const levels = new Map((spellOptions ?? []).map((spell) => [spell.id, spell.level]))
	const cantrips = sheet.spells.filter((spell) => levels.get(spell.spell_id) === 0).length
	const prepared = sheet.spells.filter((spell) => spell.prepared && (levels.get(spell.spell_id) ?? 0) > 0).length
	return { cantrips, prepared }
}

// A multiclass caster has one entry per spellcasting class, shown side by side ("Wizard / Cleric").
export function SpellcastingInfo() {
	const { sheet, edits, spellOptions } = useSheet()
	const { spellcasting: casters, spell_access: access, pact_slots: pact } = sheet.computed
	const counts = spellCounts(sheet, spellOptions)
	const join = (values: string[]) => (casters.length > 0 ? values.join(' / ') : undefined)
	return (
		<Panel title="Spellcasting" variant="banner">
			<ReadOnlyValue label="Spellcasting Class" value={join(casters.map((c) => c.class_name))} />
			<ReadOnlyValue label="Spellcasting Ability" value={join(casters.map((c) => titleCase(c.ability)))} />
			<ReadOnlyValue label="Spell Save DC" value={join(casters.map((c) => String(c.save_dc)))} />
			<ReadOnlyValue label="Spell Attack Bonus" value={join(casters.map((c) => formatBonus(c.attack_bonus)))} />
			{access.cantrips_max !== null && <ReadOnlyValue label="Cantrips Known" value={`${counts.cantrips} / ${access.cantrips_max}`} />}
			{access.prepared_max !== null && <ReadOnlyValue label="Spells Prepared" value={`${counts.prepared} / ${access.prepared_max}`} />}
			{pact && (
				<CountField
					label={`Pact Slots (level ${pact.level}) Expended`}
					value={sheet.pact_slots_used}
					max={pact.count}
					onChange={edits.setPactSlotsUsed}
				/>
			)}
		</Panel>
	)
}

// One row per known spell of this level, plus an empty row for adding another (while the limits allow).
// Only spells on the character's class lists, at levels it has slots for, are offered.
function SpellRows({ level }: { level: number }) {
	const { sheet, edits, spellOptions } = useSheet()

	if (spellOptions === null) {
		return <p>Loading spells…</p>
	}

	const access = sheet.computed.spell_access
	const allowed = new Set(access.spell_ids)
	const counts = spellCounts(sheet, spellOptions)
	const spellsOfLevel = spellOptions.filter((spell) => spell.level === level)
	const levelIds = new Set(spellsOfLevel.map((spell) => spell.id))
	const known = sheet.spells.filter((spell) => levelIds.has(spell.spell_id))
	const knownIds = new Set(known.map((spell) => spell.spell_id))
	const learnable = (level === 0 || level <= access.max_level)
		&& !(level === 0 && access.cantrips_max !== null && counts.cantrips >= access.cantrips_max)
	const preparedFull = access.prepared_max !== null && counts.prepared >= access.prepared_max

	const rows = [
		...known.map((spell) => ({ spellId: spell.spell_id as number | null, prepared: spell.prepared })),
		...(learnable ? [{ spellId: null, prepared: false }] : []),
	]
	if (rows.length === 0) {
		return <p className="empty">{level > access.max_level ? `No level ${level} spell slots.` : 'No more cantrips can be learned.'}</p>
	}

	return (
		<>
			{rows.map(({ spellId, prepared }) => (
				<div className="spell-row" key={spellId ?? 'new'}>
					{level > 0 && (
						<input
							type="checkbox"
							checked={prepared}
							disabled={spellId === null || (!prepared && preparedFull)}
							title={!prepared && preparedFull ? 'You have prepared as many spells as you can.' : 'Prepared'}
							onChange={(e) => spellId !== null && edits.setSpellPrepared(spellId, e.target.checked)}
						/>
					)}
					<select
						value={spellId ?? ''}
						onChange={(e) => edits.chooseSpell(spellId, e.target.value === '' ? null : Number(e.target.value))}
					>
						<option value="">{spellId === null ? 'Add a spell…' : '(remove)'}</option>
						{spellsOfLevel
							.filter((spell) => spell.id === spellId || (!knownIds.has(spell.id) && allowed.has(spell.id)))
							.map((spell) => (
								<option key={spell.id} value={spell.id}>{spell.name}</option>
							))}
					</select>
				</div>
			))}
		</>
	)
}

export function Cantrips() {
	return (
		<Panel title="Cantrips">
			<SpellRows level={0} />
		</Panel>
	)
}

export function SpellLevel({ level }: { level: number }) {
	const { sheet, edits } = useSheet()
	const total = sheet.computed.spell_slots[level] ?? 0
	return (
		<Panel title={`Level ${level} Spells`}>
			<ReadOnlyValue label="Slots Total" value={total} />
			<CountField
				label="Slots Expended"
				value={sheet.spell_slots_used[level] ?? 0}
				max={total}
				onChange={(used) => edits.setSlotsUsed(level, used)}
			/>
			<SpellRows level={level} />
		</Panel>
	)
}
