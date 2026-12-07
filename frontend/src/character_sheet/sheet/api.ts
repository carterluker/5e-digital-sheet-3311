import { authFetch } from '../../login/api.ts'

import type { CharacterSheet, SheetPatch } from './types'

function sheetUrl(characterId: string): string {
	return `/api/characters/${encodeURIComponent(characterId)}/sheet/`
}

export async function loadSheet(token: string, characterId: string): Promise<CharacterSheet> {
	const response = await authFetch(token, sheetUrl(characterId))
	if (response.status === 404) {
		throw new Error('Character not found.')
	}
	if (!response.ok) {
		throw new Error('Could not load the character sheet. Please try again later.')
	}
	return response.json()
}

// `keepalive` lets the request finish after the page is closed or navigated away from.
export function saveSheet(token: string, characterId: string, patch: SheetPatch, keepalive = false): Promise<Response> {
	return authFetch(token, sheetUrl(characterId), {
		method: 'PATCH',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify(patch),
		keepalive,
	})
}
