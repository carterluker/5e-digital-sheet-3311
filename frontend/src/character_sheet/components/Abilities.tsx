import { Panel, CheckboxField, ReadOnlyValue } from './Primitives'
import { ABILITIES } from '../constants'

// Scores, modifiers, bonuses and proficiencies are computed from the character, so they are display-only.

export function AbilityScores() {
	return (
		<Panel title="Ability Scores">
			{ABILITIES.map((a) => (
				<div className="ability" key={a}>
					<ReadOnlyValue label={a} />
					<ReadOnlyValue label="Modifier" />
				</div>
			))}
		</Panel>
	)
}

export function Bonuses() {
	return (
		<Panel title="Bonuses">
			<CheckboxField label="Heroic Inspiration" name="heroic_inspiration" />
			<ReadOnlyValue label="Proficiency Bonus" />
			<ReadOnlyValue label="Passive Wisdom (Perception)" />
		</Panel>
	)
}

// Used for both saving throws and skills: proficiency + bonus + label per row.
export function ProficiencyList({ title, items }: { title: string; items: string[] }) {
	return (
		<Panel title={title}>
			{items.map((item) => (
				<div className="prof-row" key={item}>
					<input type="checkbox" title="Proficient" checked={false} disabled readOnly />
					<output title="Bonus">—</output>
					<span>{item}</span>
				</div>
			))}
		</Panel>
	)
}
