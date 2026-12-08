import enum


class Ability(enum.Enum):
    STRENGTH = "strength"
    DEXTERITY = "dexterity"
    CONSTITUTION = "constitution"
    INTELLIGENCE = "intelligence"
    WISDOM = "wisdom"
    CHARISMA = "charisma"


class Skill(enum.Enum):
    """Each skill's ability is in rules/tables.py (SKILL_ABILITIES)."""
    ACROBATICS = "acrobatics"
    ANIMAL_HANDLING = "animal_handling"
    ARCANA = "arcana"
    ATHLETICS = "athletics"
    DECEPTION = "deception"
    HISTORY = "history"
    INSIGHT = "insight"
    INTIMIDATION = "intimidation"
    INVESTIGATION = "investigation"
    MEDICINE = "medicine"
    NATURE = "nature"
    PERCEPTION = "perception"
    PERFORMANCE = "performance"
    PERSUASION = "persuasion"
    RELIGION = "religion"
    SLEIGHT_OF_HAND = "sleight_of_hand"
    STEALTH = "stealth"
    SURVIVAL = "survival"


class CasterType(enum.Enum):
    """Determines which spell slot table a class uses."""
    NONE = "none"
    FULL = "full"
    HALF = "half"
    THIRD = "third"
    PACT = "pact"


class ChoiceType(enum.Enum):
    SPELL = "spell"
    FEATURE = "feature"
    SKILL = "skill"
    EXPERTISE = "expertise"
    ABILITY = "ability"
    FEAT = "feat"


class Recharge(enum.Enum):
    SHORT_REST = "short_rest"
    LONG_REST = "long_rest"
    NONE = "none"


class Advancement(enum.Enum):
    """How a character levels up: when its XP reaches the next threshold, or whenever the player decides."""
    XP = "xp"
    MILESTONE = "milestone"


class ItemCategory(enum.Enum):
    WEAPON = "weapon"
    ARMOR = "armor"
    SHIELD = "shield"
    GEAR = "gear"
    TOOL = "tool"


class FeatCategory(enum.Enum):
    ORIGIN = "origin"
    GENERAL = "general"
    FIGHTING_STYLE = "fighting_style"
    EPIC_BOON = "epic_boon"


class FeatSource(enum.Enum):
    """Where a character's feat came from."""
    BACKGROUND = "background"
    ASI = "asi"
    SPECIES = "species"
    OTHER = "other"


class SpellSchool(enum.Enum):
    ABJURATION = "abjuration"
    CONJURATION = "conjuration"
    DIVINATION = "divination"
    ENCHANTMENT = "enchantment"
    EVOCATION = "evocation"
    ILLUSION = "illusion"
    NECROMANCY = "necromancy"
    TRANSMUTATION = "transmutation"


class AttackType(enum.Enum):
    MELEE = "melee"
    RANGED = "ranged"
