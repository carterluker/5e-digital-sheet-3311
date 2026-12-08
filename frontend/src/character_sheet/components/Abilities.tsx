import { Panel, CheckboxField, ReadOnlyValue } from './Primitives'
import { ABILITIES, SKILLS, formatBonus } from '../constants'
import { useSheet } from '../sheet/SheetContext'

// Scores, modifiers, bonuses and proficiencies are computed by the backend, so they are display-only.

export function AbilityScores() {
	const { abilities } = useSheet().sheet.computed
	return (
		<Panel title="Ability Scores">
			{ABILITIES.map(({ key, label }) => (
				<div className="ability" key={key}>
					<span className="ability-name">{label}</span>
					<output className="ability-mod" title="Modifier">{formatBonus(abilities[key].modifier)}</output>
					<output className="ability-score" title="Score">{abilities[key].score}</output>
				</div>
			))}
		</Panel>
	)
}

export function Bonuses() {
	const { computed } = useSheet().sheet
	return (
		<Panel title="Bonuses">
			<CheckboxField label="Heroic Inspiration" name="heroic_inspiration" />
			<ReadOnlyValue label="Proficiency Bonus" value={formatBonus(computed.proficiency_bonus)} />
			<ReadOnlyValue label="Passive Wisdom (Perception)" value={computed.passive_perception} />
		</Panel>
	)
}

// One row: proficiency checkbox, bonus and label.
function ProficiencyRow({ label, bonus, proficient, expertise = false }: {
	label: string
	bonus: number
	proficient: boolean
	expertise?: boolean
}) {
	return (
		<div className="prof-row">
			<input type="checkbox" title={expertise ? 'Expertise' : 'Proficient'} checked={proficient} disabled readOnly />
			<output title="Bonus">{formatBonus(bonus)}</output>
			<span>{label}{expertise && ' (Expertise)'}</span>
		</div>
	)
}

export function SavingThrows() {
	const { abilities } = useSheet().sheet.computed
	return (
		<Panel title="Saving Throws">
			{ABILITIES.map(({ key, label }) => (
				<ProficiencyRow key={key} label={label} bonus={abilities[key].save} proficient={abilities[key].save_proficient} />
			))}
		</Panel>
	)
}

export function Skills() {
	const { skills } = useSheet().sheet.computed
	return (
		<Panel title="Skills">
			{SKILLS.map(({ key, label }) => (
				<ProficiencyRow
					key={key}
					label={label}
					bonus={skills[key].bonus}
					proficient={skills[key].proficient}
					expertise={skills[key].expertise}
				/>
			))}
		</Panel>
	)
}
