import { Panel, Field, NumberField, ReadOnlyValue, TextArea, TextPanel } from './Primitives'
import { useSheet } from '../sheet/SheetContext'

export function CharacterInfo() {
	const { sheet } = useSheet()
	const classAndLevel = sheet.class_levels
		.map((c) => `${c.class_name}${c.subclass_name ? ` (${c.subclass_name})` : ''} ${c.levels}`)
		.join(' / ')

	return (
		<Panel title="Character Info" variant="banner">
			<Field label="Character Name" name="name" />
			<ReadOnlyValue label="Class & Level" value={classAndLevel || undefined} />
			<ReadOnlyValue label="Background" value={sheet.background ?? undefined} />
			<ReadOnlyValue label="Player Name" value={sheet.player_name} />
			<ReadOnlyValue label="Species" value={sheet.species ?? undefined} />
			<Field label="Alignment" name="alignment" />
			<NumberField label="Experience Points" name="experience" />
		</Panel>
	)
}

export function CharacterDetails() {
	return (
		<Panel title="Character Details" variant="banner">
			<Field label="Character Name" name="name" />
			<Field label="Age" name="age" />
			<Field label="Height" name="height" />
			<Field label="Weight" name="weight" />
			<Field label="Eyes" name="eyes" />
			<Field label="Skin" name="skin" />
			<Field label="Hair" name="hair" />
		</Panel>
	)
}

export function Personality() {
	return (
		<Panel title="Personality">
			<TextArea label="Personality Traits" name="personality_traits" />
			<TextArea label="Ideals" name="ideals" />
			<TextArea label="Bonds" name="bonds" />
			<TextArea label="Flaws" name="flaws" />
		</Panel>
	)
}

export function Appearance() {
	return <TextPanel title="Character Appearance" name="appearance" />
}

export function Backstory() {
	return <TextPanel title="Character Backstory" name="backstory" />
}

export function AlliesOrganizations() {
	return (
		<Panel title="Allies & Organizations">
			<Field label="Organization Name" name="organization_name" />
			<Field label="Symbol (image URL)" name="organization_symbol" />
			<TextArea name="allies_organizations" />
		</Panel>
	)
}
