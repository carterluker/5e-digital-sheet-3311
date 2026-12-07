import { Panel, NumberField, TextArea, TextPanel } from './Primitives'
import { CURRENCIES } from '../constants'

export function Equipment() {
	return (
		<Panel title="Equipment">
			{CURRENCIES.map((c) => (
				<NumberField key={c.name} label={c.label} name={c.name} />
			))}
			<TextArea name="equipment" />
		</Panel>
	)
}

export function Treasure() {
	return <TextPanel title="Treasure" name="treasure" />
}
