import { Panel, NumberField, ReadOnlyValue, TextArea } from './Primitives'
import { useSheet } from '../sheet/SheetContext'
import { formatBonus } from '../constants'

export function CombatStats() {
	const { computed } = useSheet().sheet
	return (
		<Panel title="Combat">
			<ReadOnlyValue label="Armor Class" value={computed.armor_class} />
			<ReadOnlyValue label="Initiative" value={formatBonus(computed.initiative)} />
			<ReadOnlyValue label="Speed" value={`${computed.speed} ft.`} />
		</Panel>
	)
}

export function HitPoints() {
	const { computed } = useSheet().sheet
	return (
		<Panel title="Hit Points">
			<ReadOnlyValue label="Hit Point Maximum" value={computed.max_hp} />
			<NumberField label="Current Hit Points" name="current_hp" />
			<NumberField label="Temporary Hit Points" name="temp_hp" />
		</Panel>
	)
}

function DeathSaveRow({ label, name }: { label: string; name: 'death_save_successes' | 'death_save_failures' }) {
	const { sheet, edits } = useSheet()
	const count = sheet.fields[name]
	return (
		<div className="death-saves">
			<span>{label}</span>
			{[0, 1, 2].map((n) => (
				<input
					key={n}
					type="checkbox"
					checked={n < count}
					// Checking a box marks it and every box before it; unchecking clears it and every box after it.
					onChange={() => edits.setField(name, n < count ? n : n + 1)}
				/>
			))}
		</div>
	)
}

export function HitDiceDeathSaves() {
	const { hit_dice } = useSheet().sheet.computed
	// e.g. "3d12 + 1d6", largest die first
	const total = Object.entries(hit_dice)
		.sort(([a], [b]) => Number(b) - Number(a))
		.map(([die, count]) => `${count}d${die}`)
		.join(' + ')
	return (
		<Panel title="Hit Dice & Death Saves">
			<ReadOnlyValue label="Hit Dice Total" value={total || undefined} />
			<NumberField label="Hit Dice Spent" name="hit_dice_spent" />
			<DeathSaveRow label="Successes" name="death_save_successes" />
			<DeathSaveRow label="Failures" name="death_save_failures" />
		</Panel>
	)
}

export function Attacks() {
	const { sheet, edits } = useSheet()
	return (
		<Panel title="Attacks & Spellcasting">
			{sheet.attacks.map((attack, n) => (
				<div className="attack-row" key={n}>
					<input
						type="text"
						placeholder="Name"
						value={attack.name}
						onChange={(e) => edits.setAttack(n, { ...attack, name: e.target.value })}
						onBlur={edits.flush}
					/>
					<input
						type="text"
						placeholder="Atk Bonus"
						value={attack.attack_bonus}
						onChange={(e) => edits.setAttack(n, { ...attack, attack_bonus: e.target.value })}
						onBlur={edits.flush}
					/>
					<input
						type="text"
						placeholder="Damage/Type"
						value={attack.damage}
						onChange={(e) => edits.setAttack(n, { ...attack, damage: e.target.value })}
						onBlur={edits.flush}
					/>
					<button type="button" title="Remove attack" onClick={() => edits.removeAttack(n)}>✕</button>
				</div>
			))}
			<button type="button" onClick={edits.addAttack}>Add attack</button>
			<TextArea name="attacks_notes" />
		</Panel>
	)
}
