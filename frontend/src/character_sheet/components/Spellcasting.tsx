import { Panel, Field, TextPanel } from './Primitives'
import { SPELL_ROWS } from '../constants'

export function SpellcastingInfo() {
	return (
		<Panel title="Spellcasting">
			<Field label="Spellcasting Class" />
			<Field label="Spellcasting Ability" />
			<Field label="Spell Save DC" type="number" />
			<Field label="Spell Attack Bonus" type="number" />
		</Panel>
	)
}

export function Cantrips() {
	return <TextPanel title="Cantrips" />
}

export function SpellLevel({ level }: { level: number }) {
	return (
		<Panel title={`Level ${level} Spells`}>
			<Field label="Slots Total" type="number" />
			<Field label="Slots Expended" type="number" />
			{Array.from({ length: SPELL_ROWS }, (_, n) => (
				<div className="spell-row" key={n}>
					<input type="checkbox" title="Prepared" />
					<input type="text" placeholder="Spell name" />
				</div>
			))}
		</Panel>
	)
}
