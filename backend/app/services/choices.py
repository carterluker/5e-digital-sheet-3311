"""Player choices (ProgressionChoice): what can be picked, checking picks, and storing them.

Used by character creation (level 1) and leveling up. A choice comes from a Progression (class, subclass or
species at a level) or from a Feat, and is offered with its valid options as a ResolvedChoice.
`validate_selections` is pure, so the rules can be tested without a database.
"""

from dataclasses import dataclass, field

from ..errors import RuleError
from ..models.Character import Character
from ..models.CharacterFeat import CharacterFeat
from ..models.CharacterSelection import CharacterSelection
from ..models.CharacterSpell import CharacterSpell
from ..models.Enums import ChoiceType, FeatCategory, FeatSource
from ..models.Feat import Feat
from ..models.Progression import Progression
from ..models.ProgressionChoice import ProgressionChoice
from ..models.Spell import Spell

from sqlalchemy import select
from sqlalchemy.orm import Session


class SelectionError(RuleError):
    """A player's picks break the rules. The message is shown to the player."""


@dataclass(frozen=True)
class ChoiceOption:
    key: str
    name: str
    available: bool = True  # False: already proficient (skills) or already known (spells), so it can't be picked


@dataclass
class ResolvedChoice:
    """A choice with the options valid for this character."""
    id: int
    selector_key: str
    choice_type: ChoiceType
    label: str
    count: int
    source: str                                   # Shown to the player, e.g. "Barbarian 1" or "Skilled"
    options: list[ChoiceOption]
    feat_source: FeatSource = FeatSource.OTHER    # For FEAT choices: recorded on the CharacterFeat


@dataclass
class ChoiceContext:
    """What the options depend on: feat prerequisites, feats already taken, and skills and spells the character
    already has (which can't be picked again)."""
    level: int
    scores: dict[str, int]
    taken_feats: set[str] = field(default_factory=set)
    proficient_skills: set[str] = field(default_factory=set)
    known_spells: set[str] = field(default_factory=set)


def _title(key: str) -> str:
    return key.replace("_", " ").title()


def feat_allowed(feat: Feat, context: ChoiceContext) -> bool:
    """Whether the character can take the feat: not already taken (unless repeatable) and prerequisites met.
    Prerequisites look like {"level": 4, "abilities": {"strength": 13}}."""

    if feat.key in context.taken_feats and not feat.repeatable:
        return False
    prerequisites = feat.prerequisites or {}
    if context.level < prerequisites.get("level", 0):
        return False
    return all(context.scores.get(ability, 0) >= minimum for ability, minimum in prerequisites.get("abilities", {}).items())


def choice_options(choice: ProgressionChoice, context: ChoiceContext, db: Session) -> list[ChoiceOption]:
    """The options a player may pick for a choice."""

    match choice.choice_type:
        case ChoiceType.SKILL:
            return [ChoiceOption(key, _title(key), key not in context.proficient_skills) for key in choice.options or []]
        case ChoiceType.EXPERTISE | ChoiceType.ABILITY:
            return [ChoiceOption(key, _title(key)) for key in choice.options or []]
        case ChoiceType.SPELL:
            spells = choice.spell_list.spells if choice.spell_list else []
            if choice.options is not None:
                spells = [spell for spell in spells if spell.level in choice.options]
            return [
                ChoiceOption(spell.key, spell.name, spell.key not in context.known_spells)
                for spell in sorted(spells, key=lambda s: (s.level, s.name))
            ]
        case ChoiceType.FEATURE:
            features = choice.feature_list.features if choice.feature_list else []
            return [ChoiceOption(feature.key, feature.name) for feature in sorted(features, key=lambda f: f.name)]
        case ChoiceType.FEAT:
            categories = [FeatCategory(category) for category in choice.options or []]
            feats = db.execute(select(Feat).where(Feat.category.in_(categories)).order_by(Feat.name)).scalars()
            return [ChoiceOption(feat.key, feat.name) for feat in feats if feat_allowed(feat, context)]
    return []


def resolve(choice: ProgressionChoice, source: str, context: ChoiceContext, db: Session,
            feat_source: FeatSource = FeatSource.OTHER) -> ResolvedChoice:
    return ResolvedChoice(
        id=choice.id,
        selector_key=choice.selector_key,
        choice_type=choice.choice_type,
        label=choice.label,
        count=choice.count,
        source=source,
        options=choice_options(choice, context, db),
        feat_source=feat_source,
    )


def progression_at(column, owner_id: int | None, level: int, db: Session) -> Progression | None:
    if owner_id is None:
        return None
    return db.execute(select(Progression).where(column == owner_id, Progression.level == level)).scalar_one_or_none()


