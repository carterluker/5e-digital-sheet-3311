"""Computes the character sheet's read-only values (modifiers, saves, skills, AC, max HP, spell slots, ...).

`build_facts` reads what the calculations need from the database into plain dataclasses, and `compute_stats`
turns those facts into ComputedStats without touching the database, so the rules can be tested on their own.
"""

import math
from dataclasses import dataclass, field

from ..models.Character import Character
from ..models.Enums import Ability, CasterType, Recharge, Skill
from ..models.Resource import Resource

from ..rules.tables import MAX_LEVEL, PACT_SLOTS, SKILL_ABILITIES, SPELL_SLOTS, proficiency_bonus
from ..schemas.Effects import (
    AbilityBonusEffect, ArmorClassEffect, Effect, ExpertiseEffect, HpPerLevelEffect, ProficiencyEffect,
    ResistanceEffect, ResourceEffect, SenseEffect, SpeedBonusEffect,
)
from ..schemas.Sheet import (
    AbilityStats, ComputedStats, PactSlots, ResourceStats, SenseStats, SkillStats, SpellcastingStats,
)

from sqlalchemy import select
from sqlalchemy.orm import Session

from .effects import collect_effects, ordered_class_levels

DEFAULT_SCORE_CAP = 20
OTHER_PROFICIENCIES = ("armor", "weapon", "tool", "language")


# --- Facts: everything the calculations need ---

@dataclass(frozen=True)
class ClassFacts:
    key: str
    name: str
    levels: int
    hit_die: int
    caster_type: CasterType = CasterType.NONE
    spellcasting_ability: Ability | None = None


@dataclass(frozen=True)
class ResourceFacts:
    key: str
    name: str
    recharge: Recharge
    max_formula: str | None = None
    used: int = 0


@dataclass
class CharacterFacts:
    base_scores: dict[Ability, int]
    classes: list[ClassFacts]            # Starting class first
    speed: int                           # The species' speed, before bonuses
    effects: list[Effect]
    resources: dict[str, ResourceFacts] = field(default_factory=dict)  # Resources granted by ResourceEffects


def build_facts(character: Character, db: Session) -> CharacterFacts:
    """Reads the character and the content it uses into CharacterFacts."""

    effects = collect_effects(character, db)

    resource_keys = {effect.resource_key for effect in effects if isinstance(effect, ResourceEffect)}
    used = {state.resource_id: state.used for state in character.resource_states}
    resources = {}
    if resource_keys:
        for resource in db.execute(select(Resource).where(Resource.key.in_(resource_keys))).scalars():
            resources[resource.key] = ResourceFacts(
                key=resource.key,
                name=resource.name,
                recharge=resource.recharge,
                max_formula=resource.max_formula,
                used=used.get(resource.id, 0),
            )

    return CharacterFacts(
        base_scores={ability: getattr(character, ability.value) for ability in Ability},
        classes=[
            ClassFacts(
                key=class_level.character_class.key,
                name=class_level.character_class.name,
                levels=class_level.levels,
                hit_die=class_level.character_class.hit_die,
                caster_type=class_level.character_class.caster_type,
                spellcasting_ability=class_level.character_class.spellcasting_ability,
            )
            for class_level in ordered_class_levels(character)
        ],
        speed=character.species.speed if character.species else 30,
        effects=effects,
        resources=resources,
    )


# --- Calculations ---

def modifier(score: int) -> int:
    return (score - 10) // 2


def _of_type[T](effects: list[Effect], effect_type: type[T]) -> list[T]:
    return [effect for effect in effects if isinstance(effect, effect_type)]


def ability_scores(base_scores: dict[Ability, int], effects: list[Effect]) -> dict[Ability, int]:
    """Base score + every bonus, capped at the highest cap among the ability's bonuses (normally 20).
    A score that is already above the cap is never lowered."""

    scores = {}
    bonuses = _of_type(effects, AbilityBonusEffect)
    for ability, base in base_scores.items():
        own = [bonus for bonus in bonuses if bonus.ability == ability]
        cap = max((bonus.max for bonus in own), default=DEFAULT_SCORE_CAP)
        scores[ability] = max(base, min(cap, base + sum(bonus.amount for bonus in own)))
    return scores


def max_hp(classes: list[ClassFacts], constitution_modifier: int, effects: list[Effect]) -> int:
    """Starting class level 1: the full hit die. Every other level: the fixed average (die / 2 + 1).
    Each level adds the Constitution modifier (at least 1 HP per level) and any hp_per_level bonuses."""

    per_level_bonus = sum(effect.amount for effect in _of_type(effects, HpPerLevelEffect))
    total = 0
    for index, class_facts in enumerate(classes):
        for level in range(1, class_facts.levels + 1):
            die_value = class_facts.hit_die if (index == 0 and level == 1) else class_facts.hit_die // 2 + 1
            total += max(1, die_value + constitution_modifier) + per_level_bonus
    return total


def hit_dice(classes: list[ClassFacts]) -> dict[int, int]:
    dice: dict[int, int] = {}
    for class_facts in classes:
        dice[class_facts.hit_die] = dice.get(class_facts.hit_die, 0) + class_facts.levels
    return dict(sorted(dice.items(), reverse=True))


