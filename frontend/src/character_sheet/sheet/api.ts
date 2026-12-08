import { authFetch } from '../../login/api.ts'
import type { Choice, Selections } from '../../common/choices.ts'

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

// --- Actions: each returns the updated sheet ---

/** Turns a failed action response into a message for the user. */
export async function errorMessage(response: Response, fallback: string): Promise<string> {
	try {
		const { detail } = await response.json()
		if (typeof detail === 'string') {
			return detail
		}
		if (Array.isArray(detail) && typeof detail[0]?.msg === 'string') {
			return detail[0].msg.replace(/^Value error, /, '')
		}
	} catch {
		// Not JSON
	}
	return fallback
}

async function postAction<T>(token: string, url: string, body: unknown, fallback: string): Promise<T> {
	const response = await authFetch(token, url, {
		method: 'POST',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify(body),
	})
	if (!response.ok) {
		throw new Error(await errorMessage(response, fallback))
	}
	return response.json()
}

export interface RestRequest {
	type: 'short' | 'long'
	hit_dice?: Record<number, number>  // Die size -> dice spent
	rolled_total?: number | null
}

export function takeRest(token: string, characterId: string, request: RestRequest): Promise<CharacterSheet> {
	return postAction(token, `/api/characters/${encodeURIComponent(characterId)}/rest/`, request, 'Could not take the rest.')
}

// --- Level up (mirrors LevelUpOptions in backend/app/schemas/Choices.py) ---

export interface SubclassOption {
	id: number
	name: string
	description: string
	choices: Choice[]
}

export interface FeatOption {
	id: number
	key: string
	name: string
	description: string
	choices: Choice[]
}

export interface LevelUpClassOption {
	class_id: number
	name: string
	new_level: number
	eligible: boolean
	reason: string | null
	hp_gain: number
	choices: Choice[]
	grants_subclass: boolean
	subclass_options: SubclassOption[]
	allows_feat: boolean
}

export interface LevelUpOptions {
	allowed: boolean
	reason: string | null
	current_level: number
	xp_needed: number | null
	classes: LevelUpClassOption[]
	species_choices: Choice[]
	feats: FeatOption[]
}

export interface LevelUpRequest {
	class_id: number
	subclass_id: number | null
	feat_id: number | null
	selections: Selections
}

function levelUpUrl(characterId: string): string {
	return `/api/characters/${encodeURIComponent(characterId)}/level-up/`
}

export async function loadLevelUpOptions(token: string, characterId: string): Promise<LevelUpOptions> {
	const response = await authFetch(token, levelUpUrl(characterId))
	if (!response.ok) {
		throw new Error(await errorMessage(response, 'Could not load the level up options.'))
	}
	return response.json()
}

export function levelUp(token: string, characterId: string, request: LevelUpRequest): Promise<CharacterSheet> {
	return postAction(token, levelUpUrl(characterId), request, 'Could not level up.')
}
