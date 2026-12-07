import { useMemo } from 'react'
import { useParams } from 'react-router'
import ReactGridLayout, { useContainerWidth } from 'react-grid-layout'
import 'react-grid-layout/css/styles.css'

import './character_sheet.css'

import { defaultLayout } from './layout'
import { ABILITIES, SKILLS, SPELL_LEVELS } from './constants'

import { SheetContext, type SpellOption } from './sheet/SheetContext'
import { useCharacterSheet } from './sheet/useCharacterSheet'
import type { SaveStatus } from './sheet/useAutosave'
import { useModelList } from '../character_creation/useModelList'

import { AbilityScores, Bonuses, ProficiencyList } from './components/Abilities'
import { CombatStats, HitPoints, HitDiceDeathSaves, Attacks } from './components/Combat'
import { CharacterInfo, CharacterDetails, Personality, Appearance, Backstory, AlliesOrganizations } from './components/Roleplay'
import { FeaturesTraits, AdditionalFeatures, OtherProficiencies } from './components/Features'
import { Equipment, Treasure } from './components/Inventory'
import { SpellcastingInfo, Cantrips, SpellLevel } from './components/Spellcasting'

const SAVE_STATUS_TEXT: Record<SaveStatus, string> = {
	saved: 'All changes saved',
	pending: 'Unsaved changes…',
	saving: 'Saving…',
	error: 'Some changes could not be saved',
}

function CharacterSheetPage() {
	const { id } = useParams()
	const { width, containerRef } = useContainerWidth()
	const { sheet, error, edits, saveStatus } = useCharacterSheet(id)
	const { items: spellOptions } = useModelList<SpellOption>('/api/model/spell/')

	const context = useMemo(
		() => (sheet ? { sheet, edits, spellOptions } : null),
		[sheet, edits, spellOptions],
	)

	return (
		<div ref={containerRef} className="sheet">
			{error && <p>{error}</p>}
			{!error && !context && <p>Loading…</p>}
			{context && (
				<SheetContext value={context}>
					<div className="sheet-header">
						<h2>{context.sheet.fields.name}</h2>
						<span className="save-status">{SAVE_STATUS_TEXT[saveStatus]}</span>
						<button type="button" onClick={edits.resetLayout}>Reset Layout</button>
					</div>
					<ReactGridLayout
						layout={context.sheet.layout ?? defaultLayout}
						onLayoutChange={edits.setLayout}
						width={width}
						gridConfig={{ cols: 12, rowHeight: 30 }}
						dragConfig={{ handle: '.panel-header' }}
					>
						{/* --- Page 1 --- */}
						<div key="character-info"><CharacterInfo /></div>
						<div key="ability-scores"><AbilityScores /></div>
						<div key="bonuses"><Bonuses /></div>
						<div key="saving-throws"><ProficiencyList title="Saving Throws" items={ABILITIES} /></div>
						<div key="skills"><ProficiencyList title="Skills" items={SKILLS} /></div>
						<div key="combat-stats"><CombatStats /></div>
						<div key="hit-points"><HitPoints /></div>
						<div key="hit-dice-death-saves"><HitDiceDeathSaves /></div>
						<div key="attacks"><Attacks /></div>
						<div key="personality"><Personality /></div>
						<div key="features-traits"><FeaturesTraits /></div>
						<div key="proficiencies"><OtherProficiencies /></div>
						<div key="equipment"><Equipment /></div>

						{/* --- Page 2 --- */}
						<div key="appearance-info"><CharacterDetails /></div>
						<div key="appearance"><Appearance /></div>
						<div key="allies"><AlliesOrganizations /></div>
						<div key="backstory"><Backstory /></div>
						<div key="additional-features"><AdditionalFeatures /></div>
						<div key="treasure"><Treasure /></div>

						{/* --- Page 3 --- */}
						<div key="spellcasting-info"><SpellcastingInfo /></div>
						<div key="cantrips"><Cantrips /></div>
						{SPELL_LEVELS.map((level) => (
							<div key={`spells-${level}`}><SpellLevel level={level} /></div>
						))}
					</ReactGridLayout>
				</SheetContext>
			)}
		</div>
	)
}

export default CharacterSheetPage
