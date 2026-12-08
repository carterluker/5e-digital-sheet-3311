from typing import TYPE_CHECKING

from .ContentMixin import ContentMixin
from .Enums import Ability, CasterType
from .ModelBase import ModelBase

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from .CharacterClass import CharacterClass
    from .Progression import Progression
    from .SpellList import SpellList


class Subclass(ContentMixin, ModelBase):
    """A subclass that provides features in addition to those of its parent CharacterClass. (BG3: ClassDescriptions with ParentUUID)"""
    __tablename__ = "subclass"

    class_id: Mapped[int] = mapped_column(ForeignKey("character_class.id", ondelete="CASCADE"), index=True)

    # Set for subclasses that add spellcasting to a class without it, such as Eldritch Knight (third caster).
    caster_type: Mapped[CasterType | None] = mapped_column()
    spellcasting_ability: Mapped[Ability | None] = mapped_column()
    spell_list_id: Mapped[int | None] = mapped_column(ForeignKey("spell_list.id", ondelete="SET NULL"))

    # Relationships
    character_class: Mapped["CharacterClass"] = relationship(back_populates="subclasses")
    spell_list: Mapped["SpellList | None"] = relationship()
    progressions: Mapped[list["Progression"]] = relationship(
        back_populates="subclass", cascade="all, delete-orphan", order_by="Progression.level"
    )
