import { Panel, ReadOnlyValue } from './Primitives'
import { useSheet } from '../sheet/SheetContext'
import { formatBonus, titleCase } from '../constants'

// A multiclass caster has one entry per spellcasting class, shown side by side ("Wizard / Cleric").
export function SpellcastingInfo() {
	const casters = useSheet().sheet.computed.spellcasting
	const join = (values: string[]) => (casters.length > 0 ? values.join(' / ') : undefined)
	return (
		<Panel title="Spellcasting">
			<ReadOnlyValue label="Spellcasting Class" value={join(casters.map((c) => c.class_name))} />
			<ReadOnlyValue label="Spellcasting Ability" value={join(casters.map((c) => titleCase(c.ability)))} />
			<ReadOnlyValue label="Spell Save DC" value={join(casters.map((c) => String(c.save_dc)))} />
			<ReadOnlyValue label="Spell Attack Bonus" value={join(casters.map((c) => formatBonus(c.attack_bonus)))} />
		</Panel>
	)
}

// One row per known spell of this level, plus an empty row for adding another.
function SpellRows({ level }: { level: number }) {
	const { sheet, edits, spellOptions } = useSheet()

	if (spellOptions === null) {
		return <p>Loading spells…</p>
	}

	const spellsOfLevel = spellOptions.filter((spell) => spell.level === level)
	const levelIds = new Set(spellsOfLevel.map((spell) => spell.id))
	const known = sheet.spells.filter((spell) => levelIds.has(spell.spell_id))
	const knownIds = new Set(known.map((spell) => spell.spell_id))

	const rows = [...known.map((spell) => ({ spellId: spell.spell_id, prepared: spell.prepared })), { spellId: null, prepared: false }]

	return (
		<>
			{rows.map(({ spellId, prepared }) => (
				<div className="spell-row" key={spellId ?? 'new'}>
					{level > 0 && (
						<input
							type="checkbox"
							title="Prepared"
							checked={prepared}
							disabled={spellId === null}
							onChange={(e) => spellId !== null && edits.setSpellPrepared(spellId, e.target.checked)}
						/>
					)}
					<select
						value={spellId ?? ''}
						onChange={(e) => edits.chooseSpell(spellId, e.target.value === '' ? null : Number(e.target.value))}
					>
						<option value="">{spellId === null ? 'Add a spell…' : '(remove)'}</option>
						{spellsOfLevel
							.filter((spell) => spell.id === spellId || !knownIds.has(spell.id))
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
	return (
		<Panel title={`Level ${level} Spells`}>
			<ReadOnlyValue label="Slots Total" value={sheet.computed.spell_slots[level] ?? 0} />
			<label className="field">
				<span>Slots Expended</span>
				<input
					type="number"
					min={0}
					value={sheet.spell_slots_used[level] ?? 0}
					onChange={(e) => {
						const value = e.target.value === '' ? 0 : Number.parseInt(e.target.value, 10)
						if (Number.isInteger(value) && value >= 0) {
							edits.setSlotsUsed(level, value)
						}
					}}
					onBlur={edits.flush}
				/>
			</label>
			<SpellRows level={level} />
		</Panel>
	)
}
