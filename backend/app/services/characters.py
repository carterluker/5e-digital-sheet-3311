from fastapi import Depends, HTTPException, status

from ..db.db import get_db

from ..models.Background import Background
from ..models.Character import Character
from ..models.CharacterClass import CharacterClass
from ..models.CharacterClassLevel import CharacterClassLevel
from ..models.CharacterFeat import CharacterFeat
from ..models.Enums import Ability, FeatSource
from ..models.Species import Species
from ..models.Subclass import Subclass
from ..models.User import User

from ..schemas.Characters import NewCharacter

from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session


def _database_unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="The backend database is unavailable."
    )


def _invalid(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)


def get_user_characters(user: User, db: Session = Depends(get_db)) -> list[Character]:
    """Retrieves every Character owned by the given user, ordered by name."""

    try:
        return list(db.execute(
            select(Character).where(Character.user_id == user.id).order_by(Character.name)
        ).scalars().all())
    except OperationalError:
        # Database is down or timed out: 503
        raise _database_unavailable()


def create_character(user: User, new_character: NewCharacter, db: Session = Depends(get_db)) -> Character:
    """Creates a level 1 Character owned by the given user.

    Point buy and bonus shapes are already validated by NewCharacter; this checks everything that
    depends on content in the database. Invalid references or choices raise a 422.
    """

    try:
        species = db.get(Species, new_character.species_id)
        if species is None:
            raise _invalid("The selected species does not exist.")

        character_class = db.get(CharacterClass, new_character.class_id)
        if character_class is None:
            raise _invalid("The selected class does not exist.")

        background = db.get(Background, new_character.background_id)
        if background is None:
            raise _invalid("The selected background does not exist.")

        if new_character.subclass_id is not None:
            subclass = db.get(Subclass, new_character.subclass_id)
            if subclass is None or subclass.class_id != character_class.id:
                raise _invalid("The selected subclass does not belong to the selected class.")
            if character_class.subclass_level > 1:
                raise _invalid(f"{character_class.name} chooses a subclass at level {character_class.subclass_level}.")

        bonuses = {ability.value: bonus for ability, bonus in new_character.background_ability_bonuses.items()}
        if not set(bonuses) <= set(background.ability_options):
            raise _invalid(f"{background.name} can only increase {', '.join(background.ability_options)}.")

        scores = {ability.value: score for ability, score in new_character.ability_scores.items()}

        # Max HP at level 1: the class's hit die plus the Constitution modifier. Stored as current HP.
        constitution = scores[Ability.CONSTITUTION.value] + bonuses.get(Ability.CONSTITUTION.value, 0)
        starting_hp = max(1, character_class.hit_die + (constitution - 10) // 2)

        character = Character(
            user_id=user.id,
            name=new_character.name,
            alignment=new_character.alignment,
            species_id=species.id,
            background_id=background.id,
            background_ability_bonuses=bonuses,
            current_hp=starting_hp,
            **scores,
        )
        character.class_levels.append(CharacterClassLevel(
            class_id=character_class.id,
            subclass_id=new_character.subclass_id,
            levels=1,
        ))
        if background.feat_id is not None:
            character.feats.append(CharacterFeat(feat_id=background.feat_id, source=FeatSource.BACKGROUND, level_taken=1))

        db.add(character)
        db.commit()
        db.refresh(character)
        return character
    except OperationalError:
        db.rollback()
        raise _database_unavailable()
