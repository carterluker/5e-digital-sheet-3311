"""Unit tests for the rules calculations in services/derived.py and services/effects.py. No database needed."""

from app.models.Enums import Ability, CasterType, Recharge
from app.schemas.Effects import (
    AbilityBonusEffect, ArmorClassEffect, ExpertiseEffect, HpPerLevelEffect, ProficiencyEffect, ResourceEffect,
    SenseEffect, SpeedBonusEffect,
)
from app.services.derived import CharacterFacts, ClassFacts, ResourceFacts, compute_stats, evaluate_formula
from app.services.effects import merge_resource_effects

BARBARIAN = ClassFacts(key="barbarian", name="Barbarian", levels=3, hit_die=12)
WIZARD = ClassFacts(
    key="wizard", name="Wizard", levels=1, hit_die=6,
    caster_type=CasterType.FULL, spellcasting_ability=Ability.INTELLIGENCE,
)
SCORES = {
    Ability.STRENGTH: 15, Ability.DEXTERITY: 14, Ability.CONSTITUTION: 14,
    Ability.INTELLIGENCE: 13, Ability.WISDOM: 10, Ability.CHARISMA: 8,
}


def facts(classes=(BARBARIAN, WIZARD), effects=(), scores=None, resources=None, speed=30) -> CharacterFacts:
    return CharacterFacts(
        base_scores=dict(scores or SCORES),
        classes=list(classes),
        speed=speed,
        effects=list(effects),
        resources=resources or {},
    )


def skill(value: str) -> ProficiencyEffect:
    return ProficiencyEffect(category="skill", value=value)


# --- Level, HP and hit dice ---

def test_multiclass_level_hp_and_hit_dice():
    stats = compute_stats(facts())
    assert stats.level == 4
    assert stats.proficiency_bonus == 2
    # 12 (full die, starting class) + 7 + 7 + 4 (averages) + Con +2 for each of 4 levels
    assert stats.max_hp == 12 + 7 + 7 + 4 + 2 * 4
    assert stats.hit_dice == {12: 3, 6: 1}


def test_starting_class_decides_the_full_hit_die():
    stats = compute_stats(facts(classes=(WIZARD, BARBARIAN)))
    assert stats.max_hp == 6 + 7 + 7 + 7 + 2 * 4


def test_hp_is_at_least_one_per_level_and_includes_hp_per_level():
    weak = {**SCORES, Ability.CONSTITUTION: 3}  # modifier -4
    assert compute_stats(facts(classes=(WIZARD,), scores=weak)).max_hp == 2
    tough = compute_stats(facts(effects=[HpPerLevelEffect(amount=2)]))
    assert tough.max_hp == 12 + 7 + 7 + 4 + 2 * 4 + 2 * 4


def test_proficiency_bonus_steps():
    assert compute_stats(facts(classes=(ClassFacts("x", "X", 5, 8),))).proficiency_bonus == 3
    assert compute_stats(facts(classes=(ClassFacts("x", "X", 17, 8),))).proficiency_bonus == 6


# --- Abilities, saves and skills ---

def test_ability_bonuses_are_capped_at_20():
    scores = {**SCORES, Ability.STRENGTH: 17}
    bonuses = [AbilityBonusEffect(ability=Ability.STRENGTH, amount=2)] * 2
    assert compute_stats(facts(scores=scores, effects=bonuses)).abilities["strength"].score == 20

    boon = bonuses + [AbilityBonusEffect(ability=Ability.STRENGTH, amount=1, max=30)]
    assert compute_stats(facts(scores=scores, effects=boon)).abilities["strength"].score == 22


def test_saving_throws_use_proficiency_effects():
    stats = compute_stats(facts(effects=[ProficiencyEffect(category="saving_throw", value="strength")]))
    assert stats.abilities["strength"].save_proficient
    assert stats.abilities["strength"].save == 2 + 2
    assert not stats.abilities["intelligence"].save_proficient
    assert stats.abilities["intelligence"].save == 1


