import { Panel, Field, TextArea, TextPanel } from './Primitives'
import { CURRENCIES } from '../constants'

export function Equipment() {
	return (
		<Panel title="Equipment">
			{CURRENCIES.map((c) => (
				<Field key={c} label={c} type="number" />
			))}
			<TextArea />
		</Panel>
	)
}

export function Treasure() {
	return <TextPanel title="Treasure" />
}
