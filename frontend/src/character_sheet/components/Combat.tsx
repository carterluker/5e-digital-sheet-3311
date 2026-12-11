import { Panel, CountField, NumberField, ReadOnlyValue, TextArea } from './Primitives'
import { useSheet } from '../sheet/SheetContext'
import { formatBonus, removeAt, replaceAt } from '../constants'
import type { SheetAttack } from '../sheet/types'

const EMPTY_ATTACK: SheetAttack = { name: '', attack_bonus: '', damage: '' }
const ATTACK_INPUTS = [['name', 'Name'], ['attack_bonus', 'Atk Bonus'], ['damage', 'Damage/Type']] as const

export function CombatStats() {
	const { computed } = useSheet().sheet
	return (
		<Panel title="Combat" variant="stats">
			<ReadOnlyValue label="Armor Class" value={computed.armor_class} />
			<ReadOnlyValue label="Initiative" value={formatBonus(computed.initiative)} />
			<ReadOnlyValue label="Speed" value={`${computed.speed} ft.`} />
			{computed.armor_untrained && (
				<p className="warning">Not trained with the equipped armor: Disadvantage on Strength and Dexterity rolls, and no spellcasting.</p>
			)}
			{computed.stealth_disadvantage && <p className="note">Armor gives Disadvantage on Stealth checks.</p>}
		</Panel>
	)
}

export function HitPoints() {
	const { computed } = useSheet().sheet
	return (
		<Panel title="Hit Points" variant="stats">
			<ReadOnlyValue label="Hit Point Maximum" value={computed.max_hp} />
			<NumberField label="Current Hit Points" name="current_hp" max={computed.max_hp} />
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
			{[0, 1, 2].map((box) => (
				<input
					key={box}
					type="checkbox"
					checked={box < count}
					// Checking a box marks it and every box before it; unchecking clears it and every box after it.
					onChange={() => edits.setField(name, box < count ? box : box + 1)}
				/>
			))}
		</div>
	)
}

export function HitDiceDeathSaves() {
	const { sheet, edits } = useSheet()
	// Largest die first, e.g. d12 then d6
	const dice = Object.entries(sheet.computed.hit_dice)
		.map(([die, count]) => [Number(die), count] as const)
		.sort(([firstDie], [secondDie]) => secondDie - firstDie)
	return (
		<Panel title="Hit Dice & Death Saves">
			<ReadOnlyValue label="Hit Dice Total" value={dice.map(([die, count]) => `${count}d${die}`).join(' + ') || undefined} />
			{dice.map(([die, count]) => (
				<CountField
					key={die}
					label={`d${die} Spent`}
					value={sheet.hit_dice_spent[die] ?? 0}
					max={count}
					onChange={(spent) => edits.setHitDiceSpent(die, spent)}
				/>
			))}
			<DeathSaveRow label="Successes" name="death_save_successes" />
			<DeathSaveRow label="Failures" name="death_save_failures" />
		</Panel>
	)
}

export function Attacks() {
	const { sheet, edits } = useSheet()
	return (
		<Panel title="Attacks & Spellcasting">
			{/* Computed from equipped weapons (Inventory); read-only */}
			{sheet.computed.attacks.map((attack) => (
				<div className="attack-row computed" key={attack.name} title={attack.properties.join(', ')}>
					<span>{attack.name}</span>
					<span>{formatBonus(attack.attack_bonus)}{!attack.proficient && ' (not proficient)'}</span>
					<span>{attack.damage}{attack.range && ` · ${attack.range}`}</span>
				</div>
			))}
			{sheet.attacks.map((attack, index) => (
				<div className="attack-row" key={index}>
					{ATTACK_INPUTS.map(([key, placeholder]) => (
						<input
							key={key}
							type="text"
							placeholder={placeholder}
							value={attack[key]}
							onChange={(e) => edits.setAttacks(replaceAt(sheet.attacks, index, { ...attack, [key]: e.target.value }))}
							onBlur={edits.flush}
						/>
					))}
					<button type="button" title="Remove attack" onClick={() => edits.setAttacks(removeAt(sheet.attacks, index))}>✕</button>
				</div>
			))}
			<button type="button" onClick={() => edits.setAttacks([...sheet.attacks, EMPTY_ATTACK])}>Add attack</button>
			<TextArea name="attacks_notes" />
		</Panel>
	)
}
