from fastapi import Depends

from ..db.db import get_db
from ..errors import RuleError

from ..models.Background import Background
from ..models.Character import Character
from ..models.CharacterClass import CharacterClass
from ..models.CharacterClassLevel import CharacterClassLevel
from ..models.CharacterFeat import CharacterFeat
from ..models.CharacterItem import CharacterItem
from ..models.Enums import FeatSource, ItemCategory
from ..models.Item import Item
from ..models.Progression import Progression
from ..models.Species import Species
from ..models.Subclass import Subclass
from ..models.User import User

from ..schemas.Characters import NewCharacter
from ..schemas.Effects import ProficiencyEffect

from sqlalchemy import select
from sqlalchemy.orm import Session

from .choices import (
    ChoiceContext, ResolvedChoice, feat_choices, picked_feats, progression_at, progression_choices,
    store_selections, validate_selections,
)
from .derived import get_computed_stats
from .effects import progression_effects


def get_user_characters(user: User, db: Session = Depends(get_db)) -> list[Character]:
    """Retrieves every Character owned by the given user, ordered by name."""

    return list(db.execute(select(Character).where(Character.user_id == user.id).order_by(Character.name)).scalars().all())


def _resolve_creation_content(class_id: int, species_id: int, background_id: int, subclass_id: int | None,
                              db: Session) -> tuple[CharacterClass, Species, Background, Subclass | None]:
    """Looks up the content a new character is built from. Missing or mismatched content raises a 422."""

    species = db.get(Species, species_id)
    if species is None:
        raise RuleError("The selected species does not exist.")

    character_class = db.get(CharacterClass, class_id)
    if character_class is None:
        raise RuleError("The selected class does not exist.")

    background = db.get(Background, background_id)
    if background is None:
        raise RuleError("The selected background does not exist.")

    subclass = None
    if subclass_id is not None:
        subclass = db.get(Subclass, subclass_id)
        if subclass is None or subclass.class_id != character_class.id:
            raise RuleError("The selected subclass does not belong to the selected class.")
        if character_class.subclass_level > 1:
            raise RuleError(f"{character_class.name} chooses a subclass at level {character_class.subclass_level}.")
    return character_class, species, background, subclass


def creation_choices(character_class: CharacterClass, species: Species, background: Background,
                     subclass: Subclass | None, scores: dict[str, int], db: Session, feat_keys: list[str] = (),
                     selections: dict[int, list[str]] | None = None) -> tuple[list[ResolvedChoice], ChoiceContext]:
    """Returns the level 1 choices for a new character and the context they were resolved in. The choices come
    from its class, subclass and species at level 1, its background's origin feat, and the feats in `feat_keys`.
    With `selections`, the feats picked in its FEAT choices are added too."""

    context = ChoiceContext(
        level=1,
        scores=scores,
        taken_feats={background.feat.key} if background.feat else set(),
        proficient_skills=fixed_skill_proficiencies(character_class, species, background, db),
    )
    choices = progression_choices(
        progression_at(Progression.class_id, character_class.id, 1, db), f"{character_class.name} 1", context, db,
    )
    if subclass is not None:
        choices += progression_choices(progression_at(Progression.subclass_id, subclass.id, 1, db), subclass.name, context, db)
    choices += progression_choices(
        progression_at(Progression.species_id, species.id, 1, db), species.name, context, db,
        feat_source=FeatSource.SPECIES,
    )
    choices += feat_choices(([background.feat.key] if background.feat else []) + list(feat_keys), context, db)
    if selections is not None:
        choices += feat_choices(picked_feats(choices, selections), context, db)
    return choices, context


def get_creation_choices(class_id: int, species_id: int, background_id: int, subclass_id: int | None,
                         feat_keys: list[str], db: Session) -> list[ResolvedChoice]:
    content = _resolve_creation_content(class_id, species_id, background_id, subclass_id, db)
    return creation_choices(*content, {}, db, feat_keys)[0]


def fixed_skill_proficiencies(character_class: CharacterClass, species: Species, background: Background,
                              db: Session) -> set[str]:
    """Returns the skills a new character is proficient in without choosing them, from its background and from
    its class or species at level 1."""

    skills = set(background.skill_proficiencies)
    for column, owner_id in ((Progression.class_id, character_class.id), (Progression.species_id, species.id)):
        progression = progression_at(column, owner_id, 1, db)
        if progression is not None:
            skills |= {
                effect.value for _, effect in progression_effects(progression)
                if isinstance(effect, ProficiencyEffect) and effect.category == "skill"
            }
    return skills


def _add_starting_equipment(character: Character, options: list, letter: str | None, label: str, db: Session) -> None:
    """Adds the items and gold of the chosen starting equipment option (e.g. "A"). None adds nothing."""

    if letter is None:
        return
    option = next((option for option in options if option["option"] == letter), None)
    if option is None:
        raise RuleError(f"{label} has no starting equipment option {letter}.")

    owned = {character_item.item.key: character_item for character_item in character.items}
    for entry in option["items"]:
        item = db.execute(select(Item).where(Item.key == entry["key"])).scalar_one()
        if item.key in owned:
            owned[item.key].quantity += entry["quantity"]
            continue
        character_item = CharacterItem(
            item=item,
            quantity=entry["quantity"],
            position=len(character.items),
            equipped=item.category in (ItemCategory.ARMOR, ItemCategory.SHIELD),
        )
        character.items.append(character_item)
        owned[item.key] = character_item
    character.gold = (character.gold or 0) + option["gold"]


def create_character(user: User, new_character: NewCharacter, db: Session = Depends(get_db)) -> Character:
    """Creates a level 1 Character owned by the given user.

    Point buy and bonus shapes are already validated by NewCharacter; this checks everything that
    depends on content in the database, including the level 1 choices. Invalid references or choices raise a 422.
    """

    character_class, species, background, subclass = _resolve_creation_content(
        new_character.class_id, new_character.species_id, new_character.background_id, new_character.subclass_id, db,
    )

    bonuses = {ability.value: bonus for ability, bonus in new_character.background_ability_bonuses.items()}
    if not set(bonuses) <= set(background.ability_options):
        raise RuleError(f"{background.name} can only increase {', '.join(background.ability_options)}.")

    scores = {ability.value: score for ability, score in new_character.ability_scores.items()}
    final_scores = {ability: score + bonuses.get(ability, 0) for ability, score in scores.items()}

    # A feat picked in a FEAT choice brings its own choices.
    choices, context = creation_choices(
        character_class, species, background, subclass, final_scores, db, selections=new_character.selections,
    )
    validated = validate_selections(choices, new_character.selections, context.proficient_skills)

    character = Character(
        user=user,
        name=new_character.name,
        alignment=new_character.alignment,
        advancement=new_character.advancement,
        species=species,
        background=background,
        background_ability_bonuses=bonuses,
        **scores,
    )
    character.class_levels.append(CharacterClassLevel(character_class=character_class, subclass=subclass, levels=1))
    if background.feat is not None:
        character.feats.append(CharacterFeat(feat=background.feat, source=FeatSource.BACKGROUND, level_taken=1))
    store_selections(character, choices, validated, 1, db)

    _add_starting_equipment(character, character_class.starting_equipment, new_character.class_equipment, character_class.name, db)
    _add_starting_equipment(character, background.equipment, new_character.background_equipment, background.name, db)

    db.add(character)
    db.flush()
    character.current_hp = get_computed_stats(character, db).max_hp  # Starts at full HP
    db.commit()
    db.refresh(character)
    return character
