from fastapi import HTTPException, status

from ..errors import RuleError
from ..models.Character import Character
from ..models.CharacterAttack import CharacterAttack
from ..models.CharacterItem import CharacterItem
from ..models.CharacterResourceState import CharacterResourceState
from ..models.CharacterSpell import CharacterSpell
from ..models.Item import Item
from ..models.Resource import Resource
from ..models.Spell import Spell
from ..models.User import User

from ..schemas.Sheet import (
    CharacterFields, CharacterSheet, ComputedStats, SheetAttack, SheetClassLevel, SheetItem, SheetPatch, SheetSpell,
)

from sqlalchemy import select
from sqlalchemy.orm import Session

from .derived import get_computed_stats
from .limits import check_items, check_spells, clamp, clamp_hit_dice_spent

SPELL_SLOT_KEY = "spell_slot_{level}"  # Resource keys seeded from content/srd/Resources.json
PACT_SLOT_KEY = "pact_slot"


def _resources_by_key(keys: set[str], db: Session) -> dict[str, Resource]:
    return {resource.key: resource for resource in db.execute(select(Resource).where(Resource.key.in_(keys))).scalars()}


def _slot_keys() -> dict[int, str]:
    """Spell level (1-9) -> its spell slot Resource key."""
    return {level: SPELL_SLOT_KEY.format(level=level) for level in range(1, 10)}


def _states_by_key(character: Character) -> dict[str, CharacterResourceState]:
    return {state.resource.key: state for state in character.resource_states}


def get_owned_character(character_id: int, user: User, db: Session) -> Character:
    """Returns the Character with the given id if the user owns it. Otherwise raises a 404, so other users'
    characters are indistinguishable from missing ones."""

    character = db.get(Character, character_id)
    if character is None or character.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found.")
    return character


def get_sheet(character: Character, db: Session) -> CharacterSheet:
    """Builds everything the character sheet page needs to display the given character."""

    used = {key: state.used for key, state in _states_by_key(character).items()}
    return CharacterSheet(
        id=character.id,
        fields=CharacterFields.model_validate(character),
        computed=get_computed_stats(character, db),
        player_name=character.user.username,
        species=character.species.name if character.species else None,
        background=character.background.name if character.background else None,
        class_levels=[
            SheetClassLevel(
                class_name=class_level.character_class.name,
                subclass_name=class_level.subclass.name if class_level.subclass else None,
                levels=class_level.levels,
            )
            for class_level in character.class_levels
        ],
        layout=character.sheet_layout,
        spells=[SheetSpell.model_validate(spell) for spell in character.spells],
        attacks=[SheetAttack.model_validate(attack) for attack in character.attacks],
        items=[SheetItem.model_validate(item) for item in character.items],
        spell_slots_used={level: used.get(key, 0) for level, key in _slot_keys().items()},
        pact_slots_used=used.get(PACT_SLOT_KEY, 0),
        hit_dice_spent=character.spent_hit_dice,
    )


def apply_limits(character: Character, stats: ComputedStats) -> None:
    """Lowers amounts the character can't have to the maximum: current HP, spent hit dice, used spell slots,
    pact slots and resource uses. See services/limits.py."""

    character.current_hp = clamp(character.current_hp, stats.max_hp)
    character.spent_hit_dice = clamp_hit_dice_spent(character.spent_hit_dice, stats.hit_dice)

    maxima = {key: stats.spell_slots[level] for level, key in _slot_keys().items()}
    maxima[PACT_SLOT_KEY] = stats.pact_slots.count if stats.pact_slots else 0
    maxima.update({resource.key: resource.max for resource in stats.resources})
    for key, state in _states_by_key(character).items():
        state.used = clamp(state.used, maxima.get(key, 0))


