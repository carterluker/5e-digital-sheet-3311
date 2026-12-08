import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'

import './character_sheet.css'

import { useSession } from '../login/SessionContext.tsx'
import Choices from '../common/components/Choices'
import { keepOffered, selectionsComplete, type Choice, type Selections } from '../common/choices'

import { levelUp, loadLevelUpOptions, type LevelUpOptions } from './sheet/api'

/*
Level up: pick the class to gain a level in, then a subclass and a feat when that level grants them, and make the
level's choices. The server re-checks everything on submit (backend/app/services/leveling.py).
*/

function LevelUpPage() {
	const { id } = useParams()
	const { token } = useSession()
	const navigate = useNavigate()
	const [options, setOptions] = useState<LevelUpOptions | null>(null)
	const [error, setError] = useState<string | null>(null)
	const [busy, setBusy] = useState(false)

	const [classId, setClassId] = useState<number | null>(null)
	const [subclassId, setSubclassId] = useState<number | null>(null)
	const [featId, setFeatId] = useState<number | null>(null)
	const [selections, setSelections] = useState<Selections>({})

	useEffect(() => {
		if (!token || !id) {
			return
		}
		let cancelled = false
		loadLevelUpOptions(token, id)
			.then((loaded) => {
				if (cancelled) {
					return
				}
				setOptions(loaded)
				// A single-class character usually levels the class it has: start with the first eligible one
				const first = loaded.classes.find((option) => option.eligible)
				setClassId(first?.class_id ?? null)
			})
			.catch((e: Error) => !cancelled && setError(e.message))
		return () => { cancelled = true }
	}, [token, id])

	const sheetUrl = `/characters/${id}`

	if (error && !options) {
		return <div className="level-up"><p className="form-error">{error}</p><Link to={sheetUrl}>Back to the sheet</Link></div>
	}
	if (!options) {
		return <div className="level-up"><p>Loading…</p></div>
	}
	if (!options.allowed) {
		return (
			<div className="level-up">
				<h2>Level Up</h2>
				<p>{options.reason ?? 'This character cannot level up yet.'}</p>
				<Link to={sheetUrl}>Back to the sheet</Link>
			</div>
		)
	}

	const chosenClass = options.classes.find((option) => option.class_id === classId) ?? null
	const subclass = chosenClass?.grants_subclass
		? chosenClass.subclass_options.find((option) => option.id === subclassId) ?? null
		: null
	const feat = chosenClass?.allows_feat ? options.feats.find((option) => option.id === featId) ?? null : null

	const choices: Choice[] = [
		...(chosenClass?.choices ?? []),
		...(subclass?.choices ?? []),
		...options.species_choices,
		...(feat?.choices ?? []),
	]
	const complete = chosenClass !== null
		&& (!chosenClass.grants_subclass || subclass !== null)
		&& (!chosenClass.allows_feat || feat !== null)
		&& selectionsComplete(choices, selections)

	function chooseClass(next: number | null) {
		setClassId(next)
		setSubclassId(null)
		setFeatId(null)
	}

	async function submit(e: React.SubmitEvent<HTMLFormElement>) {
		e.preventDefault()
		if (!token || !id || !chosenClass || !complete) {
			return
		}
		setBusy(true)
		setError(null)
		try {
			await levelUp(token, id, {
				class_id: chosenClass.class_id,
				subclass_id: subclass?.id ?? null,
				feat_id: feat?.id ?? null,
				selections: keepOffered(choices, selections),
			})
			navigate(sheetUrl)
		} catch (err) {
			setError((err as Error).message)
		} finally {
			setBusy(false)
		}
	}

	return (
		<form className="level-up" onSubmit={submit}>
			<h2>Level Up to {options.current_level + 1}</h2>

			<label className="form-field">
				<span>Class</span>
				<select value={classId ?? ''} onChange={(e) => chooseClass(e.target.value === '' ? null : Number(e.target.value))}>
					<option value="">Choose…</option>
					{options.classes.map((option) => (
						<option key={option.class_id} value={option.class_id} disabled={!option.eligible}>
							{option.name} {option.new_level}{option.eligible ? '' : ` (${option.reason})`}
						</option>
					))}
				</select>
			</label>

			{chosenClass && (
				<>
					<p className="note">Hit points increase by {chosenClass.hp_gain}.</p>

					{chosenClass.grants_subclass && (
						<label className="form-field">
							<span>Subclass</span>
							<select value={subclassId ?? ''} onChange={(e) => setSubclassId(e.target.value === '' ? null : Number(e.target.value))}>
								<option value="">Choose…</option>
								{chosenClass.subclass_options.map((option) => (
									<option key={option.id} value={option.id}>{option.name}</option>
								))}
							</select>
						</label>
					)}
					{subclass && <p className="description">{subclass.description}</p>}

					{chosenClass.allows_feat && (
						<label className="form-field">
							<span>Feat</span>
							<select value={featId ?? ''} onChange={(e) => setFeatId(e.target.value === '' ? null : Number(e.target.value))}>
								<option value="">Choose…</option>
								{options.feats.map((option) => (
									<option key={option.id} value={option.id}>{option.name}</option>
								))}
							</select>
						</label>
					)}
					{feat && <p className="description">{feat.description}</p>}

					<Choices choices={choices} selections={selections} onChange={setSelections} />
				</>
			)}

			{error && <p className="form-error">{error}</p>}
			<div className="form-actions">
				<button type="submit" disabled={busy || !complete}>Level Up</button>
				<Link to={sheetUrl}>Cancel</Link>
			</div>
		</form>
	)
}

export default LevelUpPage