def test_skills_proficiency_and_expertise():
    stats = compute_stats(facts(effects=[
        skill("arcana"), ExpertiseEffect(skill="arcana"),  # Int +1, PB 2 doubled
        skill("athletics"),                                # Str +2, PB 2
        ExpertiseEffect(skill="stealth"),                  # Expertise without proficiency does nothing
    ]))
    assert stats.skills["arcana"].bonus == 1 + 4 and stats.skills["arcana"].expertise
    assert stats.skills["athletics"].bonus == 2 + 2 and not stats.skills["athletics"].expertise
    assert stats.skills["stealth"].bonus == 2 and not stats.skills["stealth"].proficient


def test_passive_perception_initiative_and_speed():
    stats = compute_stats(facts(effects=[skill("perception"), SpeedBonusEffect(amount=10)], speed=30))
    assert stats.passive_perception == 10 + 0 + 2
    assert stats.initiative == 2
    assert stats.speed == 40


# --- Armor class ---

def test_unarmored_defense_beats_plain_unarmored():
    plain = compute_stats(facts())
    assert plain.armor_class == 12
    defense = ArmorClassEffect(base=10, abilities=[Ability.DEXTERITY, Ability.CONSTITUTION])
    assert compute_stats(facts(effects=[defense])).armor_class == 14


# --- Spellcasting ---

def test_spellcasting_and_slots():
    stats = compute_stats(facts())
    assert len(stats.spellcasting) == 1
    wizard = stats.spellcasting[0]
    assert (wizard.class_name, wizard.ability, wizard.save_dc, wizard.attack_bonus) == ("Wizard", "intelligence", 11, 3)
    assert stats.spell_slots == {1: 2, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 0, 9: 0}
    assert stats.pact_slots is None


def test_half_casters_round_up_and_pact_magic_is_separate():
    paladin = ClassFacts("paladin", "Paladin", 3, 10, CasterType.HALF, Ability.CHARISMA)
    warlock = ClassFacts("warlock", "Warlock", 3, 8, CasterType.PACT, Ability.CHARISMA)
    stats = compute_stats(facts(classes=(paladin, WIZARD, warlock)))
    # Caster level: ceil(3 / 2) + 1 = 3
    assert stats.spell_slots[1] == 4 and stats.spell_slots[2] == 2 and stats.spell_slots[3] == 0
    assert stats.pact_slots.level == 2 and stats.pact_slots.count == 2


def test_non_casters_have_no_slots():
    stats = compute_stats(facts(classes=(BARBARIAN,)))
    assert stats.spellcasting == []
    assert sum(stats.spell_slots.values()) == 0


# --- Resources ---

def test_resource_effect_with_highest_level_wins():
    merged = merge_resource_effects([
        (1, ResourceEffect(resource_key="rage")),          # From the Rage feature: no fixed max
        (1, ResourceEffect(resource_key="rage", max=2)),
        (3, ResourceEffect(resource_key="rage", max=3)),
        (1, SenseEffect(name="darkvision", range=60)),
    ])
    rage = [effect for effect in merged if isinstance(effect, ResourceEffect)]
    assert rage == [ResourceEffect(resource_key="rage", max=3)]
    assert len(merged) == 2


def test_resource_max_from_effect_or_formula():
    resources = {
        "rage": ResourceFacts("rage", "Rage", Recharge.LONG_REST, used=1),
        "breath_weapon": ResourceFacts("breath_weapon", "Breath Weapon", Recharge.LONG_REST, "proficiency_bonus"),
    }
    effects = [ResourceEffect(resource_key="rage", max=3), ResourceEffect(resource_key="breath_weapon")]
    stats = compute_stats(facts(classes=(ClassFacts("x", "X", 5, 8),), effects=effects, resources=resources))
    by_key = {resource.key: resource for resource in stats.resources}
    assert (by_key["rage"].max, by_key["rage"].used) == (3, 1)
    assert by_key["breath_weapon"].max == 3


def test_formulas_are_at_least_one():
    assert evaluate_formula("charisma_modifier", {"charisma_modifier": -1}) == 1
    assert evaluate_formula("2", {}) == 2
    assert evaluate_formula("wizard_level", {"wizard_level": 4}) == 4
    assert evaluate_formula("sorcerer_level", {}) == 1