def caster_level(classes: list[ClassFacts]) -> int:
    """Levels for the Multiclass Spellcaster table: full casters count fully, half casters count half (rounded up).
    Pact Magic has its own slots and doesn't count."""

    full = sum(c.levels for c in classes if c.caster_type == CasterType.FULL)
    half = sum(c.levels for c in classes if c.caster_type == CasterType.HALF)
    return min(MAX_LEVEL, full + math.ceil(half / 2))


def spell_slots(classes: list[ClassFacts]) -> dict[int, int]:
    return {level: count for level, count in enumerate(SPELL_SLOTS[caster_level(classes)], start=1)}


def pact_slots(classes: list[ClassFacts]) -> PactSlots | None:
    levels = sum(c.levels for c in classes if c.caster_type == CasterType.PACT)
    if levels == 0:
        return None
    slot_level, count = PACT_SLOTS[min(MAX_LEVEL, levels)]
    return PactSlots(level=slot_level, count=count)


def armor_class(modifiers: dict[Ability, int], effects: list[Effect]) -> int:
    """Unarmored: 10 + Dex, or an armor_class effect (such as Unarmored Defense) if it is higher.
    Armor and shields are added once equipment is tracked."""

    options = [10 + modifiers[Ability.DEXTERITY]]
    for effect in _of_type(effects, ArmorClassEffect):
        options.append(effect.base + sum(modifiers[ability] for ability in effect.abilities))
    return max(options)


def evaluate_formula(formula: str, values: dict[str, int]) -> int:
    """Evaluates a Resource max_formula: an integer or one name from `values` (unknown names count as 0).
    The result is at least 1, since a formula-based resource can always be used once."""

    if formula.lstrip("-").isdigit():
        return max(1, int(formula))
    return max(1, values.get(formula, 0))


def resources(facts: CharacterFacts, formula_values: dict[str, int]) -> list[ResourceStats]:
    result = []
    for effect in _of_type(facts.effects, ResourceEffect):
        resource = facts.resources.get(effect.resource_key)
        if resource is None:
            continue
        if effect.max is not None:
            maximum = effect.max
        elif resource.max_formula is not None:
            maximum = evaluate_formula(resource.max_formula, formula_values)
        else:
            maximum = 0
        result.append(ResourceStats(
            key=resource.key, name=resource.name, max=maximum, used=resource.used, recharge=resource.recharge.value,
        ))
    return sorted(result, key=lambda stats: stats.name)


def compute_stats(facts: CharacterFacts) -> ComputedStats:
    effects = facts.effects
    level = sum(c.levels for c in facts.classes)
    pb = proficiency_bonus(level)

    scores = ability_scores(facts.base_scores, effects)
    modifiers = {ability: modifier(score) for ability, score in scores.items()}

    proficiencies = _of_type(effects, ProficiencyEffect)
    saves = {Ability(p.value) for p in proficiencies if p.category == "saving_throw"}
    skills = {Skill(p.value) for p in proficiencies if p.category == "skill"}
    expertise = {effect.skill for effect in _of_type(effects, ExpertiseEffect)} & skills

    skill_stats = {}
    for skill, ability in SKILL_ABILITIES.items():
        bonus = modifiers[ability] + (pb * 2 if skill in expertise else pb if skill in skills else 0)
        skill_stats[skill.value] = SkillStats(
            ability=ability.value, bonus=bonus, proficient=skill in skills, expertise=skill in expertise,
        )

    formula_values = {
        "proficiency_bonus": pb,
        "level": level,
        **{f"{ability.value}_modifier": value for ability, value in modifiers.items()},
        **{f"{c.key}_level": c.levels for c in facts.classes},
    }

    senses: dict[str, int] = {}
    for sense in _of_type(effects, SenseEffect):
        senses[sense.name] = max(sense.range, senses.get(sense.name, 0))

    return ComputedStats(
        level=level,
        proficiency_bonus=pb,
        abilities={
            ability.value: AbilityStats(
                score=scores[ability],
                modifier=modifiers[ability],
                save=modifiers[ability] + (pb if ability in saves else 0),
                save_proficient=ability in saves,
            )
            for ability in Ability
        },
        skills=skill_stats,
        passive_perception=10 + skill_stats[Skill.PERCEPTION.value].bonus,
        initiative=modifiers[Ability.DEXTERITY],
        speed=facts.speed + sum(effect.amount for effect in _of_type(effects, SpeedBonusEffect)),
        armor_class=armor_class(modifiers, effects),
        max_hp=max_hp(facts.classes, modifiers[Ability.CONSTITUTION], effects),
        hit_dice=hit_dice(facts.classes),
        spellcasting=[
            SpellcastingStats(
                class_name=c.name,
                ability=c.spellcasting_ability.value,
                save_dc=8 + pb + modifiers[c.spellcasting_ability],
                attack_bonus=pb + modifiers[c.spellcasting_ability],
            )
            for c in facts.classes if c.spellcasting_ability is not None
        ],
        spell_slots=spell_slots(facts.classes),
        pact_slots=pact_slots(facts.classes),
        resources=resources(facts, formula_values),
        proficiencies={
            category: sorted({p.value for p in proficiencies if p.category == category})
            for category in OTHER_PROFICIENCIES
        },
        senses=[SenseStats(name=name, range=distance) for name, distance in sorted(senses.items())],
        resistances=sorted({effect.damage_type for effect in _of_type(effects, ResistanceEffect)}),
    )


def get_computed_stats(character: Character, db: Session) -> ComputedStats:
    return compute_stats(build_facts(character, db))
