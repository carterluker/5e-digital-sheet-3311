import { useCallback, useEffect, useMemo, useRef, useState } from 'react'

import { useSession } from '../../login/SessionContext.tsx'

import { loadSheet } from './api'
import { createSheetEdits } from './sheetEdits'
import type { CharacterSheet, ComputedStats, SheetPatch } from './types'
import { useAutosave } from './useAutosave'

/** Loads a character's sheet once, then keeps it in state. All changes go through the returned `edits`. */
export function useCharacterSheet(characterId: string | undefined) {
	const { token } = useSession()
	const [sheet, setSheet] = useState<CharacterSheet | null>(null)
	const [error, setError] = useState<string | null>(null)
	// The edits read and write this ref (not just state) so several edits in a row each see the previous one's result.
	const sheetRef = useRef<CharacterSheet | null>(null)

	// A save returns the computed values (AC, attacks, ...), which can change with what was saved.
	const onSaved = useCallback((computed: ComputedStats) => {
		if (sheetRef.current) {
			sheetRef.current = { ...sheetRef.current, computed }
			setSheet(sheetRef.current)
		}
	}, [])
	const { queue, flush, status } = useAutosave(characterId, onSaved)

	useEffect(() => {
		if (!token || !characterId) {
			return
		}
		let cancelled = false

		loadSheet(token, characterId)
			.then((loaded) => {
				if (!cancelled) {
					sheetRef.current = loaded
					setSheet(loaded)
				}
			})
			.catch((e: Error) => {
				if (!cancelled) {
					setError(e.message)
				}
			})

		return () => { cancelled = true }
	}, [token, characterId])

	const edits = useMemo(() => createSheetEdits(
		sheetRef,
		(next: CharacterSheet, patch: SheetPatch) => {
			setSheet(next)
			if (Object.keys(patch).length > 0) {
				queue(patch)
			}
		},
		flush,
	), [queue, flush])

	return { sheet, error, edits, saveStatus: status }
}