def progression_choices(progression: Progression | None, source: str, context: ChoiceContext, db: Session,
                        starting_class: bool = True, feat_source: FeatSource = FeatSource.OTHER) -> list[ResolvedChoice]:
    """A progression's choices. When multiclassing into a class, choices marked starting_class_only are skipped."""

    if progression is None:
        return []
    return [
        resolve(choice, source, context, db, feat_source)
        for choice in progression.choices
        if starting_class or not choice.starting_class_only
    ]


def feat_choices(feat_keys: list[str], context: ChoiceContext, db: Session) -> list[ResolvedChoice]:
    """The choices that come with the given feats (e.g. Skilled's three skills)."""

    if not feat_keys:
        return []
    feats = db.execute(select(Feat).where(Feat.key.in_(feat_keys))).scalars()
    return [resolve(choice, feat.name, context, db) for feat in feats for choice in feat.choices]


def picked_feats(choices: list[ResolvedChoice], selections: dict[int, list[str]]) -> list[str]:
    """Keys of the feats picked in FEAT choices (only valid options), whose own choices must be made too."""

    keys = []
    for choice in choices:
        if choice.choice_type == ChoiceType.FEAT:
            valid = {option.key for option in choice.options}
            keys += [key for key in selections.get(choice.id, []) if key in valid]
    return keys


ALREADY_OWNED = {
    ChoiceType.SKILL: "you are already proficient in one of the chosen skills",
    ChoiceType.SPELL: "you already know one of the chosen spells",
}


def validate_selections(choices: list[ResolvedChoice], selections: dict[int, list[str]],
                        proficient_skills: set[str], known_spells: set[str] = frozenset()) -> dict[int, list[str]]:
    """Checks the player's picks against the choices. Returns them by choice id, or raises SelectionError.

    - Every choice needs exactly `count` picks (fewer only when fewer options are left), all valid options.
    - A pick can't repeat, except in ability choices (+1 twice to one ability is allowed).
    - Skills can't be ones the character is already proficient in, or picked twice across choices; likewise
      spells the character already knows.
    - Expertise needs proficiency in the skill, including skills picked in this batch.
    """

    unknown = set(selections) - {choice.id for choice in choices}
    if unknown:
        raise SelectionError("Some selections don't belong to an available choice.")

    # Skills and spells the character has, plus those picked so far in this batch
    owned = {ChoiceType.SKILL: set(proficient_skills), ChoiceType.SPELL: set(known_spells)}
    result: dict[int, list[str]] = {}
    for choice in sorted(choices, key=lambda c: c.choice_type == ChoiceType.EXPERTISE):  # Expertise after skills
        kind = choice.choice_type
        picks = list(selections.get(choice.id, []))
        valid = {option.key for option in choice.options}
        label = f"{choice.source}: {choice.label}"

        if kind in owned:
            available = valid - owned[kind]
            if any(pick in owned[kind] for pick in picks):
                raise SelectionError(f"{label}: {ALREADY_OWNED[kind]}.")
        elif kind == ChoiceType.EXPERTISE:
            available = valid & owned[ChoiceType.SKILL]
            if any(pick not in available for pick in picks if pick in valid):
                raise SelectionError(f"{label}: Expertise needs proficiency in the skill.")
        else:
            available = valid

        required = choice.count if kind == ChoiceType.ABILITY else min(choice.count, len(available))
        if len(picks) != required:
            raise SelectionError(f"{label}: choose {required}.")
        if any(pick not in valid for pick in picks):
            raise SelectionError(f"{label}: one of the picks is not an option.")
        if kind != ChoiceType.ABILITY and len(set(picks)) != len(picks):
            raise SelectionError(f"{label}: each pick must be different.")

        owned.get(kind, set()).update(picks)
        result[choice.id] = picks
    return result


def store_selections(character: Character, choices: list[ResolvedChoice], selections: dict[int, list[str]],
                     level: int, db: Session) -> None:
    """Saves validated picks: a CharacterSelection per choice, plus known spells for SPELL choices and feats for
    FEAT choices."""

    known_spells = {spell.spell_id for spell in character.spells}
    for choice in choices:
        picks = selections.get(choice.id, [])
        character.selections.append(CharacterSelection(choice_id=choice.id, level_taken=level, value=picks))

        if choice.choice_type == ChoiceType.SPELL and picks:
            for spell in db.execute(select(Spell).where(Spell.key.in_(picks))).scalars():
                if spell.id not in known_spells:
                    known_spells.add(spell.id)
                    character.spells.append(CharacterSpell(spell=spell, prepared=spell.level == 0))
        elif choice.choice_type == ChoiceType.FEAT and picks:
            for feat in db.execute(select(Feat).where(Feat.key.in_(picks))).scalars():
                character.feats.append(CharacterFeat(feat=feat, source=choice.feat_source, level_taken=level))

