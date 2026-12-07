import { createContext, useContext } from 'react'

import type { SheetEdits } from './sheetEdits'
import type { CharacterSheet } from './types'

export interface SpellOption {
	id: number
	name: string
	level: number
}

interface SheetContextValue {
	sheet: CharacterSheet
	edits: SheetEdits
	spellOptions: SpellOption[] | null  // Every spell; null while loading
}

export const SheetContext = createContext<SheetContextValue | null>(null)

export function useSheet(): SheetContextValue {
	const value = useContext(SheetContext)
	if (!value) {
		throw new Error('useSheet must be used inside a SheetContext provider.')
	}
	return value
}
