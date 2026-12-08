from .ContentMixin import ContentMixin
from .Enums import ItemCategory
from .ModelBase import ModelBase

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column


class Item(ContentMixin, ModelBase):
    """A piece of equipment, such as "Longsword", "Chain Mail" or "Explorer's Pack".

    Weapons have `weapon` stats and armor and shields have `armor` stats; both formats are in schemas/Items.py.
    `effects` (see schemas/Effects.py) apply while the item is equipped, or attuned if it requires attunement.
    """
    __tablename__ = "item"

    category: Mapped[ItemCategory] = mapped_column()
    weight: Mapped[float] = mapped_column(default=0)  # Pounds
    cost_cp: Mapped[int] = mapped_column(default=0)   # Cost in copper pieces
    weapon: Mapped[dict | None] = mapped_column(JSONB)
    armor: Mapped[dict | None] = mapped_column(JSONB)
    requires_attunement: Mapped[bool] = mapped_column(default=False)
    effects: Mapped[list] = mapped_column(JSONB, default=list)
