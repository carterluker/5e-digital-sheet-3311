import {
    ABILITIES, POINT_BUY_BUDGET, POINT_BUY_COSTS, POINT_BUY_MAX, POINT_BUY_MIN,
    abilityLabel, pointsSpent, type Ability, type AbilityScores,
} from '../pointBuy.ts'

interface PointBuyProps {
    scores: AbilityScores
    bonuses: Record<string, number>  // Background bonuses, shown in each ability's total
    onChange: (scores: AbilityScores) => void
}

function PointBuy({ scores, bonuses, onChange }: PointBuyProps) {
    const remaining = POINT_BUY_BUDGET - pointsSpent(scores)

    function setScore(ability: Ability, score: number) {
        onChange({ ...scores, [ability]: score })
    }

    return (
        <fieldset className="point-buy">
            <legend>Ability scores</legend>
            <p className="point-buy-remaining" aria-live="polite">Points remaining: {remaining} / {POINT_BUY_BUDGET}</p>
            {ABILITIES.map((ability) => {
                const score = scores[ability]
                const bonus = bonuses[ability] ?? 0
                const raiseCost = score < POINT_BUY_MAX ? POINT_BUY_COSTS[score + 1] - POINT_BUY_COSTS[score] : Infinity
                return (
                    <div className="point-buy-row" key={ability}>
                        <span className="point-buy-ability">{abilityLabel(ability)}</span>
                        <button
                            type="button"
                            className="button"
                            aria-label={`Lower ${abilityLabel(ability)}`}
                            disabled={score <= POINT_BUY_MIN}
                            onClick={() => setScore(ability, score - 1)}
                        >−</button>
                        <span className="point-buy-score">{score}</span>
                        <button
                            type="button"
                            className="button"
                            aria-label={`Raise ${abilityLabel(ability)}`}
                            disabled={raiseCost > remaining}
                            onClick={() => setScore(ability, score + 1)}
                        >+</button>
                        <span className="point-buy-total">
                            {bonus > 0 ? `+${bonus} = ${score + bonus}` : ''}
                        </span>
                    </div>
                )
            })}
        </fieldset>
    )
}

export default PointBuy
