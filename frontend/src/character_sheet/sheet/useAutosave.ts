import { useCallback, useEffect, useRef, useState } from 'react'

import { useSession } from '../../login/SessionContext.tsx'

import { saveSheet } from './api'
import type { SheetPatch } from './types'

const SAVE_DELAY_MS = 800

export type SaveStatus = 'saved' | 'pending' | 'saving' | 'error'

/** Combines two patches; `newer` wins. Fields and spell slots merge key by key, other sections are replaced. */
export function mergePatches(older: SheetPatch | null, newer: SheetPatch | null): SheetPatch | null {
	if (!older) return newer
	if (!newer) return older

	const merged: SheetPatch = { ...older, ...newer }
	if (older.fields || newer.fields) {
		merged.fields = { ...older.fields, ...newer.fields }
	}
	if (older.spell_slots_used || newer.spell_slots_used) {
		merged.spell_slots_used = { ...older.spell_slots_used, ...newer.spell_slots_used }
	}
	return merged
}

/**
 * The only code that sends sheet saves. Edits call `queue(patch)`; patches are merged and sent as one PATCH
 * once edits pause for SAVE_DELAY_MS. `flush()` sends right away. Pending changes are also sent when the
 * page is hidden or closed, or the sheet unmounts.
 */
export function useAutosave(characterId: string | undefined) {
	const { token } = useSession()
	const [status, setStatus] = useState<SaveStatus>('saved')

	const pending = useRef<SheetPatch | null>(null)
	const timer = useRef<number | null>(null)
	const inFlight = useRef(false)

	// Event listeners and the unmount flush read these, so they always use the latest values.
	const target = useRef({ token, characterId })
	useEffect(() => {
		target.current = { token, characterId }
	}, [token, characterId])

	const send = useCallback(async (keepalive = false) => {
		if (timer.current !== null) {
			window.clearTimeout(timer.current)
			timer.current = null
		}
		const { token, characterId } = target.current
		if (!pending.current || !token || !characterId) {
			return
		}
		// One request at a time; whatever is queued meanwhile is sent when it finishes.
		// A keepalive flush can't wait, since the page may be going away.
		if (inFlight.current && !keepalive) {
			return
		}

		inFlight.current = true
		setStatus('saving')

		// Keep sending until nothing is left, since edits made during a request are queued behind it.
		while (pending.current) {
			const patch: SheetPatch = pending.current
			pending.current = null

			try {
				const response = await saveSheet(token, characterId, patch, keepalive)
				if (response.status >= 500) {
					throw new Error()
				}
				if (!response.ok) {
					// 4xx: retrying the same patch won't help, so it is dropped.
					inFlight.current = false
					setStatus('error')
					return
				}
			} catch {
				// Server or network failure: keep the patch and retry with the next change.
				pending.current = mergePatches(patch, pending.current)
				inFlight.current = false
				setStatus('error')
				return
			}
		}

		inFlight.current = false
		setStatus('saved')
	}, [])

	const queue = useCallback((patch: SheetPatch) => {
		pending.current = mergePatches(pending.current, patch)
		setStatus('pending')
		if (timer.current !== null) {
			window.clearTimeout(timer.current)
		}
		timer.current = window.setTimeout(() => send(), SAVE_DELAY_MS)
	}, [send])

	const flush = useCallback(() => {
		send()
	}, [send])

	// Save before the page is hidden, closed or the sheet is left.
	useEffect(() => {
		const flushNow = () => send(true)
		const onVisibilityChange = () => {
			if (document.visibilityState === 'hidden') {
				flushNow()
			}
		}
		window.addEventListener('pagehide', flushNow)
		document.addEventListener('visibilitychange', onVisibilityChange)
		return () => {
			window.removeEventListener('pagehide', flushNow)
			document.removeEventListener('visibilitychange', onVisibilityChange)
			flushNow()
		}
	}, [send])

	return { queue, flush, status }
}
