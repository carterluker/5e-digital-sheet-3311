import { Panel, Field, TextArea } from './Primitives'

export function CombatStats() {
	return (
		<Panel title="Combat">
			<Field label="Armor Class" type="number" />
			<Field label="Initiative" type="number" />
			<Field label="Speed" type="number" />
		</Panel>
	)
}

export function HitPoints() {
	return (
		<Panel title="Hit Points">
			<Field label="Hit Point Maximum" type="number" />
			<Field label="Current Hit Points" type="number" />
			<Field label="Temporary Hit Points" type="number" />
		</Panel>
	)
}

function DeathSaveRow({ label }: { label: string }) {
	return (
		<div className="death-saves">
			<span>{label}</span>
			<input type="checkbox" />
			<input type="checkbox" />
			<input type="checkbox" />
		</div>
	)
}

export function HitDiceDeathSaves() {
	return (
		<Panel title="Hit Dice & Death Saves">
			<Field label="Hit Dice Total" />
			<Field label="Hit Dice" />
			<DeathSaveRow label="Successes" />
			<DeathSaveRow label="Failures" />
		</Panel>
	)
}

export function Attacks() {
	return (
		<Panel title="Attacks & Spellcasting">
			{[0, 1, 2].map((n) => (
				<div className="attack-row" key={n}>
					<input type="text" placeholder="Name" />
					<input type="text" placeholder="Atk Bonus" />
					<input type="text" placeholder="Damage/Type" />
				</div>
			))}
			<TextArea />
		</Panel>
	)
}
