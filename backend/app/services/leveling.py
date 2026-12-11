"""Leveling up (SRD 5.2), either in a current class or by multiclassing into a new one.

`level_up_options` and `level_up` both work from the same `_plan`, so the options shown are the ones accepted.
"""

from dataclasses import dataclass, replace

from ..errors import RuleError
from ..models.Character import Character
from ..models.CharacterClass import CharacterClass
from ..models.CharacterClassLevel import CharacterClassLevel
from ..models.CharacterFeat import CharacterFeat
from ..models.Enums import Ability, Advancement, FeatCategory, FeatSource
from ..models.Feat import Feat
from ..models.Progression import Progression
from ..models.Subclass import Subclass

from ..rules.tables import MAX_LEVEL, XP_THRESHOLDS
from ..schemas.Choices import (
    ChoiceSchema, FeatOption, LevelUpClassOption, LevelUpOptions, LevelUpRequest, SubclassOption,
)
from ..schemas.Sheet import ComputedStats

from sqlalchemy import select
from sqlalchemy.orm import Session

from .choices import (
    ChoiceContext, ResolvedChoice, feat_allowed, feat_choices, progression_at, progression_choices,
    store_selections, validate_selections,
)
from .derived import ClassFacts, build_facts, compute_stats, max_hp
from .effects import starting_class_level

EPIC_BOON_LEVEL = 19


# --- Rules ---

def meets_prerequisites(prerequisites: dict, scores: dict[str, int]) -> bool:
    """Checks multiclass prerequisites such as {"strength": 13}, where every listed score must meet its minimum."""
    return all(scores.get(ability, 0) >= minimum for ability, minimum in prerequisites.items())


def advancement_block(advancement: Advancement, level: int, experience: int) -> str | None:
    """Returns why the character can't level up yet, or None if it can."""

    if level >= MAX_LEVEL:
        return f"Already level {MAX_LEVEL}."
    if advancement == Advancement.XP and experience < XP_THRESHOLDS[level + 1]:
        return f"Level {level + 1} needs {XP_THRESHOLDS[level + 1]:,} XP."
    return None


# --- Plan ---

@dataclass
class ClassPlan:
    character_class: CharacterClass
    class_level: CharacterClassLevel | None  # None when multiclassing into the class
    new_level: int
    reason: str | None  # Why the class can't be taken
    hp_gain: int
    choices: list[ResolvedChoice]
    grants_subclass: bool
    subclasses: list[tuple[Subclass, list[ResolvedChoice]]]
    allows_feat: bool


@dataclass
class LevelUpPlan:
    stats: ComputedStats
    context: ChoiceContext
    block: str | None
    classes: list[ClassPlan]
    species_choices: list[ResolvedChoice]
    feats: list[tuple[Feat, list[ResolvedChoice]]]


def _plan(character: Character, db: Session) -> LevelUpPlan:
    facts = build_facts(character, db)
    stats = compute_stats(facts)
    level = stats.level
    scores = {ability: values.score for ability, values in stats.abilities.items()}
    context = ChoiceContext(
        level=level + 1,
        scores=scores,
        taken_feats={character_feat.feat.key for character_feat in character.feats},
        proficient_skills={skill for skill, values in stats.skills.items() if values.proficient},
        known_spells={character_spell.spell.key for character_spell in character.spells},
    )
    constitution = stats.abilities[Ability.CONSTITUTION.value].modifier
    starting = starting_class_level(character)
    current = {class_level.class_id: class_level for class_level in character.class_levels}

    classes = []
    for character_class in db.execute(select(CharacterClass).order_by(CharacterClass.name)).scalars():
        class_level = current.get(character_class.id)
        new_level = class_level.levels + 1 if class_level else 1

        # Multiclassing needs the prerequisites of the new class and of every class the character already has.
        reason = None
        if class_level is None:
            required_classes = [character_class] + [existing.character_class for existing in character.class_levels]
            unmet = [
                required_class.name for required_class in required_classes
                if not meets_prerequisites(required_class.multiclass_prerequisites, scores)
            ]
            if unmet:
                reason = f"Multiclassing needs the ability scores required by {', '.join(unmet)}."

        progression = progression_at(Progression.class_id, character_class.id, new_level, db)
        is_starting = starting is None or class_level is starting
        choices = progression_choices(progression, f"{character_class.name} {new_level}", context, db, starting_class=is_starting)
        if class_level is not None and class_level.subclass is not None:
            choices += progression_choices(
                progression_at(Progression.subclass_id, class_level.subclass_id, new_level, db),
                class_level.subclass.name, context, db,
            )

        grants_subclass = (class_level is None or class_level.subclass_id is None) and new_level >= character_class.subclass_level
        subclasses = [
            (subclass, progression_choices(
                progression_at(Progression.subclass_id, subclass.id, new_level, db), subclass.name, context, db,
            ))
            for subclass in sorted(character_class.subclasses, key=lambda subclass: subclass.name)
        ] if grants_subclass else []

        # HP preview: max HP with this class one level higher, minus max HP now.
        if class_level is not None:
            new_classes = [
                replace(class_facts, levels=class_facts.levels + 1) if class_facts.key == character_class.key else class_facts
                for class_facts in facts.classes
            ]
        else:
            new_classes = facts.classes + [ClassFacts(character_class.key, character_class.name, 1, character_class.hit_die)]

        classes.append(ClassPlan(
            character_class=character_class,
            class_level=class_level,
            new_level=new_level,
            reason=reason,
            hp_gain=max_hp(new_classes, constitution, facts.effects) - stats.max_hp,
            choices=choices,
            grants_subclass=grants_subclass,
            subclasses=subclasses,
            allows_feat=bool(progression and progression.allow_improvement),
        ))

    categories = [FeatCategory.GENERAL] + ([FeatCategory.EPIC_BOON] if level + 1 >= EPIC_BOON_LEVEL else [])
    feats = [
        (feat, feat_choices([feat.key], context, db))
        for feat in db.execute(select(Feat).where(Feat.category.in_(categories)).order_by(Feat.name)).scalars()
        if feat_allowed(feat, context)
    ]

    species_choices = progression_choices(
        progression_at(Progression.species_id, character.species_id, level + 1, db),
        character.species.name if character.species else "Species", context, db, feat_source=FeatSource.SPECIES,
    )

    return LevelUpPlan(
        stats=stats,
        context=context,
        block=advancement_block(character.advancement, level, character.experience),
        classes=classes,
        species_choices=species_choices,
        feats=feats,
    )


