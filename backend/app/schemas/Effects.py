"""The format of the `effects` lists stored on Progression, Feature and Feat.

An effect is a JSON object whose `type` picks one of the models below. The content loader validates every
effects list with `parse_effects`, so an unknown type or field stops startup with an error naming the file.
services/effects.py collects a character's effects; services/derived.py turns them into the sheet's values.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

from ..models.Enums import Ability, Skill

ProficiencyCategory = Literal["saving_throw", "skill", "armor", "weapon", "tool", "language"]


class _Effect(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ProficiencyEffect(_Effect):
    """Proficiency in a saving throw (value: an Ability), a skill (value: a Skill), or anything else by name."""
    type: Literal["proficiency"] = "proficiency"
    category: ProficiencyCategory
    value: str = Field(min_length=1, max_length=100)
    starting_class_only: bool = False  # In a class's progression: not gained when multiclassing into the class

    @model_validator(mode="after")
    def _check_value(self) -> "ProficiencyEffect":
        if self.category == "saving_throw":
            Ability(self.value)
        elif self.category == "skill":
            Skill(self.value)
        return self


class ExpertiseEffect(_Effect):
    """Doubles the proficiency bonus for a skill the character is proficient in."""
    type: Literal["expertise"] = "expertise"
    skill: Skill


class AbilityBonusEffect(_Effect):
    """Raises an ability score. `max` is the highest the score can reach from bonuses (Epic Boons use 30)."""
    type: Literal["ability_bonus"] = "ability_bonus"
    ability: Ability
    amount: int = Field(ge=1, le=10)
    max: int = Field(default=20, ge=1, le=30)


class SpeedBonusEffect(_Effect):
    type: Literal["speed_bonus"] = "speed_bonus"
    amount: int


class HpPerLevelEffect(_Effect):
    """Extra hit points for every character level, such as Dwarven Toughness."""
    type: Literal["hp_per_level"] = "hp_per_level"
    amount: int = Field(ge=1, le=10)


class ArmorClassEffect(_Effect):
    """An alternative AC calculation, used when it is higher: base + the modifiers of `abilities`."""
    type: Literal["armor_class"] = "armor_class"
    base: int = Field(ge=0, le=30)
    abilities: list[Ability] = Field(default_factory=list)
    shield_allowed: bool = True


class ResourceEffect(_Effect):
    """Grants a Resource with a fixed maximum. If several progressions grant the same resource, the one from
    the highest level wins (e.g. Rage: 2 uses at level 1, 3 at level 3)."""
    type: Literal["resource"] = "resource"
    resource_key: str = Field(min_length=1, max_length=100)
    max: int | None = Field(default=None, ge=0, le=100)  # None = use the Resource's max_formula


class SpellCapacityEffect(_Effect):
    """How many cantrips and prepared spells a class allows. The highest level's values win for each class."""
    type: Literal["spell_capacity"] = "spell_capacity"
    class_key: str = Field(min_length=1, max_length=100)
    cantrips: int = Field(ge=0, le=50)
    prepared: int = Field(ge=0, le=100)


class SenseEffect(_Effect):
    type: Literal["sense"] = "sense"
    name: str = Field(min_length=1, max_length=50)  # e.g. "darkvision"
    range: int = Field(ge=0, le=1000)


class ResistanceEffect(_Effect):
    type: Literal["resistance"] = "resistance"
    damage_type: str = Field(min_length=1, max_length=50)


Effect = Annotated[
    ProficiencyEffect | ExpertiseEffect | AbilityBonusEffect | SpeedBonusEffect | HpPerLevelEffect
    | ArmorClassEffect | ResourceEffect | SpellCapacityEffect | SenseEffect | ResistanceEffect,
    Field(discriminator="type"),
]

_effects_adapter = TypeAdapter(list[Effect])


def parse_effects(data: list) -> list[Effect]:
    """Validates a stored or JSON effects list. Raises pydantic.ValidationError when it is invalid."""
    return _effects_adapter.validate_python(data)
