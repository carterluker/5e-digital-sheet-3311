import { Panel, Field } from './Primitives'
import { ABILITIES } from '../constants'

export function AbilityScores() {
	return (
		<Panel title="Ability Scores">
			{ABILITIES.map((a) => (
				<div className="ability" key={a}>
					<Field label={a} type="number" />
					<Field label="Modifier" type="number" />
				</div>
			))}
		</Panel>
	)
}

export function Bonuses() {
	return (
		<Panel title="Bonuses">
			<Field label="Inspiration" type="number" />
			<Field label="Proficiency Bonus" type="number" />
			<Field label="Passive Wisdom (Perception)" type="number" />
		</Panel>
	)
}

// Used for both saving throws and skills: checkbox + bonus + label per row.
export function ProficiencyList({ title, items }: { title: string; items: string[] }) {
	return (
		<Panel title={title}>
			{items.map((item) => (
				<div className="prof-row" key={item}>
					<input type="checkbox" title="Proficient" />
					<input type="number" title="Bonus" />
					<span>{item}</span>
				</div>
			))}
		</Panel>
	)
}
