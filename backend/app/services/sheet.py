from fastapi import HTTPException, status

from ..models.Character import Character
from ..models.CharacterAttack import CharacterAttack
from ..models.CharacterResourceState import CharacterResourceState
from ..models.CharacterSpell import CharacterSpell
from ..models.Resource import Resource
from ..models.Spell import Spell
from ..models.User import User

from ..schemas.Sheet import CharacterFields, CharacterSheet, SheetAttack, SheetClassLevel, SheetPatch, SheetSpell

from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from .derived import get_computed_stats

SPELL_SLOT_KEY = "spell_slot_{level}"  # Resource keys seeded from content/srd/Resources.json


def _database_unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="The backend database is unavailable."
    )


def _invalid(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)


def _spell_slot_resources(db: Session) -> dict[int, Resource]:
    """Maps spell level (1-9) to its spell slot Resource."""

    keys = {SPELL_SLOT_KEY.format(level=level): level for level in range(1, 10)}
    resources = db.execute(select(Resource).where(Resource.key.in_(keys))).scalars().all()
    return {keys[resource.key]: resource for resource in resources}


def get_owned_character(character_id: int, user: User, db: Session) -> Character:
    """Returns the Character with the given id if the user owns it. Otherwise raises a 404, so other users'
    characters are indistinguishable from missing ones."""

    try:
        character = db.get(Character, character_id)
    except OperationalError:
        raise _database_unavailable()

    if character is None or character.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Character not found.")
    return character


def get_sheet(character: Character, db: Session) -> CharacterSheet:
    """Builds everything the character sheet page needs to display the given character."""

    try:
        slot_levels = {resource.id: level for level, resource in _spell_slot_resources(db).items()}
        slots_used = {level: 0 for level in range(1, 10)}
        for state in character.resource_states:
            if state.resource_id in slot_levels:
                slots_used[slot_levels[state.resource_id]] = state.used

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
            spell_slots_used=slots_used,
        )
    except OperationalError:
        raise _database_unavailable()


def apply_sheet_patch(character: Character, patch: SheetPatch, db: Session) -> None:
    """Applies an autosave patch to the character. Only the sections present in the patch are changed, and
    every change is committed together. See SheetPatch for what each section does."""

    sent = patch.model_fields_set

    try:
        # --- Character columns ---
        if patch.fields is not None:
            for field, value in patch.fields.model_dump(exclude_unset=True).items():
                setattr(character, field, value)

        # --- Layout (an explicit null resets to the default layout) ---
        if "layout" in sent:
            character.sheet_layout = None if patch.layout is None else [item.model_dump() for item in patch.layout]

        # --- Spells (replaces the whole list) ---
        if patch.spells is not None:
            spell_ids = {spell.spell_id for spell in patch.spells}
            if len(spell_ids) != len(patch.spells):
                raise _invalid("A spell can only be listed once.")
            found = set(db.execute(select(Spell.id).where(Spell.id.in_(spell_ids))).scalars().all())
            if found != spell_ids:
                raise _invalid("One or more of the selected spells do not exist.")
            character.spells = [CharacterSpell(spell_id=spell.spell_id, prepared=spell.prepared) for spell in patch.spells]

        # --- Attacks (replaces the whole list) ---
        if patch.attacks is not None:
            character.attacks = [
                CharacterAttack(position=position, **attack.model_dump())
                for position, attack in enumerate(patch.attacks)
            ]

        # --- Spell slots expended ---
        if patch.spell_slots_used:
            resources = _spell_slot_resources(db)
            states = {state.resource_id: state for state in character.resource_states}
            for level, used in patch.spell_slots_used.items():
                resource = resources.get(level)
                if resource is None:
                    raise _invalid(f"Spell slot level {level} is not available.")
                if resource.id in states:
                    states[resource.id].used = used
                else:
                    character.resource_states.append(CharacterResourceState(resource_id=resource.id, used=used))

        db.commit()
    except OperationalError:
        db.rollback()
        raise _database_unavailable()
    except HTTPException:
        db.rollback()
        raise