# --- API ---

def _schemas(choices: list[ResolvedChoice]) -> list[ChoiceSchema]:
    return [ChoiceSchema.model_validate(choice) for choice in choices]


def level_up_options(character: Character, db: Session) -> LevelUpOptions:
    plan = _plan(character, db)
    level = plan.stats.level
    return LevelUpOptions(
        allowed=plan.block is None,
        reason=plan.block,
        current_level=level,
        xp_needed=XP_THRESHOLDS.get(level + 1) if character.advancement == Advancement.XP else None,
        classes=[
            LevelUpClassOption(
                class_id=class_plan.character_class.id,
                name=class_plan.character_class.name,
                new_level=class_plan.new_level,
                eligible=class_plan.reason is None,
                reason=class_plan.reason,
                hp_gain=class_plan.hp_gain,
                choices=_schemas(class_plan.choices),
                grants_subclass=class_plan.grants_subclass,
                subclass_options=[
                    SubclassOption(
                        id=subclass.id, name=subclass.name, description=subclass.description, choices=_schemas(choices),
                    )
                    for subclass, choices in class_plan.subclasses
                ],
                allows_feat=class_plan.allows_feat,
            )
            for class_plan in plan.classes
        ],
        species_choices=_schemas(plan.species_choices),
        feats=[
            FeatOption(id=feat.id, key=feat.key, name=feat.name, description=feat.description, choices=_schemas(choices))
            for feat, choices in plan.feats
        ],
    )


def level_up(character: Character, request: LevelUpRequest, db: Session) -> None:
    """Applies a level up after checking it against the plan. Problems raise a 422."""

    plan = _plan(character, db)
    if plan.block is not None:
        raise RuleError(plan.block)

    option = next((class_plan for class_plan in plan.classes if class_plan.character_class.id == request.class_id), None)
    if option is None:
        raise RuleError("That class doesn't exist.")
    if option.reason is not None:
        raise RuleError(option.reason)
    choices = option.choices + plan.species_choices

    subclass = None
    if option.grants_subclass:
        match = next(
            ((offered, choices) for offered, choices in option.subclasses if offered.id == request.subclass_id), None,
        )
        if match is None:
            raise RuleError(f"Choose a {option.character_class.name} subclass.")
        subclass, subclass_choices = match
        choices += subclass_choices
    elif request.subclass_id is not None:
        raise RuleError("A subclass can't be chosen at this level.")

    feat = None
    if option.allows_feat:
        match = next(((offered, choices) for offered, choices in plan.feats if offered.id == request.feat_id), None)
        if match is None:
            raise RuleError("Choose a feat (such as Ability Score Improvement).")
        feat, chosen_feat_choices = match
        choices += chosen_feat_choices
    elif request.feat_id is not None:
        raise RuleError("A feat can't be chosen at this level.")

    validated = validate_selections(choices, request.selections, plan.context.proficient_skills, plan.context.known_spells)

    new_total = plan.stats.level + 1
    class_level = option.class_level
    if class_level is None:
        class_level = CharacterClassLevel(character_class=option.character_class, levels=0)
        character.class_levels.append(class_level)
    class_level.levels += 1
    if subclass is not None:
        class_level.subclass = subclass
    if feat is not None:
        character.feats.append(CharacterFeat(feat=feat, source=FeatSource.ASI, level_taken=new_total))
    store_selections(character, choices, validated, new_total, db)

    # Current HP rises by however much max HP did.
    db.flush()
    new_max = compute_stats(build_facts(character, db)).max_hp
    character.current_hp = max(0, min(new_max, character.current_hp + new_max - plan.stats.max_hp))
    db.commit()
