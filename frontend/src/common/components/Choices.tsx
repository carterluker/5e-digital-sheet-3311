import { requiredPicks, type Choice, type Selections } from '../choices'

interface ChoicesProps {
	choices: Choice[]
	selections: Selections
	onChange: (selections: Selections) => void
}

/**
 * The player's choices (skills, spells, feats, ...), one fieldset each.
 * - A choice of one option is a select; a choice of several is checkboxes, limited to its count.
 * - Ability choices are selects, one per pick, since the same ability can be picked more than once.
 * - Options the player can't take (already proficient or known) are disabled, as are skills and spells picked
 *   in another choice.
 */
function Choices({ choices, selections, onChange }: ChoicesProps) {
	function pickedElsewhere(choice: Choice): Set<string> {
		if (choice.choice_type !== 'skill' && choice.choice_type !== 'spell') {
			return new Set()
		}
		return new Set(choices
			.filter((other) => other.id !== choice.id && other.choice_type === choice.choice_type)
			.flatMap((other) => selections[other.id] ?? []))
	}

	function set(choice: Choice, picks: string[]) {
		onChange({ ...selections, [choice.id]: picks })
	}

	return (
		<>
			{choices.map((choice) => {
				const picks = selections[choice.id] ?? []
				const required = requiredPicks(choice)
				const taken = pickedElsewhere(choice)
				const isAvailable = (key: string) => choice.options.some((o) => o.key === key && o.available) && !taken.has(key)

				return (
					<fieldset className="choice" key={choice.id}>
						<legend>{choice.source}: {choice.label}</legend>

						{required === 0 && <p className="empty">Nothing left to choose.</p>}

						{required > 0 && (choice.choice_type === 'ability' || required === 1) && (
							Array.from({ length: required }, (_, n) => (
								<select
									key={n}
									value={picks[n] ?? ''}
									onChange={(e) => {
										const next = [...picks]
										next[n] = e.target.value
										set(choice, next.filter(Boolean))
									}}
								>
									<option value="">Choose…</option>
									{choice.options.map((option) => (
										<option
											key={option.key}
											value={option.key}
											disabled={choice.choice_type !== 'ability' && !isAvailable(option.key)}
										>
											{option.name}
										</option>
									))}
								</select>
							))
						)}

						{required > 1 && choice.choice_type !== 'ability' && (
							<div className="choice-options">
								<p className="choice-count">{picks.length} / {required} chosen</p>
								{choice.options.map((option) => {
									const checked = picks.includes(option.key)
									const disabled = !checked && (!isAvailable(option.key) || picks.length >= required)
									return (
										<label key={option.key} className={disabled ? 'disabled' : undefined}>
											<input
												type="checkbox"
												checked={checked}
												disabled={disabled}
												onChange={(e) => set(choice, e.target.checked
													? [...picks, option.key]
													: picks.filter((pick) => pick !== option.key))}
											/>
											{option.name}
										</label>
									)
								})}
							</div>
						)}
					</fieldset>
				)
			})}
		</>
	)
}

export default Choices
