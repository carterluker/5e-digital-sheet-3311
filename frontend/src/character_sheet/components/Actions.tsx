import { useRef, useState } from 'react'
import { useNavigate } from 'react-router'

import { useSession } from '../../login/SessionContext.tsx'

import { takeRest, type RestRequest } from '../sheet/api'
import { useSheet } from '../sheet/SheetContext'
import { CountField } from './Primitives'
import type { Advancement } from '../sheet/types'

// Sheet header actions: each waits for pending autosaves (edits.flush), then shows the sheet the server returns.

export function SheetActions({ characterId }: { characterId: string }) {
	const { sheet, edits } = useSheet()
	const { token } = useSession()
	const navigate = useNavigate()
	const shortRestDialog = useRef<HTMLDialogElement>(null)
	const longRestDialog = useRef<HTMLDialogElement>(null)
	const [error, setError] = useState<string | null>(null)
	const [busy, setBusy] = useState(false)

	async function rest(request: RestRequest): Promise<boolean> {
		if (!token) {
			return false
		}
		setBusy(true)
		setError(null)
		try {
			await edits.flush()
			edits.replaceSheet(await takeRest(token, characterId, request))
			return true
		} catch (e) {
			setError((e as Error).message)
			return false
		} finally {
			setBusy(false)
		}
	}

	async function levelUp() {
		await edits.flush()
		navigate(`/characters/${characterId}/level-up`)
	}

	return (
		<div className="sheet-actions">
			<label>
				Leveling{' '}
				<select
					value={sheet.fields.advancement}
					onChange={(e) => edits.setField('advancement', e.target.value as Advancement)}
				>
					<option value="xp">XP</option>
					<option value="milestone">Milestone</option>
				</select>
			</label>
			<button type="button" disabled={busy} onClick={() => { setError(null); shortRestDialog.current?.showModal() }}>Short Rest</button>
			<button type="button" disabled={busy} onClick={() => { setError(null); longRestDialog.current?.showModal() }}>Long Rest</button>
			<button type="button" disabled={busy} onClick={levelUp}>Level Up</button>
			{error && <span className="action-error">{error}</span>}
			<ShortRestDialog dialog={shortRestDialog} onRest={rest} error={error} />
			<LongRestDialog dialog={longRestDialog} onRest={rest} error={error} busy={busy} />
		</div>
	)
}

function LongRestDialog({ dialog, onRest, error, busy }: {
	dialog: React.RefObject<HTMLDialogElement | null>
	onRest: (request: RestRequest) => Promise<boolean>
	error: string | null
	busy: boolean
}) {
	async function submit(e: React.SubmitEvent<HTMLFormElement>) {
		e.preventDefault()
		if (await onRest({ type: 'long' })) {
			dialog.current?.close()
		}
	}

	return (
		<dialog ref={dialog} className="rest-dialog">
			<form onSubmit={submit}>
				<h3>Long Rest</h3>
				<p>Hit points, hit dice, spell slots and resources are restored.</p>
				{error && <p className="action-error">{error}</p>}
				<div className="form-actions">
					<button type="submit" disabled={busy}>Rest</button>
					<button type="button" onClick={() => dialog.current?.close()}>Cancel</button>
				</div>
			</form>
		</dialog>
	)
}

// Spend hit dice: pick how many of each size, roll them, and enter the total rolled.
function ShortRestDialog({ dialog, onRest, error }: {
	dialog: React.RefObject<HTMLDialogElement | null>
	onRest: (request: RestRequest) => Promise<boolean>
	error: string | null
}) {
	const { sheet } = useSheet()
	const [dice, setDice] = useState<Record<number, number>>({})
	const [rolled, setRolled] = useState('')

	const sizes = Object.entries(sheet.computed.hit_dice)
		.map(([die, total]) => ({ die: Number(die), unspent: total - (sheet.hit_dice_spent[Number(die)] ?? 0) }))
		.sort((a, b) => b.die - a.die)
	const spending = Object.values(dice).reduce((sum, count) => sum + count, 0)
	const constitution = sheet.computed.abilities.constitution.modifier

	async function submit(e: React.SubmitEvent<HTMLFormElement>) {
		e.preventDefault()
		const rested = await onRest({ type: 'short', hit_dice: dice, rolled_total: spending > 0 ? Number(rolled) : null })
		if (rested) {
			setDice({})
			setRolled('')
			dialog.current?.close()
		}
	}

	return (
		<dialog ref={dialog} className="rest-dialog">
			<form onSubmit={submit}>
				<h3>Short Rest</h3>
				<p>Spend hit dice to heal. Roll them, then enter the total; each die also adds your Constitution modifier ({constitution >= 0 ? '+' : ''}{constitution}).</p>
				{sizes.map(({ die, unspent }) => (
					<CountField
						key={die}
						label={`d${die} to spend (${unspent} left)`}
						value={dice[die] ?? 0}
						max={unspent}
						onChange={(count) => setDice({ ...dice, [die]: count })}
					/>
				))}
				{spending > 0 && (
					<label className="field">
						<span>Total rolled</span>
						<input type="number" min={spending} required value={rolled} onChange={(e) => setRolled(e.target.value)} />
					</label>
				)}
				{error && <p className="action-error">{error}</p>}
				<div className="form-actions">
					<button type="submit">Rest</button>
					<button type="button" onClick={() => dialog.current?.close()}>Cancel</button>
				</div>
			</form>
		</dialog>
	)
}
