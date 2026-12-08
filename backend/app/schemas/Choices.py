"""Schemas for player choices, leveling up and rests."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from ..models.Enums import ChoiceType

Selections = dict[int, list[Annotated[str, Field(max_length=100)]]]  # Choice id -> picked option keys


# --- Choices ---

class ChoiceOptionSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    name: str
    available: bool


class ChoiceSchema(BaseModel):
    """A choice the player has to make, with the options valid for the character (see services/choices.py)."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    selector_key: str
    choice_type: ChoiceType
    label: str
    count: int
    source: str
    options: list[ChoiceOptionSchema]


# --- Level up ---

class SubclassOption(BaseModel):
    id: int
    name: str
    description: str
    choices: list[ChoiceSchema]   # Choices the subclass grants at the new level


class FeatOption(BaseModel):
    id: int
    key: str
    name: str
    description: str
    choices: list[ChoiceSchema]   # Choices that come with the feat, e.g. Ability Score Improvement's abilities


class LevelUpClassOption(BaseModel):
    class_id: int
    name: str
    new_level: int                # Level in this class after leveling up
    eligible: bool
    reason: str | None            # Why it isn't eligible (multiclass prerequisites)
    hp_gain: int
    choices: list[ChoiceSchema]   # Class choices, plus the current subclass's choices at the new level
    grants_subclass: bool         # A subclass must be chosen
    subclass_options: list[SubclassOption]
    allows_feat: bool             # A feat (such as Ability Score Improvement) must be chosen


class LevelUpOptions(BaseModel):
    allowed: bool
    reason: str | None
    current_level: int
    xp_needed: int | None         # XP for the next level, in XP advancement
    classes: list[LevelUpClassOption]
    species_choices: list[ChoiceSchema]
    feats: list[FeatOption]


class LevelUpRequest(BaseModel):
    """Selections hold the picks for every choice: class, subclass, species and the chosen feat's."""
    model_config = ConfigDict(extra="forbid")

    class_id: int
    subclass_id: int | None = None
    feat_id: int | None = None
    selections: Selections = Field(default_factory=dict)


# --- Rests ---

class RestRequest(BaseModel):
    """A short rest can spend hit dice (die size -> count); the player rolls them and sends the total rolled.
    A long rest takes nothing else."""
    model_config = ConfigDict(extra="forbid")

    type: Literal["short", "long"]
    hit_dice: dict[Annotated[int, Field(ge=4, le=12)], Annotated[int, Field(ge=0, le=20)]] = Field(default_factory=dict)
    rolled_total: int | None = Field(default=None, ge=0, le=1000)
