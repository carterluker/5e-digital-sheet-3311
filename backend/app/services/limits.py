"""Rules limits on what the player edits on the sheet.

Autosave merges several edits into one PATCH, and a rejected PATCH loses all of them. So amounts above what the
character has (HP above max, more slots used than it has, ...) are lowered to the maximum instead of rejected.
Only problems the sheet's own controls never produce, such as a spell that isn't on the character's lists, are
errors. These functions are pure so they can be tested without a database; services/sheet.py applies them.
"""

from ..schemas.Sheet import SheetItem, SheetSpell, SpellAccess, MAX_ATTUNED


def clamp(value: int, maximum: int) -> int:
    return max(0, min(value, maximum))


def clamp_hit_dice_spent(spent: dict[int, int], totals: dict[int, int]) -> dict[int, int]:
    """Spent hit dice by die size, each at most the character's dice of that size (0 for sizes it no longer has)."""
    return {die: clamp(count, totals.get(die, 0)) for die, count in spent.items()}


def check_spells(spells: list[SheetSpell], spell_levels: dict[int, int], access: SpellAccess) -> str | None:
    """Returns why the list of known spells breaks the rules, or None. `spell_levels` maps spell id -> level."""

    allowed = set(access.spell_ids)
    if any(spell.spell_id not in allowed for spell in spells):
        return "One or more spells are not on your class spell lists."
    if any(spell_levels[spell.spell_id] > access.max_level for spell in spells if spell_levels[spell.spell_id] > 0):
        return f"You can't know spells above level {access.max_level}."

    cantrips = sum(1 for spell in spells if spell_levels[spell.spell_id] == 0)
    if access.cantrips_max is not None and cantrips > access.cantrips_max:
        return f"You can know at most {access.cantrips_max} cantrips."

    prepared = sum(1 for spell in spells if spell.prepared and spell_levels[spell.spell_id] > 0)
    if access.prepared_max is not None and prepared > access.prepared_max:
        return f"You can prepare at most {access.prepared_max} spells."
    return None


def check_items(items: list[SheetItem], categories: dict[int, str], requires_attunement: dict[int, bool]) -> str | None:
    """Returns why the inventory breaks the rules, or None. `categories` maps item id -> ItemCategory value."""

    equipped = [categories[item.item_id] for item in items if item.equipped]
    for category, name in (("armor", "suit of armor"), ("shield", "shield")):
        if equipped.count(category) > 1:
            return f"Only one {name} can be equipped."
    if any(item.attuned and not requires_attunement[item.item_id] for item in items):
        return "Only items that require attunement can be attuned."
    if sum(1 for item in items if item.attuned) > MAX_ATTUNED:
        return f"You can be attuned to at most {MAX_ATTUNED} items."
    return None
