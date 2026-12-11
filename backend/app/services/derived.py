"""Computes the character sheet's read-only values, such as modifiers, saves, skills, AC, max HP and spell slots.

`build_facts` reads the database into plain dataclasses, so `compute_stats` can be tested without a database.
"""

import math
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from ..models.Character import Character
from ..models.CharacterClassLevel import CharacterClassLevel
from ..models.Enums import Ability, CasterType, ChoiceType, Recharge, Skill
from ..models.Resource import Resource
from ..models.Spell import Spell

from ..rules.tables import MAX_LEVEL, PACT_SLOTS, SKILL_ABILITIES, SPELL_SLOTS, proficiency_bonus_for_level
from ..schemas.Effects import (
    AbilityBonusEffect, ArmorClassEffect, Effect, ExpertiseEffect, HpPerLevelEffect, ProficiencyEffect,
    ResistanceEffect, ResourceEffect, SenseEffect, SpeedBonusEffect, SpellCapacityEffect,
)
from ..schemas.Items import ArmorStats, WeaponStats
from ..schemas.Sheet import (
    AbilityStats, ComputedStats, PactSlots, ResourceStats, SenseStats, SkillStats, SpellAccess, SpellcastingStats,
    WeaponAttack,
)

from sqlalchemy import select
from sqlalchemy.orm import Session

from .effects import collect_effects, ordered_class_levels

DEFAULT_SCORE_CAP = 20
HEAVY_ARMOR_SPEED_PENALTY = 10
CARRYING_CAPACITY_PER_STRENGTH = 15
OTHER_PROFICIENCIES = ("armor", "weapon", "tool", "language")


# --- Facts ---

@dataclass(frozen=True)
class ClassFacts:
    key: str
    name: str
    levels: int
    hit_die: int
    caster_type: CasterType = CasterType.NONE  # The class's, or its subclass's (e.g. a third caster)
    spellcasting_ability: Ability | None = None


@dataclass(frozen=True)
class ResourceFacts:
    key: str
    name: str
    recharge: Recharge
    max_formula: str | None = None
    used: int = 0


@dataclass(frozen=True)
class ItemFacts:
    name: str
    weight: float = 0
    quantity: int = 1
    equipped: bool = False
    weapon: WeaponStats | None = None
    armor: ArmorStats | None = None


@dataclass
class CharacterFacts:
    base_scores: dict[Ability, int]
    classes: list[ClassFacts]  # Starting class first
    speed: int  # The species' speed, before bonuses
    effects: list[Effect]
    resources: dict[str, ResourceFacts] = field(default_factory=dict)  # Resources granted by ResourceEffects
    spell_ids: set[int] = field(default_factory=set)  # Spells the character can know
    items: list[ItemFacts] = field(default_factory=list)


def _class_facts(class_level: CharacterClassLevel) -> ClassFacts:
    character_class, subclass = class_level.character_class, class_level.subclass
    caster_type = character_class.caster_type
    ability = character_class.spellcasting_ability
    if caster_type == CasterType.NONE and subclass is not None and subclass.caster_type is not None:
        caster_type, ability = subclass.caster_type, subclass.spellcasting_ability
    return ClassFacts(
        key=character_class.key,
        name=character_class.name,
        levels=class_level.levels,
        hit_die=character_class.hit_die,
        caster_type=caster_type,
        spellcasting_ability=ability,
    )