def _replace_spells(character: Character, spells: list[SheetSpell], db: Session) -> dict[int, int]:
    """Replaces the known spells and returns spell id -> level for the limit checks."""

    spell_ids = {spell.spell_id for spell in spells}
    if len(spell_ids) != len(spells):
        raise RuleError("A spell can only be listed once.")
    levels = dict(db.execute(select(Spell.id, Spell.level).where(Spell.id.in_(spell_ids))).all())
    if set(levels) != spell_ids:
        raise RuleError("One or more of the selected spells do not exist.")
    character.spells = [CharacterSpell(spell_id=spell.spell_id, prepared=spell.prepared) for spell in spells]
    return levels


def _replace_items(character: Character, items: list[SheetItem], db: Session) -> None:
    item_ids = {item.item_id for item in items}
    found = {item.id: item for item in db.execute(select(Item).where(Item.id.in_(item_ids))).scalars()}
    if set(found) != item_ids:
        raise RuleError("One or more of the items do not exist.")
    problem = check_items(
        items,
        {item_id: item.category.value for item_id, item in found.items()},
        {item_id: item.requires_attunement for item_id, item in found.items()},
    )
    if problem:
        raise RuleError(problem)
    character.items = [
        CharacterItem(position=position, **item.model_dump())
        for position, item in enumerate(items)
    ]


def apply_sheet_patch(character: Character, patch: SheetPatch, db: Session) -> None:
    """Applies an autosave patch to the character. Only the sections present in the patch are changed, and
    every change is committed together. See SheetPatch for what each section does."""

    sent = patch.model_fields_set

    # --- Character columns ---
    if patch.fields is not None:
        for field, value in patch.fields.model_dump(exclude_unset=True).items():
            setattr(character, field, value)

    # --- Layout (an explicit null resets to the default layout) ---
    if "layout" in sent:
        character.sheet_layout = None if patch.layout is None else [item.model_dump() for item in patch.layout]

    # --- Spells (replaces the whole list) ---
    spell_levels = None
    if patch.spells is not None:
        spell_levels = _replace_spells(character, patch.spells, db)

    # --- Attacks (replaces the whole list) ---
    if patch.attacks is not None:
        character.attacks = [
            CharacterAttack(position=position, **attack.model_dump())
            for position, attack in enumerate(patch.attacks)
        ]

    # --- Inventory (replaces the whole list) ---
    if patch.items is not None:
        _replace_items(character, patch.items, db)

    # --- Hit dice spent, by die size ---
    if patch.hit_dice_spent:
        character.spent_hit_dice = character.spent_hit_dice | patch.hit_dice_spent

    # --- Spell slots, pact slots and resources used ---
    used: dict[str, int] = {}
    if patch.spell_slots_used:
        used.update({_slot_keys()[level]: count for level, count in patch.spell_slots_used.items()})
    if patch.pact_slots_used is not None:
        used[PACT_SLOT_KEY] = patch.pact_slots_used
    if patch.resources_used:
        used.update(patch.resources_used)
    if used:
        resources = _resources_by_key(set(used), db)
        missing = set(used) - set(resources)
        if missing:
            raise RuleError(f"Unknown resource: {', '.join(sorted(missing))}.")
        states = _states_by_key(character)
        for key, count in used.items():
            if key in states:
                states[key].used = count
            else:
                character.resource_states.append(CharacterResourceState(resource=resources[key], used=count))

    # --- Rules limits (only when the patch touches a limited value) ---
    limited = (patch.fields is not None and "current_hp" in patch.fields.model_fields_set) or bool(
        {"spells", "items", "hit_dice_spent", "spell_slots_used", "pact_slots_used", "resources_used"} & sent
    )
    if limited:
        db.flush()
        stats = get_computed_stats(character, db)
        if patch.resources_used:
            granted = {resource.key for resource in stats.resources}
            missing = set(patch.resources_used) - granted
            if missing:
                raise RuleError(f"The character doesn't have: {', '.join(sorted(missing))}.")
        if spell_levels is not None:
            problem = check_spells(patch.spells, spell_levels, stats.spell_access)
            if problem:
                raise RuleError(problem)
        apply_limits(character, stats)

    db.commit()
