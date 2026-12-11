from datetime import datetime, timezone
from typing import TYPE_CHECKING

from .Enums import Advancement
from .ModelBase import ModelBase

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .User import User

if TYPE_CHECKING:
    from .Background import Background
    from .CharacterAttack import CharacterAttack
    from .CharacterClassLevel import CharacterClassLevel
    from .CharacterFeat import CharacterFeat
    from .CharacterItem import CharacterItem
    from .CharacterResourceState import CharacterResourceState
    from .CharacterSelection import CharacterSelection
    from .CharacterSpell import CharacterSpell
    from .Species import Species


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Character(ModelBase):
    """A user's character. Only base values and player choices are stored; modifiers, proficiency bonus,
    saving throws, skill bonuses, etc. are always computed from the character's components."""

    __tablename__ = "character"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(255))

    species_id: Mapped[int | None] = mapped_column(ForeignKey("species.id", ondelete="SET NULL"))
    background_id: Mapped[int | None] = mapped_column(ForeignKey("background.id", ondelete="SET NULL"))
    alignment: Mapped[str | None] = mapped_column(String(50))

    # Base ability scores, before background, species, feat, etc. bonuses
    strength: Mapped[int] = mapped_column()
    dexterity: Mapped[int] = mapped_column()
    constitution: Mapped[int] = mapped_column()
    intelligence: Mapped[int] = mapped_column()
    wisdom: Mapped[int] = mapped_column()
    charisma: Mapped[int] = mapped_column()
    background_ability_bonuses: Mapped[dict] = mapped_column(JSONB, default=dict)  # e.g. {"strength": 2, "constitution": 1}

    experience: Mapped[int] = mapped_column(default=0)
    advancement: Mapped[Advancement] = mapped_column(default=Advancement.XP)
    current_hp: Mapped[int] = mapped_column(default=0)
    temp_hp: Mapped[int] = mapped_column(default=0)
    hit_dice_spent: Mapped[dict] = mapped_column(JSONB, default=dict)  # Die size (as a string) -> dice spent, e.g. {"12": 1}
    heroic_inspiration: Mapped[bool] = mapped_column(default=False)
    death_save_successes: Mapped[int] = mapped_column(default=0)
    death_save_failures: Mapped[int] = mapped_column(default=0)

    # Currency
    copper: Mapped[int] = mapped_column(default=0)
    silver: Mapped[int] = mapped_column(default=0)
    electrum: Mapped[int] = mapped_column(default=0)
    gold: Mapped[int] = mapped_column(default=0)
    platinum: Mapped[int] = mapped_column(default=0)

    # Physical details
    age: Mapped[str] = mapped_column(String(50), default="")
    height: Mapped[str] = mapped_column(String(50), default="")
    weight: Mapped[str] = mapped_column(String(50), default="")
    eyes: Mapped[str] = mapped_column(String(50), default="")
    skin: Mapped[str] = mapped_column(String(50), default="")
    hair: Mapped[str] = mapped_column(String(50), default="")

    # Free-text sheet sections
    personality_traits: Mapped[str] = mapped_column(Text, default="")
    ideals: Mapped[str] = mapped_column(Text, default="")
    bonds: Mapped[str] = mapped_column(Text, default="")
    flaws: Mapped[str] = mapped_column(Text, default="")
    appearance: Mapped[str] = mapped_column(Text, default="")
    backstory: Mapped[str] = mapped_column(Text, default="")
    allies_organizations: Mapped[str] = mapped_column(Text, default="")
    organization_name: Mapped[str] = mapped_column(Text, default="")
    organization_symbol: Mapped[str] = mapped_column(Text, default="")  # Image URL
    features_traits: Mapped[str] = mapped_column(Text, default="")
    additional_features: Mapped[str] = mapped_column(Text, default="")
    other_proficiencies: Mapped[str] = mapped_column(Text, default="")
    equipment: Mapped[str] = mapped_column(Text, default="")
    treasure: Mapped[str] = mapped_column(Text, default="")
    attacks_notes: Mapped[str] = mapped_column(Text, default="")

    # Sheet grid layout (react-grid-layout items). None = use the frontend's default layout.
    sheet_layout: Mapped[list | None] = mapped_column(JSONB)

    created_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    # Relationships
    user: Mapped[User] = relationship()
    species: Mapped["Species | None"] = relationship()
    background: Mapped["Background | None"] = relationship()
    class_levels: Mapped[list["CharacterClassLevel"]] = relationship(back_populates="character", cascade="all, delete-orphan")
    selections: Mapped[list["CharacterSelection"]] = relationship(back_populates="character", cascade="all, delete-orphan")
    feats: Mapped[list["CharacterFeat"]] = relationship(back_populates="character", cascade="all, delete-orphan")
    resource_states: Mapped[list["CharacterResourceState"]] = relationship(back_populates="character", cascade="all, delete-orphan")
    spells: Mapped[list["CharacterSpell"]] = relationship(back_populates="character", cascade="all, delete-orphan")
    attacks: Mapped[list["CharacterAttack"]] = relationship(
        back_populates="character", cascade="all, delete-orphan", order_by="CharacterAttack.position"
    )
    items: Mapped[list["CharacterItem"]] = relationship(
        back_populates="character", cascade="all, delete-orphan", order_by="CharacterItem.position"
    )

    @property
    def spent_hit_dice(self) -> dict[int, int]:
        """Returns hit_dice_spent keyed by integer die size, since JSONB keys are strings."""
        return {int(die): count for die, count in (self.hit_dice_spent or {}).items()}

    @spent_hit_dice.setter
    def spent_hit_dice(self, spent: dict[int, int]) -> None:
        self.hit_dice_spent = {str(die): count for die, count in spent.items() if count > 0}

    def __repr__(self) -> str:
        return f"Character(id={self.id}, name={self.name!r})"
