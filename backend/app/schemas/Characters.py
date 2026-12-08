from pydantic import BaseModel, Field, field_validator, model_validator

from ..models.Enums import Ability, Advancement

from .Choices import Selections

# Point buy (2024 rules): every score starts at 8 and may be raised to 15 using a budget of 27 points.
POINT_BUY_COSTS: dict[int, int] = {8: 0, 9: 1, 10: 2, 11: 3, 12: 4, 13: 5, 14: 7, 15: 9}
POINT_BUY_BUDGET = 27


class NewCharacter(BaseModel):
    """Model/schema for the Create Character endpoint POST body."""
    name: str = Field(max_length=255)  # max matches the Character.name column
    alignment: str | None = Field(default=None, max_length=50)
    species_id: int
    class_id: int
    subclass_id: int | None = None
    background_id: int
    ability_scores: dict[Ability, int]               # Base scores, bought with point buy
    background_ability_bonuses: dict[Ability, int]   # +2/+1 or +1/+1/+1 among the background's abilities
    advancement: Advancement = Advancement.XP
    selections: Selections = Field(default_factory=dict)  # Level 1 choices: choice id -> picked keys
    class_equipment: str | None = Field(default=None, max_length=5)       # Starting equipment option, e.g. "A"
    background_equipment: str | None = Field(default=None, max_length=5)

    @field_validator("name")
    @classmethod
    def _strip_name(cls, name: str) -> str:
        name = name.strip()
        if not name:
            raise ValueError("Name is required.")
        return name

    @field_validator("alignment")
    @classmethod
    def _strip_alignment(cls, alignment: str | None) -> str | None:
        return (alignment or "").strip() or None

    @model_validator(mode="after")
    def _check_point_buy_and_bonuses(self) -> "NewCharacter":
        if set(self.ability_scores) != set(Ability):
            raise ValueError("A score is required for each of the six abilities.")
        if any(score not in POINT_BUY_COSTS for score in self.ability_scores.values()):
            raise ValueError("Point buy scores must be between 8 and 15.")
        if sum(POINT_BUY_COSTS[score] for score in self.ability_scores.values()) > POINT_BUY_BUDGET:
            raise ValueError(f"Point buy scores cost more than {POINT_BUY_BUDGET} points.")

        if sorted(self.background_ability_bonuses.values()) not in ([1, 2], [1, 1, 1]):
            raise ValueError("Background bonuses must be +2/+1 or +1/+1/+1.")
        return self
