import { useCallback, useEffect, useRef, useState } from 'react'

import { useSession } from '../../login/SessionContext.tsx'

import { saveSheet } from './api'
import type { ComputedStats, SheetPatch } from './types'

const SAVE_DELAY_MS = 800

export type SaveStatus = 'saved' | 'pending' | 'saving' | 'error'

// Patch sections that hold one entry per key (a field, a spell level, a die size, a resource).
const KEYED_SECTIONS = ['fields', 'spell_slots_used', 'hit_dice_spent', 'resources_used'] as const

/** Combines two patches; `newer` wins. Keyed sections merge key by key; the lists are replaced. */
export function mergePatches(older: SheetPatch | null, newer: SheetPatch | null): SheetPatch | null {
	if (!older) return newer
	if (!newer) return older

	const merged: SheetPatch = { ...older, ...newer }
	for (const section of KEYED_SECTIONS) {
		if (older[section] || newer[section]) {
			Object.assign(merged, { [section]: { ...older[section], ...newer[section] } })
		}
	}
	return merged
}

/**
 * The only code that sends sheet saves. Edits call `queue(patch)`; patches are merged and sent as one PATCH
 * once edits pause for SAVE_DELAY_MS. `flush()` sends right away, and resolves once nothing is left to send
 * (actions such as rests await it, so the server applies them to the latest sheet). Pending changes are also
 * sent when the page is hidden or closed, or the sheet unmounts.
 *
 * Each successful save returns the server's computed values (e.g. AC after equipping armor); `onSaved`
 * receives them.
 */
export function useAutosave(characterId: string | undefined, onSaved: (computed: ComputedStats) => void) {
	const { token } = useSession()
	const [status, setStatus] = useState<SaveStatus>('saved')

	const pending = useRef<SheetPatch | null>(null)
	const timer = useRef<number | null>(null)
	const inFlight = useRef(false)
	const idleWaiters = useRef<(() => void)[]>([])

	const savedCallback = useRef(onSaved)
	useEffect(() => {
		savedCallback.current = onSaved
	}, [onSaved])

	// Resolves everyone waiting in flush() once no request is in flight: everything was sent, or a save failed
	// (the failed patch stays queued for a retry, but the caller shouldn't wait for it).
	const settle = useCallback(() => {
		if (!inFlight.current) {
			const waiters = idleWaiters.current
			idleWaiters.current = []
			waiters.forEach((resolve) => resolve())
		}
	}, [])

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
			settle()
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
		let outcome: SaveStatus = 'saved'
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
					outcome = 'error'
					break
				}
				if (!keepalive) {
					const computed: ComputedStats = await response.json()
					// Only the latest state's values: if more edits are queued, their save will report again.
					if (pending.current === null) {
						savedCallback.current(computed)
					}
				}
			} catch {
				// Server or network failure: keep the patch and retry with the next change.
				pending.current = mergePatches(patch, pending.current)
				outcome = 'error'
				break
			}
		}

		inFlight.current = false
		setStatus(outcome)
		settle()
	}, [settle])

	const queue = useCallback((patch: SheetPatch) => {
		pending.current = mergePatches(pending.current, patch)
		setStatus('pending')
		if (timer.current !== null) {
			window.clearTimeout(timer.current)
		}
		timer.current = window.setTimeout(() => send(), SAVE_DELAY_MS)
	}, [send])

	const flush = useCallback((): Promise<void> => {
		const idle = new Promise<void>((resolve) => idleWaiters.current.push(resolve))
		send()
		return idle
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
