import { useState } from 'react'
import { Link, useNavigate } from 'react-router'

import { authFetch } from '../login/api.ts'
import FormError from '../login/components/FormError.tsx'
import FormField from '../login/components/FormField.tsx'
import SubmitButton from '../login/components/SubmitButton.tsx'
import { useSession } from '../login/SessionContext.tsx'

import BackgroundBonuses from './components/BackgroundBonuses.tsx'
import PointBuy from './components/PointBuy.tsx'
import SelectField, { type SelectOption } from './components/SelectField.tsx'
import { EMPTY_BONUS_SELECTION, bonusesFor, type BonusSelection } from './backgroundBonuses.ts'
import { STARTING_SCORES, type AbilityScores } from './pointBuy.ts'
import { useModelList } from './useModelList.ts'

import './character_creation.css'

interface ClassOption extends SelectOption {
    subclass_level: number
}

interface BackgroundOption extends SelectOption {
    ability_options: string[]
}

/** Turns a failed create response into a message for the user. */
async function errorMessage(response: Response): Promise<string> {
    if (response.status === 503) {
        return 'The server is unavailable right now. Please try again later.'
    }
    try {
        const { detail } = await response.json()
        if (typeof detail === 'string') {
            return detail
        }
        // Request validation errors: a list of {msg} objects
        if (Array.isArray(detail) && typeof detail[0]?.msg === 'string') {
            return detail[0].msg.replace(/^Value error, /, '')
        }
    } catch {
        // Not JSON; fall through to the generic message
    }
    return 'Could not create the character. Please try again.'
}

function CharacterCreationPage() {
    const { token } = useSession()
    const navigate = useNavigate()

    const [name, setName] = useState('')
    const [alignment, setAlignment] = useState('')
    const [speciesId, setSpeciesId] = useState('')
    const [classId, setClassId] = useState('')
    const [subclassId, setSubclassId] = useState('')
    const [backgroundId, setBackgroundId] = useState('')
    const [scores, setScores] = useState<AbilityScores>(STARTING_SCORES)
    const [bonusSelection, setBonusSelection] = useState<BonusSelection>(EMPTY_BONUS_SELECTION)

    const [submitError, setSubmitError] = useState<string | null>(null)
    const [pending, setPending] = useState(false)

    const species = useModelList<SelectOption>('/api/model/species/')
    const classes = useModelList<ClassOption>('/api/model/class/')
    const backgrounds = useModelList<BackgroundOption>('/api/model/background/')

    const selectedClass = classes.items?.find((option) => String(option.id) === classId)
    const selectedBackground = backgrounds.items?.find((option) => String(option.id) === backgroundId)

    // Characters start at level 1, so a subclass is only chosen here for classes that get one at level 1.
    const choosesSubclass = selectedClass !== undefined && selectedClass.subclass_level <= 1
    const subclasses = useModelList<SelectOption>(choosesSubclass ? `/api/model/subclass/?class_id=${classId}` : null)

    const bonuses = selectedBackground ? bonusesFor(bonusSelection, selectedBackground.ability_options) : {}

    const loadError = species.error ?? classes.error ?? subclasses.error ?? backgrounds.error

    // Subclasses belong to a class, so changing the class clears the subclass.
    function handleClassChange(value: string) {
        setClassId(value)
        setSubclassId('')
    }

    // Bonus options belong to a background, so changing the background clears the bonuses.
    function handleBackgroundChange(value: string) {
        setBackgroundId(value)
        setBonusSelection(EMPTY_BONUS_SELECTION)
    }

    async function handleSubmit(e: React.SubmitEvent<HTMLFormElement>) {
        e.preventDefault()
        setSubmitError(null)

        if (!token) {
            return
        }
        if (Object.keys(bonuses).length === 0) {
            setSubmitError('Choose your background ability bonuses.')
            return
        }

        setPending(true)
        try {
            const response = await authFetch(token, '/api/characters/', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    name,
                    alignment,
                    species_id: Number(speciesId),
                    class_id: Number(classId),
                    subclass_id: choosesSubclass && subclassId ? Number(subclassId) : null,
                    background_id: Number(backgroundId),
                    ability_scores: scores,
                    background_ability_bonuses: bonuses,
                }),
            })
            if (!response.ok) {
                setSubmitError(await errorMessage(response))
                return
            }
            navigate('/characters')
        } catch {
            setSubmitError('Could not reach the server. Please try again.')
        } finally {
            setPending(false)
        }
    }

    return (
        <main>
            <div className="character-creation">
                <h2>Create a character</h2>
                <form onSubmit={handleSubmit}>
                    <FormField id="name" label="Name" maxLength={255} value={name} onChange={setName} />
                    <FormField id="alignment" label="Alignment" maxLength={50} required={false} value={alignment} onChange={setAlignment} />
                    <SelectField id="species" label="Species" options={species.items} required value={speciesId} onChange={setSpeciesId} />
                    <SelectField id="class" label="Class" options={classes.items} required value={classId} onChange={handleClassChange} />
                    {choosesSubclass && (
                        <SelectField id="subclass" label="Subclass" options={subclasses.items} value={subclassId} onChange={setSubclassId} />
                    )}
                    <SelectField id="background" label="Background" options={backgrounds.items} required value={backgroundId} onChange={handleBackgroundChange} />
                    {selectedBackground && (
                        <BackgroundBonuses
                            abilityOptions={selectedBackground.ability_options}
                            selection={bonusSelection}
                            onChange={setBonusSelection}
                        />
                    )}
                    <PointBuy scores={scores} bonuses={bonuses} onChange={setScores} />
                    <FormError message={submitError ?? loadError} />
                    <div className="form-actions">
                        <SubmitButton pending={pending}>Create character</SubmitButton>
                        <Link to="/characters" className="button">Back to characters</Link>
                    </div>
                </form>
            </div>
        </main>
    )
}

export default CharacterCreationPage
