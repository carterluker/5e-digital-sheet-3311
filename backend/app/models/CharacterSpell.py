from typing import TYPE_CHECKING

from .ModelBase import ModelBase

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from .Character import Character
    from .Spell import Spell


class CharacterSpell(ModelBase):
    """A Spell a Character knows, and whether it is prepared. Cantrips are level 0 spells."""
    __tablename__ = "character_spell"

    character_id: Mapped[int] = mapped_column(ForeignKey("character.id", ondelete="CASCADE"), primary_key=True)
    spell_id: Mapped[int] = mapped_column(ForeignKey("spell.id", ondelete="CASCADE"), primary_key=True)
    prepared: Mapped[bool] = mapped_column(default=False)

    # Relationships
    character: Mapped["Character"] = relationship(back_populates="spells")
    spell: Mapped["Spell"] = relationship()

    def __repr__(self) -> str:
        return f"CharacterSpell(character_id={self.character_id}, spell_id={self.spell_id}, prepared={self.prepared})"
