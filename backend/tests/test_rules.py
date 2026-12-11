"""Unit tests for sheet limits, choices, rests and leveling rules. No database needed."""

import pytest

from app.models.Enums import Advancement, ChoiceType
from app.schemas.Sheet import SheetItem, SheetSpell, SpellAccess
from app.services.choices import ChoiceOption, ResolvedChoice, SelectionError, validate_selections
from app.services.leveling import advancement_block, meets_prerequisites
from app.services.limits import check_items, check_spells, clamp, clamp_hit_dice_spent
from app.services.rests import RestError, check_hit_dice, short_rest_healing


# --- Limits ---

def test_clamp_and_hit_dice():
    assert clamp(30, 14) == 14 and clamp(-1, 14) == 0
    assert clamp_hit_dice_spent({12: 5, 6: 1, 8: 2}, {12: 3, 6: 1}) == {12: 3, 6: 1, 8: 0}


ACCESS = SpellAccess(spell_ids=[1, 2, 3, 4], max_level=1, cantrips_max=1, prepared_max=1)
LEVELS = {1: 0, 2: 0, 3: 1, 4: 1, 5: 2}


def test_check_spells():
    assert check_spells([SheetSpell(spell_id=1), SheetSpell(spell_id=3, prepared=True)], LEVELS, ACCESS) is None
    assert "not on your class" in check_spells([SheetSpell(spell_id=5)], LEVELS, ACCESS)
    assert "cantrips" in check_spells([SheetSpell(spell_id=1), SheetSpell(spell_id=2)], LEVELS, ACCESS)
    too_many = [SheetSpell(spell_id=3, prepared=True), SheetSpell(spell_id=4, prepared=True)]
    assert "prepare" in check_spells(too_many, LEVELS, ACCESS)
    above = SpellAccess(spell_ids=[5], max_level=1, cantrips_max=None, prepared_max=None)
    assert "above level 1" in check_spells([SheetSpell(spell_id=5)], LEVELS, above)


def test_check_items():
    categories = {1: "armor", 2: "armor", 3: "shield", 4: "gear"}
    attunement = {1: False, 2: False, 3: False, 4: True}
    assert check_items([SheetItem(item_id=1, equipped=True), SheetItem(item_id=3, equipped=True)], categories, attunement) is None
    assert "armor" in check_items([SheetItem(item_id=1, equipped=True), SheetItem(item_id=2, equipped=True)], categories, attunement)
    assert "attunement" in check_items([SheetItem(item_id=1, attuned=True)], categories, attunement)
    assert "at most 3" in check_items([SheetItem(item_id=4, attuned=True)] * 4, categories, {**attunement})


# --- Choices ---

def choice(id, choice_type, count, *keys):
    return ResolvedChoice(id, f"c{id}", choice_type, "Choose", count, "Test", [ChoiceOption(key, key) for key in keys])


SKILLS = choice(1, ChoiceType.SKILL, 2, "athletics", "perception", "survival", "intimidation")
EXPERTISE = choice(2, ChoiceType.EXPERTISE, 1, "athletics", "arcana")
ASI = choice(3, ChoiceType.ABILITY, 2, "strength", "dexterity")


def test_valid_selections():
    picks = {1: ["perception", "survival"], 3: ["strength", "strength"]}
    assert validate_selections([SKILLS, ASI], picks, {"athletics"}) == picks


@pytest.mark.parametrize("picks, message", [
    ({1: ["perception"]}, "choose 2"),
    ({1: ["perception", "stealth"]}, "not an option"),
    ({1: ["perception", "perception"]}, "different"),
    ({1: ["athletics", "perception"]}, "already proficient"),
    ({1: ["perception", "survival"], 9: ["x"]}, "don't belong"),
])
def test_invalid_selections(picks, message):
    with pytest.raises(SelectionError, match=message):
        validate_selections([SKILLS], picks, {"athletics"})


def test_expertise_needs_proficiency_including_this_batch():
    skills = choice(1, ChoiceType.SKILL, 1, "athletics", "arcana")
    assert validate_selections([EXPERTISE, skills], {1: ["arcana"], 2: ["arcana"]}, set())
    with pytest.raises(SelectionError, match="Expertise"):
        validate_selections([EXPERTISE, skills], {1: ["athletics"], 2: ["arcana"]}, set())


def test_fewer_picks_when_few_options_remain():
    one_left = choice(1, ChoiceType.SKILL, 2, "athletics", "perception")
    assert validate_selections([one_left], {1: ["perception"]}, {"athletics"}) == {1: ["perception"]}


# --- Rests ---

def test_short_rest_healing():
    assert short_rest_healing({12: 2}, 15, 2) == 15 + 4
    assert short_rest_healing({8: 1}, 1, -3) == 0
    assert short_rest_healing({}, None, 2) == 0
    with pytest.raises(RestError):
        short_rest_healing({6: 1}, 7, 0)
    with pytest.raises(RestError):
        short_rest_healing({6: 1}, None, 0)


def test_hit_dice_available():
    check_hit_dice({12: 2}, {12: 1}, {12: 3})
    with pytest.raises(RestError, match="1 unspent d12"):
        check_hit_dice({12: 2}, {12: 2}, {12: 3})


# --- Leveling ---

def test_multiclass_prerequisites_and_advancement():
    assert meets_prerequisites({"strength": 13}, {"strength": 13})
    assert not meets_prerequisites({"intelligence": 13}, {"intelligence": 12})
    assert advancement_block(Advancement.XP, 1, 299) == "Level 2 needs 300 XP."
    assert advancement_block(Advancement.XP, 1, 300) is None
    assert advancement_block(Advancement.MILESTONE, 1, 0) is None
    assert advancement_block(Advancement.MILESTONE, 20, 0) == "Already level 20."


def test_known_spells_are_not_picked_again():
    book = choice(4, ChoiceType.SPELL, 2, "magic_missile", "shield", "sleep")
    assert validate_selections([book], {4: ["sleep"]}, set(), {"magic_missile", "shield"}) == {4: ["sleep"]}
    with pytest.raises(SelectionError, match="already know"):
        validate_selections([book], {4: ["shield", "sleep"]}, set(), {"shield"})
    assert validate_selections([book], {}, set(), {"magic_missile", "shield", "sleep"}) == {4: []}
