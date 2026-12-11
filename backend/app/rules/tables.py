"""Fixed rules tables (SRD 5.2). Constants only; the calculations that use them are in services/derived.py."""

from ..models.Enums import Ability, Skill

MAX_LEVEL = 20

SKILL_ABILITIES: dict[Skill, Ability] = {
    Skill.ACROBATICS: Ability.DEXTERITY,
    Skill.ANIMAL_HANDLING: Ability.WISDOM,
    Skill.ARCANA: Ability.INTELLIGENCE,
    Skill.ATHLETICS: Ability.STRENGTH,
    Skill.DECEPTION: Ability.CHARISMA,
    Skill.HISTORY: Ability.INTELLIGENCE,
    Skill.INSIGHT: Ability.WISDOM,
    Skill.INTIMIDATION: Ability.CHARISMA,
    Skill.INVESTIGATION: Ability.INTELLIGENCE,
    Skill.MEDICINE: Ability.WISDOM,
    Skill.NATURE: Ability.INTELLIGENCE,
    Skill.PERCEPTION: Ability.WISDOM,
    Skill.PERFORMANCE: Ability.CHARISMA,
    Skill.PERSUASION: Ability.CHARISMA,
    Skill.RELIGION: Ability.INTELLIGENCE,
    Skill.SLEIGHT_OF_HAND: Ability.DEXTERITY,
    Skill.STEALTH: Ability.DEXTERITY,
    Skill.SURVIVAL: Ability.WISDOM,
}


def proficiency_bonus_for_level(level: int) -> int:
    """Returns the proficiency bonus, which is +2 at levels 1-4 and rises by 1 every 4 levels to +6 at 17-20."""
    return 2 + (max(1, level) - 1) // 4


# Multiclass Spellcaster table: caster level -> slots for spell levels 1-9. Single-class full casters use it
# directly, and half casters at ceil(level / 2) match their own class table.
SPELL_SLOTS: dict[int, list[int]] = {
    0:  [0, 0, 0, 0, 0, 0, 0, 0, 0],
    1:  [2, 0, 0, 0, 0, 0, 0, 0, 0],
    2:  [3, 0, 0, 0, 0, 0, 0, 0, 0],
    3:  [4, 2, 0, 0, 0, 0, 0, 0, 0],
    4:  [4, 3, 0, 0, 0, 0, 0, 0, 0],
    5:  [4, 3, 2, 0, 0, 0, 0, 0, 0],
    6:  [4, 3, 3, 0, 0, 0, 0, 0, 0],
    7:  [4, 3, 3, 1, 0, 0, 0, 0, 0],
    8:  [4, 3, 3, 2, 0, 0, 0, 0, 0],
    9:  [4, 3, 3, 3, 1, 0, 0, 0, 0],
    10: [4, 3, 3, 3, 2, 0, 0, 0, 0],
    11: [4, 3, 3, 3, 2, 1, 0, 0, 0],
    12: [4, 3, 3, 3, 2, 1, 0, 0, 0],
    13: [4, 3, 3, 3, 2, 1, 1, 0, 0],
    14: [4, 3, 3, 3, 2, 1, 1, 0, 0],
    15: [4, 3, 3, 3, 2, 1, 1, 1, 0],
    16: [4, 3, 3, 3, 2, 1, 1, 1, 0],
    17: [4, 3, 3, 3, 2, 1, 1, 1, 1],
    18: [4, 3, 3, 3, 3, 1, 1, 1, 1],
    19: [4, 3, 3, 3, 3, 2, 1, 1, 1],
    20: [4, 3, 3, 3, 3, 2, 2, 1, 1],
}

# Pact Magic: Warlock level -> (slot level, number of slots).
PACT_SLOTS: dict[int, tuple[int, int]] = {
    1: (1, 1), 2: (1, 2), 3: (2, 2), 4: (2, 2), 5: (3, 2), 6: (3, 2), 7: (4, 2), 8: (4, 2), 9: (5, 2), 10: (5, 2),
    11: (5, 3), 12: (5, 3), 13: (5, 3), 14: (5, 3), 15: (5, 3), 16: (5, 3), 17: (5, 4), 18: (5, 4), 19: (5, 4), 20: (5, 4),
}

# XP needed to reach each level.
XP_THRESHOLDS: dict[int, int] = {
    1: 0, 2: 300, 3: 900, 4: 2_700, 5: 6_500, 6: 14_000, 7: 23_000, 8: 34_000, 9: 48_000, 10: 64_000,
    11: 85_000, 12: 100_000, 13: 120_000, 14: 140_000, 15: 165_000, 16: 195_000, 17: 225_000, 18: 265_000,
    19: 305_000, 20: 355_000,
}
