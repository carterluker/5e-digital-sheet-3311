"""The formats of the JSON stored on Item (`weapon`, `armor`) and of starting equipment. The content loader validates them."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

WeaponProperty = Literal[
    "ammunition", "finesse", "heavy", "light", "loading", "reach", "thrown", "two_handed", "versatile",
]


class WeaponRange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    normal: int = Field(ge=0)
    long: int = Field(ge=0)


class WeaponStats(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Literal["simple", "martial"]
    kind: Literal["melee", "ranged"]
    damage: str = Field(min_length=1, max_length=20)        # e.g. "1d8"
    damage_type: str = Field(min_length=1, max_length=20)   # e.g. "slashing"
    properties: list[WeaponProperty] = Field(default_factory=list)
    versatile_damage: str | None = None                      # Two-handed damage of a versatile weapon
    range: WeaponRange | None = None                         # Ranged and thrown weapons
    mastery: str | None = None                               # Weapon mastery property, e.g. "sap"


class ArmorStats(BaseModel):
    """Armor: AC = base_ac + Dex modifier, capped at dex_cap (None = no cap). Shields: base_ac is the AC bonus."""
    model_config = ConfigDict(extra="forbid")

    category: Literal["light", "medium", "heavy", "shield"]
    base_ac: int = Field(ge=0, le=30)
    dex_cap: int | None = None
    strength_requirement: int | None = None
    stealth_disadvantage: bool = False

    @property
    def proficiency(self) -> str:
        """The armor proficiency needed to use it without penalty, as granted by proficiency effects."""
        return "Shields" if self.category == "shield" else f"{self.category.title()} armor"


class EquipmentEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str = Field(min_length=1, max_length=100)  # An Item key
    quantity: int = Field(default=1, ge=1)


class EquipmentOption(BaseModel):
    """A lettered starting equipment option of a class or background, e.g. {"option": "A", "items": [...], "gold": 15}."""
    model_config = ConfigDict(extra="forbid")

    option: str = Field(min_length=1, max_length=5)
    items: list[EquipmentEntry] = Field(default_factory=list)
    gold: int = Field(default=0, ge=0)
