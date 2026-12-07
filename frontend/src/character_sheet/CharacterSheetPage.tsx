import { useState } from 'react'
import ReactGridLayout, { useContainerWidth, type Layout } from 'react-grid-layout'
import 'react-grid-layout/css/styles.css'

import './character_sheet.css'

import { defaultLayout } from './layout'
import { ABILITIES, SKILLS, SPELL_LEVELS } from './constants'

import { AbilityScores, Bonuses, ProficiencyList } from './components/Abilities'
import { CombatStats, HitPoints, HitDiceDeathSaves, Attacks } from './components/Combat'
import { CharacterInfo, CharacterDetails, Personality, Appearance, Backstory, AlliesOrganizations } from './components/Roleplay'
import { FeaturesTraits, AdditionalFeatures, OtherProficiencies } from './components/Features'
import { Equipment, Treasure } from './components/Inventory'
import { SpellcastingInfo, Cantrips, SpellLevel } from './components/Spellcasting'

function CharacterSheetPage() {
	const { width, containerRef } = useContainerWidth()
	const [layout, setLayout] = useState<Layout>(defaultLayout)

	return (
		<div ref={containerRef} className="sheet">
			<div className="sheet-header">
				<h2>Character Sheet</h2>
				<button type="button" onClick={() => setLayout(defaultLayout)}>Reset Layout</button>
			</div>
			<ReactGridLayout
				layout={layout}
				onLayoutChange={setLayout}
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

				{/* --- Page 2 ---*/}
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
		</div>
	)
}

export default CharacterSheetPage