def _spell_ids(character: Character, db: Session) -> set[int]:
    """Returns the ids of spells on the character's class and subclass spell lists, plus spells chosen in SPELL
    choices."""

    spell_ids: set[int] = set()
    for class_level in character.class_levels:
        for owner in (class_level.character_class, class_level.subclass):
            if owner is not None and owner.spell_list is not None and owner.spellcasting_ability is not None:
                spell_ids |= {spell.id for spell in owner.spell_list.spells}

    chosen = [
        key for selection in character.selections if selection.choice.choice_type == ChoiceType.SPELL
        for key in selection.value
    ]
    if chosen:
        spell_ids |= set(db.execute(select(Spell.id).where(Spell.key.in_(chosen))).scalars())
    return spell_ids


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
        classes=[_class_facts(class_level) for class_level in ordered_class_levels(character)],
        speed=character.species.speed if character.species else 30,
        effects=effects,
        resources=resources,
        spell_ids=_spell_ids(character, db),
        items=[
            ItemFacts(
                name=character_item.item.name,
                weight=character_item.item.weight,
                quantity=character_item.quantity,
                equipped=character_item.equipped,
                weapon=WeaponStats.model_validate(character_item.item.weapon) if character_item.item.weapon else None,
                armor=ArmorStats.model_validate(character_item.item.armor) if character_item.item.armor else None,
            )
            for character_item in character.items
        ],
    )


# --- Calculations ---

def modifier(score: int) -> int:
    return (score - 10) // 2


def _of_type[T](effects: list[Effect], effect_type: type[T]) -> list[T]:
    return [effect for effect in effects if isinstance(effect, effect_type)]


def ability_scores(base_scores: dict[Ability, int], effects: list[Effect]) -> dict[Ability, int]:
    """Adds every bonus to each base score, capped at the highest cap among the ability's bonuses (normally 20).
    A score that is already above the cap is never lowered."""

    scores = {}
    bonuses = _of_type(effects, AbilityBonusEffect)
    for ability, base in base_scores.items():
        own = [bonus for bonus in bonuses if bonus.ability == ability]
        cap = max((bonus.max for bonus in own), default=DEFAULT_SCORE_CAP)
        scores[ability] = max(base, min(cap, base + sum(bonus.amount for bonus in own)))
    return scores


def max_hp(classes: list[ClassFacts], constitution_modifier: int, effects: list[Effect]) -> int:
    """Returns max HP, using the full hit die for the starting class's first level and the fixed average
    (die / 2 + 1) for every other level. Each level adds the Constitution modifier (at least 1 HP per level) and
    any hp_per_level bonuses."""

    per_level_bonus = sum(effect.amount for effect in _of_type(effects, HpPerLevelEffect))
    total = 0
    for index, class_facts in enumerate(classes):
        for level in range(1, class_facts.levels + 1):
            die_value = class_facts.hit_die if (index == 0 and level == 1) else class_facts.hit_die // 2 + 1
            total += max(1, die_value + constitution_modifier) + per_level_bonus
    return total


def hit_dice(classes: list[ClassFacts]) -> dict[int, int]:
    dice = Counter()
    for class_facts in classes:
        dice[class_facts.hit_die] += class_facts.levels
    return dict(sorted(dice.items(), reverse=True))


