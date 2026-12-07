from typing import TYPE_CHECKING

from .ModelBase import ModelBase

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from .Character import Character


class CharacterAttack(ModelBase):
    """A free-text row in a Character's Attacks & Spellcasting table. There is no weapon model to reference yet."""
    __tablename__ = "character_attack"

    id: Mapped[int] = mapped_column(primary_key=True)
    character_id: Mapped[int] = mapped_column(ForeignKey("character.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column()  # Row order on the sheet
    name: Mapped[str] = mapped_column(String(100), default="")
    attack_bonus: Mapped[str] = mapped_column(String(50), default="")
    damage: Mapped[str] = mapped_column(String(100), default="")

    # Relationships
    character: Mapped["Character"] = relationship(back_populates="attacks")

    def __repr__(self) -> str:
        return f"CharacterAttack(character_id={self.character_id}, position={self.position}, name={self.name!r})"
