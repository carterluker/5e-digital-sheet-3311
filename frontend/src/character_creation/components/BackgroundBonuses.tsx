import { type BonusSelection } from '../backgroundBonuses.ts'
import { abilityLabel } from '../pointBuy.ts'

interface BackgroundBonusesProps {
    abilityOptions: string[]
    selection: BonusSelection
    onChange: (selection: BonusSelection) => void
}

function BackgroundBonuses({ abilityOptions, selection, onChange }: BackgroundBonusesProps) {
    return (
        <fieldset className="background-bonuses">
            <legend>Background ability bonuses</legend>
            <div className="bonus-modes">
                <label>
                    <input
                        type="radio"
                        name="bonus-mode"
                        checked={selection.mode === 'two_one'}
                        onChange={() => onChange({ ...selection, mode: 'two_one' })}
                    />
                    +2 / +1
                </label>
                <label>
                    <input
                        type="radio"
                        name="bonus-mode"
                        checked={selection.mode === 'one_one_one'}
                        onChange={() => onChange({ ...selection, mode: 'one_one_one' })}
                    />
                    +1 / +1 / +1
                </label>
            </div>

            {selection.mode === 'two_one' ? (
                <div className="bonus-selects">
                    <div className="form-field">
                        <label htmlFor="bonus-plus-two">+2 to</label>
                        <select
                            id="bonus-plus-two"
                            value={selection.plusTwo}
                            required
                            onChange={(e) => onChange({ ...selection, plusTwo: e.target.value })}
                        >
                            <option value="">Select...</option>
                            {abilityOptions.map((ability) => (
                                <option key={ability} value={ability} disabled={ability === selection.plusOne}>{abilityLabel(ability)}</option>
                            ))}
                        </select>
                    </div>
                    <div className="form-field">
                        <label htmlFor="bonus-plus-one">+1 to</label>
                        <select
                            id="bonus-plus-one"
                            value={selection.plusOne}
                            required
                            onChange={(e) => onChange({ ...selection, plusOne: e.target.value })}
                        >
                            <option value="">Select...</option>
                            {abilityOptions.map((ability) => (
                                <option key={ability} value={ability} disabled={ability === selection.plusTwo}>{abilityLabel(ability)}</option>
                            ))}
                        </select>
                    </div>
                </div>
            ) : (
                <p>+1 to {abilityOptions.map(abilityLabel).join(', ')}</p>
            )}
        </fieldset>
    )
}

export default BackgroundBonuses
