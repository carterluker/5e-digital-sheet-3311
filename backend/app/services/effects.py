"""Collects every effect that applies to a character, from all of its sources.

Sources, in order:
1. The starting class's saving throw proficiencies.
2. The background's skill proficiencies and the character's background ability bonuses.
3. Progressions of the species (up to the character level), each class (up to its levels) and each subclass
   (up to its class's levels): their own effects and their features' effects.
4. Feats.
5. Choices the player made (CharacterSelection).

See schemas/Effects.py for the effect types and services/derived.py for what they do.
"""

from ..models.Character import Character
from ..models.CharacterClassLevel import CharacterClassLevel
from ..models.Enums import ChoiceType
from ..models.Feature import Feature
from ..models.Progression import Progression

from ..schemas.Effects import (
    AbilityBonusEffect, Effect, ExpertiseEffect, ProficiencyEffect, ResourceEffect, parse_effects,
)

from sqlalchemy import select
from sqlalchemy.orm import Session

# An effect with the level it was gained at, which decides which ResourceEffect wins.
LeveledEffect = tuple[int, Effect]


def starting_class_level(character: Character) -> CharacterClassLevel | None:
    """The class the character started with (it gives saving throw proficiencies and the full level 1 hit die).
    Character creation adds it first, so it has the lowest id."""

    return min(character.class_levels, key=lambda class_level: class_level.id, default=None)


def ordered_class_levels(character: Character) -> list[CharacterClassLevel]:
    """The character's classes, starting class first."""

    return sorted(character.class_levels, key=lambda class_level: class_level.id)


def _feature_effects(feature: Feature, level: int) -> list[LeveledEffect]:
    effects = [(level, effect) for effect in parse_effects(feature.effects)]
    if feature.resource is not None:
        # A feature that uses a resource grants it; a ResourceEffect with a fixed max overrides this.
        effects.append((level, ResourceEffect(resource_key=feature.resource.key)))
    return effects


def _progression_effects(progression: Progression) -> list[LeveledEffect]:
    effects = [(progression.level, effect) for effect in parse_effects(progression.effects)]
    for feature in progression.features:
        effects += _feature_effects(feature, progression.level)
    return effects


def _owned_progressions(column, owner_id: int, max_level: int, db: Session) -> list[Progression]:
    return list(db.execute(
        select(Progression).where(column == owner_id, Progression.level <= max_level).order_by(Progression.level)
    ).scalars().all())


def merge_resource_effects(effects: list[LeveledEffect]) -> list[Effect]:
    """Drops the levels, keeping one ResourceEffect per resource: one with a fixed max beats one without, and
    otherwise the highest level wins (ties go to the later one). Every other effect is kept as is."""

    others: list[Effect] = []
    resources: dict[str, tuple[bool, int, ResourceEffect]] = {}
    for level, effect in effects:
        if isinstance(effect, ResourceEffect):
            rank = (effect.max is not None, level)
            best = resources.get(effect.resource_key)
            if best is None or rank >= best[:2]:
                resources[effect.resource_key] = (*rank, effect)
        else:
            others.append(effect)
    return others + [effect for _, _, effect in resources.values()]


def collect_effects(character: Character, db: Session) -> list[Effect]:
    """Every effect that applies to the character. See the module docstring for the sources."""

    effects: list[LeveledEffect] = []
    class_levels = ordered_class_levels(character)
    total_level = sum(class_level.levels for class_level in class_levels)

    # --- Starting class ---
    starting = starting_class_level(character)
    if starting is not None:
        effects += [
            (1, ProficiencyEffect(category="saving_throw", value=ability))
            for ability in starting.character_class.saving_throws
        ]

    # --- Background ---
    if character.background is not None:
        effects += [
            (1, ProficiencyEffect(category="skill", value=skill))
            for skill in character.background.skill_proficiencies
        ]
    effects += [
        (1, AbilityBonusEffect(ability=ability, amount=amount))
        for ability, amount in (character.background_ability_bonuses or {}).items() if amount > 0
    ]

    # --- Progressions ---
    progressions: list[Progression] = []
    if character.species_id is not None and total_level > 0:
        progressions += _owned_progressions(Progression.species_id, character.species_id, total_level, db)
    for class_level in class_levels:
        progressions += _owned_progressions(Progression.class_id, class_level.class_id, class_level.levels, db)
        if class_level.subclass_id is not None:
            progressions += _owned_progressions(Progression.subclass_id, class_level.subclass_id, class_level.levels, db)
    for progression in progressions:
        effects += _progression_effects(progression)

    # --- Feats ---
    for character_feat in character.feats:
        effects += [(character_feat.level_taken, effect) for effect in parse_effects(character_feat.feat.effects)]

    # --- Player choices ---
    for selection in character.selections:
        level = selection.level_taken
        choice_type = selection.choice.choice_type
        if choice_type == ChoiceType.SKILL:
            effects += [(level, ProficiencyEffect(category="skill", value=skill)) for skill in selection.value]
        elif choice_type == ChoiceType.EXPERTISE:
            effects += [(level, ExpertiseEffect(skill=skill)) for skill in selection.value]
        elif choice_type == ChoiceType.ABILITY:
            effects += [(level, AbilityBonusEffect(ability=ability, amount=1)) for ability in selection.value]
        elif choice_type == ChoiceType.FEATURE:
            features = db.execute(select(Feature).where(Feature.key.in_(selection.value))).scalars().all()
            for feature in features:
                effects += _feature_effects(feature, level)
        # SPELL choices add known spells, not effects.

    return merge_resource_effects(effects)
