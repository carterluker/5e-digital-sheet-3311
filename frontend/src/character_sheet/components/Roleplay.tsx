import { Panel, Field, TextArea, TextPanel } from './Primitives'

export function CharacterInfo() {
	return (
		<Panel title="Character Info">
			<Field label="Character Name" />
			<Field label="Class & Level" />
			<Field label="Background" />
			<Field label="Player Name" />
			<Field label="Race" />
			<Field label="Alignment" />
			<Field label="Experience Points" type="number" />
		</Panel>
	)
}

export function CharacterDetails() {
	return (
		<Panel title="Character Details">
			<Field label="Character Name" />
			<Field label="Age" />
			<Field label="Height" />
			<Field label="Weight" />
			<Field label="Eyes" />
			<Field label="Skin" />
			<Field label="Hair" />
		</Panel>
	)
}

export function Personality() {
	return (
		<Panel title="Personality">
			<TextArea label="Personality Traits" />
			<TextArea label="Ideals" />
			<TextArea label="Bonds" />
			<TextArea label="Flaws" />
		</Panel>
	)
}

export function Appearance() {
	return <TextPanel title="Character Appearance" />
}

export function Backstory() {
	return <TextPanel title="Character Backstory" />
}

export function AlliesOrganizations() {
	return (
		<Panel title="Allies & Organizations">
			<Field label="Organization Name" />
			<Field label="Symbol (image URL)" />
			<TextArea />
		</Panel>
	)
}
