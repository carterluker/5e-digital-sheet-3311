from typing import TYPE_CHECKING

from .ModelBase import ModelBase

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

if TYPE_CHECKING:
    from .Character import Character
    from .Item import Item


class CharacterItem(ModelBase):
    """An item in a Character's inventory. Equipped armor, shields and weapons are used to compute AC and attacks."""
    __tablename__ = "character_item"
    __table_args__ = (
        CheckConstraint("quantity >= 1", name="ck_character_item_quantity"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    character_id: Mapped[int] = mapped_column(ForeignKey("character.id", ondelete="CASCADE"), index=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("item.id"))
    position: Mapped[int] = mapped_column(default=0)
    quantity: Mapped[int] = mapped_column(default=1)
    equipped: Mapped[bool] = mapped_column(default=False)
    attuned: Mapped[bool] = mapped_column(default=False)
    notes: Mapped[str] = mapped_column(String(255), default="")

    # Relationships
    character: Mapped["Character"] = relationship(back_populates="items")
    item: Mapped["Item"] = relationship()

    def __repr__(self) -> str:
        return f"CharacterItem(character_id={self.character_id}, item_id={self.item_id}, quantity={self.quantity})"