def caster_level(classes: list[ClassFacts]) -> int:
    """Returns the level used in the Multiclass Spellcaster table. Full casters count fully, half casters count
    half (rounded up) and third casters a third (rounded down). Pact Magic has its own slots and doesn't count."""

    full = sum(class_facts.levels for class_facts in classes if class_facts.caster_type == CasterType.FULL)
    half = sum(class_facts.levels for class_facts in classes if class_facts.caster_type == CasterType.HALF)
    third = sum(class_facts.levels for class_facts in classes if class_facts.caster_type == CasterType.THIRD)
    return min(MAX_LEVEL, full + math.ceil(half / 2) + third // 3)


def spell_slots(classes: list[ClassFacts]) -> dict[int, int]:
    return dict(enumerate(SPELL_SLOTS[caster_level(classes)], start=1))


def pact_slots(classes: list[ClassFacts]) -> PactSlots | None:
    levels = sum(class_facts.levels for class_facts in classes if class_facts.caster_type == CasterType.PACT)
    if levels == 0:
        return None
    slot_level, count = PACT_SLOTS[min(MAX_LEVEL, levels)]
    return PactSlots(level=slot_level, count=count)


def _equipped(items: list[ItemFacts]) -> tuple[ArmorStats | None, ArmorStats | None]:
    """Returns the equipped armor and shield, or None for either one that isn't equipped."""

    armor = next((item.armor for item in items if item.equipped and item.armor and item.armor.category != "shield"), None)
    shield = next((item.armor for item in items if item.equipped and item.armor and item.armor.category == "shield"), None)
    return armor, shield


def armor_class(modifiers: dict[Ability, int], effects: list[Effect], armor: ArmorStats | None = None,
                shield: ArmorStats | None = None) -> int:
    """Returns AC. Armor gives its base AC plus Dexterity, capped by the armor. Without armor, AC is 10 plus
    Dexterity, or an armor_class effect such as Unarmored Defense if higher (with a shield, only effects that allow
    one). A shield adds its bonus."""

    dexterity = modifiers[Ability.DEXTERITY]
    if armor is not None:
        total = armor.base_ac + (dexterity if armor.dex_cap is None else min(dexterity, armor.dex_cap))
    else:
        options = [10 + dexterity]
        for effect in _of_type(effects, ArmorClassEffect):
            if shield is None or effect.shield_allowed:
                options.append(effect.base + sum(modifiers[ability] for ability in effect.abilities))
        total = max(options)
    return total + (shield.base_ac if shield is not None else 0)


def spell_access(facts: CharacterFacts, slots: dict[int, int], pact: PactSlots | None) -> SpellAccess:
    capacities = _of_type(facts.effects, SpellCapacityEffect)
    max_level = max([level for level, count in slots.items() if count > 0] + [pact.level if pact else 0])
    return SpellAccess(
        spell_ids=sorted(facts.spell_ids),
        max_level=max_level,
        cantrips_max=sum(capacity.cantrips for capacity in capacities) if capacities else None,
        prepared_max=sum(capacity.prepared for capacity in capacities) if capacities else None,
    )


def _signed(value: int) -> str:
    return f"+ {value}" if value >= 0 else f"- {-value}"


def weapon_attacks(items: list[ItemFacts], modifiers: dict[Ability, int], proficiency_bonus: int,
                   weapon_proficiencies: set[str]) -> list[WeaponAttack]:
    """Returns an attack for each equipped weapon. Melee weapons use Strength and ranged weapons use Dexterity,
    while finesse weapons use the higher of the two. Proficiency adds the proficiency bonus to the attack roll."""

    attacks = []
    for item in items:
        weapon = item.weapon
        if not item.equipped or weapon is None:
            continue
        if "finesse" in weapon.properties:
            ability = max((Ability.STRENGTH, Ability.DEXTERITY), key=lambda option: modifiers[option])
        else:
            ability = Ability.DEXTERITY if weapon.kind == "ranged" else Ability.STRENGTH
        modifier_value = modifiers[ability]
        proficient = (f"{weapon.category.title()} weapons" in weapon_proficiencies) or (item.name in weapon_proficiencies)
        attacks.append(WeaponAttack(
            name=item.name,
            ability=ability.value,
            attack_bonus=modifier_value + (proficiency_bonus if proficient else 0),
            damage=f"{weapon.damage} {_signed(modifier_value)} {weapon.damage_type}" if modifier_value else f"{weapon.damage} {weapon.damage_type}",
            proficient=proficient,
            properties=list(weapon.properties),
            range=f"{weapon.range.normal}/{weapon.range.long} ft." if weapon.range else None,
        ))
    return attacks


def evaluate_formula(formula: str, values: dict[str, int]) -> int:
    """Evaluates a Resource max_formula, which is an integer or one name from `values` (unknown names count as 0).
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
    level = sum(class_facts.levels for class_facts in facts.classes)
    proficiency_bonus = proficiency_bonus_for_level(level)

    scores = ability_scores(facts.base_scores, effects)
    modifiers = {ability: modifier(score) for ability, score in scores.items()}

    proficient: dict[str, set[str]] = defaultdict(set)  # Category -> values
    for effect in _of_type(effects, ProficiencyEffect):
        proficient[effect.category].add(effect.value)
    saves = {Ability(value) for value in proficient["saving_throw"]}
    skills = {Skill(value) for value in proficient["skill"]}
    expertise = {effect.skill for effect in _of_type(effects, ExpertiseEffect)} & skills

    skill_stats = {}
    for skill, ability in SKILL_ABILITIES.items():
        if skill in expertise:
            bonus = modifiers[ability] + proficiency_bonus * 2
        elif skill in skills:
            bonus = modifiers[ability] + proficiency_bonus
        else:
            bonus = modifiers[ability]
        skill_stats[skill.value] = SkillStats(
            ability=ability.value, bonus=bonus, proficient=skill in skills, expertise=skill in expertise,
        )

    formula_values = {
        "proficiency_bonus": proficiency_bonus,
        "level": level,
        **{f"{ability.value}_modifier": value for ability, value in modifiers.items()},
        **{f"{class_facts.key}_level": class_facts.levels for class_facts in facts.classes},
    }

    armor, shield = _equipped(facts.items)
    armor_untrained = any(worn is not None and worn.proficiency not in proficient["armor"] for worn in (armor, shield))
    speed = facts.speed + sum(effect.amount for effect in _of_type(effects, SpeedBonusEffect))
    if armor is not None and armor.strength_requirement and scores[Ability.STRENGTH] < armor.strength_requirement:
        speed -= HEAVY_ARMOR_SPEED_PENALTY

    slots = spell_slots(facts.classes)
    pact = pact_slots(facts.classes)

    senses: dict[str, int] = {}
    for sense in _of_type(effects, SenseEffect):
        senses[sense.name] = max(sense.range, senses.get(sense.name, 0))

    return ComputedStats(
        level=level,
        proficiency_bonus=proficiency_bonus,
        abilities={
            ability.value: AbilityStats(
                score=scores[ability],
                modifier=modifiers[ability],
                save=modifiers[ability] + (proficiency_bonus if ability in saves else 0),
                save_proficient=ability in saves,
            )
            for ability in Ability
        },
        skills=skill_stats,
        passive_perception=10 + skill_stats[Skill.PERCEPTION.value].bonus,
        initiative=modifiers[Ability.DEXTERITY],
        speed=max(0, speed),
        armor_class=armor_class(modifiers, effects, armor, shield),
        armor_untrained=armor_untrained,
        stealth_disadvantage=armor is not None and armor.stealth_disadvantage,
        max_hp=max_hp(facts.classes, modifiers[Ability.CONSTITUTION], effects),
        hit_dice=hit_dice(facts.classes),
        spellcasting=[
            SpellcastingStats(
                class_name=class_facts.name,
                ability=class_facts.spellcasting_ability.value,
                save_dc=8 + proficiency_bonus + modifiers[class_facts.spellcasting_ability],
                attack_bonus=proficiency_bonus + modifiers[class_facts.spellcasting_ability],
            )
            for class_facts in facts.classes if class_facts.spellcasting_ability is not None
        ],
        spell_slots=slots,
        pact_slots=pact,
        spell_access=spell_access(facts, slots, pact),
        attacks=weapon_attacks(facts.items, modifiers, proficiency_bonus, proficient["weapon"]),
        carried_weight=round(sum(item.weight * item.quantity for item in facts.items), 2),
        carrying_capacity=scores[Ability.STRENGTH] * CARRYING_CAPACITY_PER_STRENGTH,
        resources=resources(facts, formula_values),
        proficiencies={category: sorted(proficient[category]) for category in OTHER_PROFICIENCIES},
        senses=[SenseStats(name=name, range=distance) for name, distance in sorted(senses.items())],
        resistances=sorted({effect.damage_type for effect in _of_type(effects, ResistanceEffect)}),
    )


def get_computed_stats(character: Character, db: Session) -> ComputedStats:
    return compute_stats(build_facts(character, db))
