from fastapi import Depends, FastAPI, Query, Request, Response, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .errors import RuleError
from .db.db import SessionLocal, create_tables, get_db

from .models.User import User
from .models.UserSession import UserSession

from .schemas.Characters import NewCharacter
from .schemas.Choices import ChoiceSchema, LevelUpOptions, LevelUpRequest, RestRequest
from .schemas.Sheet import CharacterSheet, ComputedStats, SheetPatch
from .schemas.Users import UserLogin, NewUser

from .schemas.CharacterModels import (
    BackgroundSchema, CharacterClassSchema, FeatSchema, ItemSchema, SpeciesSchema, SpellSchema, SubclassSchema,
)

from .services.character_models import (
    get_backgrounds, get_character_classes, get_feats, get_items, get_species, get_spells, get_subclasses,
)
from .services.characters import create_character, get_creation_choices, get_user_characters
from .services.leveling import level_up, level_up_options
from .services.rests import take_rest
from .services.content import load_srd_content
from .services.derived import get_computed_stats
from .services.sheet import apply_sheet_patch, get_owned_character, get_sheet
from .services.users import (
    login, logout, create_user, setup_default_user, delete_expired_sessions,
    get_current_session, get_current_user,
)

from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

app = FastAPI(title="5e Digital Character Sheet")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Errors ---
# Uncommitted changes need no rollback here: get_db closes the session, which rolls them back.

@app.exception_handler(OperationalError)
def database_unavailable_handler(request: Request, error: OperationalError):
    """The database is down or timed out."""
    return JSONResponse(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content={"detail": "The backend database is unavailable."})


@app.exception_handler(RuleError)
def rule_error_handler(request: Request, error: RuleError):
    return JSONResponse(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content={"detail": str(error)})

# --- App Startup ---

@app.on_event("startup")
def on_startup():
    create_tables()
    with SessionLocal() as db:
        setup_default_user(db)
        delete_expired_sessions(db)
        load_srd_content(db)

# --- Users and Login ---

@app.post("/api/user/create/", tags=["Users"])
def create_user_endpoint(new_user: NewUser, db: Session = Depends(get_db)):
    """Creates a new user using the provided credentials. Optionally logs the new user in by returning a session token."""

    user = create_user(new_user.username, new_user.password, db)
    response = {"username": user.username}
    if new_user.login_after:
        response["session_token"] = login(new_user.username, new_user.password, db)
    return response


@app.post("/api/user/login/", tags=["Users"])
def login_endpoint(user_login: UserLogin, db: Session = Depends(get_db)):
    """Given a username and password, validate the users credentials and return a session token."""
    
    return {"session_token": login(user_login.username, user_login.password, db)}


@app.get("/api/user/me/", tags=["Users"])
def me_endpoint(user: User = Depends(get_current_user)):
    """Returns the user that owns the session token given in the Authorization header."""

    return {"username": user.username}


@app.post("/api/user/logout/", status_code=status.HTTP_204_NO_CONTENT, tags=["Users"])
def logout_endpoint(user_session: UserSession = Depends(get_current_session), db: Session = Depends(get_db)):
    """Ends the session given in the Authorization header."""

    logout(user_session, db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)



# --- Characters ---

@app.get("/api/characters/", tags=["Characters"])
def list_characters_endpoint(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Returns a summary (id and name) of every character owned by the logged in user."""

    return [{"id": character.id, "name": character.name} for character in get_user_characters(user, db)]


@app.post("/api/characters/", status_code=status.HTTP_201_CREATED, tags=["Characters"])
def create_character_endpoint(new_character: NewCharacter, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Creates a level 1 character for the logged in user and returns its id and name."""

    character = create_character(user, new_character, db)
    return {"id": character.id, "name": character.name}


@app.get("/api/characters/creation-choices/", response_model=list[ChoiceSchema], tags=["Characters"])
def creation_choices_endpoint(
    class_id: int, species_id: int, background_id: int, subclass_id: int | None = None,
    feat_keys: list[str] = Query(default=[]),
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    """Returns the level 1 choices for a new character with the given class, species, background and subclass.
    `feat_keys` adds the choices of feats picked in feat choices (e.g. Skilled's skills)."""

    return [ChoiceSchema.model_validate(choice) for choice in get_creation_choices(class_id, species_id, background_id, subclass_id, feat_keys, db)]


@app.get("/api/characters/{character_id}/sheet/", response_model=CharacterSheet, tags=["Characters"])
def get_sheet_endpoint(character_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Returns everything the character sheet page shows for one of the logged in user's characters."""

    return get_sheet(get_owned_character(character_id, user, db), db)


@app.patch("/api/characters/{character_id}/sheet/", response_model=ComputedStats, tags=["Characters"])
def patch_sheet_endpoint(character_id: int, patch: SheetPatch, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Autosave: applies the sections present in the body to one of the logged in user's characters, and returns
    the computed values, which may have changed (e.g. AC after equipping armor)."""

    character = get_owned_character(character_id, user, db)
    apply_sheet_patch(character, patch, db)
    return get_computed_stats(character, db)


@app.post("/api/characters/{character_id}/rest/", response_model=CharacterSheet, tags=["Characters"])
def rest_endpoint(character_id: int, request: RestRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Takes a short or long rest and returns the updated sheet."""

    character = get_owned_character(character_id, user, db)
    take_rest(character, request, db)
    return get_sheet(character, db)


@app.get("/api/characters/{character_id}/level-up/", response_model=LevelUpOptions, tags=["Characters"])
def level_up_options_endpoint(character_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Returns whether the character can level up, and the classes, subclasses, feats and choices available."""

    return level_up_options(get_owned_character(character_id, user, db), db)


@app.post("/api/characters/{character_id}/level-up/", response_model=CharacterSheet, tags=["Characters"])
def level_up_endpoint(character_id: int, request: LevelUpRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Gains a level in the given class and returns the updated sheet."""

    character = get_owned_character(character_id, user, db)
    level_up(character, request, db)
    return get_sheet(character, db)

# --- Models ---

# --- Character Component Models ---
# Read-only lists of the rules content a character is built from. Login required, like the rest of the API.

@app.get("/api/model/class/", response_model=list[CharacterClassSchema], tags=["Model"])
def list_character_classes_endpoint(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Returns every character class."""

    return get_character_classes(db)


@app.get("/api/model/subclass/", response_model=list[SubclassSchema], tags=["Model"])
def list_subclasses_endpoint(class_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Returns every subclass of the character class with the given class_id."""

    return get_subclasses(class_id, db)


@app.get("/api/model/species/", response_model=list[SpeciesSchema], tags=["Model"])
def list_species_endpoint(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Returns every species."""

    return get_species(db)


@app.get("/api/model/background/", response_model=list[BackgroundSchema], tags=["Model"])
def list_backgrounds_endpoint(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Returns every background."""

    return get_backgrounds(db)


@app.get("/api/model/feat/", response_model=list[FeatSchema], tags=["Model"])
def list_feats_endpoint(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Returns every feat."""

    return get_feats(db)


@app.get("/api/model/item/", response_model=list[ItemSchema], tags=["Model"])
def list_items_endpoint(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Returns every item (weapons, armor, shields, gear and tools)."""

    return get_items(db)


@app.get("/api/model/spell/", response_model=list[SpellSchema], tags=["Model"])
def list_spells_endpoint(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Returns every spell, ordered by level then name."""

    return get_spells(db)
