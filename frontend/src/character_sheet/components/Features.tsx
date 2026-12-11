import { CountInput, Panel, TextPanel } from './Primitives'
import { useSheet } from '../sheet/SheetContext'

export function FeaturesTraits() {
	return <TextPanel title="Features & Traits" name="features_traits" />
}

export function AdditionalFeatures() {
	return <TextPanel title="Additional Features & Traits" name="additional_features" />
}

export function OtherProficiencies() {
	return <TextPanel title="Other Proficiencies & Languages" name="other_proficiencies" />
}

const RECHARGE_TEXT: Record<string, string> = {
	short_rest: 'Short or Long Rest',
	long_rest: 'Long Rest',
	none: 'Does not recharge',
}

// Limited-use features such as Rage, where the maximum is computed and only the uses spent are saved.
export function Resources() {
	const { sheet, edits } = useSheet()
	const { resources } = sheet.computed
	return (
		<Panel title="Resources">
			{resources.length === 0 && <p className="empty">No limited-use features.</p>}
			{resources.map((resource) => (
				<label className="field resource-row" key={resource.key} title={`Recharges: ${RECHARGE_TEXT[resource.recharge] ?? resource.recharge}`}>
					<span>{resource.name}</span>
					<span className="resource-used">
						<CountInput value={resource.used} max={resource.max} onChange={(used) => edits.setResourceUsed(resource.key, used)} />
						/ {resource.max} used
					</span>
				</label>
			))}
		</Panel>
	)
}
