import json
import re
from pathlib import Path

from ..models.Background import Background
from ..models.CharacterClass import CharacterClass
from ..models.Enums import Ability, ChoiceType, FeatCategory, ItemCategory, Skill
from ..models.Feat import Feat
from ..models.Feature import Feature
from ..models.FeatureList import FeatureList
from ..models.Item import Item
from ..models.ModelBase import ModelBase
from ..models.Progression import Progression
from ..models.ProgressionChoice import ProgressionChoice
from ..models.Resource import Resource
from ..models.Species import Species
from ..models.Spell import Spell
from ..models.SpellList import SpellList
from ..models.Subclass import Subclass

from ..schemas.Effects import parse_effects
from ..schemas.Items import ArmorStats, EquipmentOption, WeaponStats

from pydantic import TypeAdapter, ValidationError
from sqlalchemy import Enum, inspect, select
from sqlalchemy.orm import Session

SRD_DIR = Path(__file__).resolve().parent.parent / "content" / "srd"

# Files to load, in dependency order (a file may only reference content loaded before it).
SRD_FILES: list[tuple[str, type[ModelBase]]] = [
    ("Resources.json", Resource),
    ("Spells.json", Spell),
    ("SpellLists.json", SpellList),
    ("Features.json", Feature),
    ("FeatureLists.json", FeatureList),
    ("Feats.json", Feat),
    ("Items.json", Item),
    ("CharacterClasses.json", CharacterClass),
    ("Species.json", Species),
    ("Backgrounds.json", Background),
    ("Subclasses.json", Subclass),
]

# Loaded after SRD_FILES by its own loader, since progressions have no key and own their choices.
PROGRESSIONS_FILE = "Progressions.json"

# JSON fields that reference another model by its key, mapped to the foreign key column and model they resolve to.
KEY_REFERENCES: dict[str, tuple[str, type[ModelBase]]] = {
    "class_key": ("class_id", CharacterClass),
    "subclass_key": ("subclass_id", Subclass),
    "species_key": ("species_id", Species),
    "feat_key": ("feat_id", Feat),
    "resource_key": ("resource_id", Resource),
    "spell_list_key": ("spell_list_id", SpellList),
    "feature_list_key": ("feature_list_id", FeatureList),
}

# JSON fields that list other models by key, mapped to the relationship and model they resolve to.
# The relationship is replaced with exactly the listed entries.
KEY_LIST_REFERENCES: dict[str, tuple[str, type[ModelBase]]] = {
    "spell_keys": ("spells", Spell),
    "feature_keys": ("features", Feature),
}

# JSON list columns whose items must be values of an enum.
ENUM_LISTS: dict[str, type] = {
    "skill_proficiencies": Skill,
    "saving_throws": Ability,
    "primary_abilities": Ability,
    "ability_options": Ability,
}

# JSON columns validated by a Pydantic model (see schemas/Items.py).
JSON_MODELS: dict[str, TypeAdapter] = {
    "weapon": TypeAdapter(WeaponStats),
    "armor": TypeAdapter(ArmorStats),
    "starting_equipment": TypeAdapter(list[EquipmentOption]),
    "equipment": TypeAdapter(list[EquipmentOption]),
}

# Names a Resource's max_formula may use (besides an integer and "<class_key>_level").
FORMULA_NAMES = {"proficiency_bonus", "level"} | {f"{ability.value}_modifier" for ability in Ability}
_CLASS_LEVEL_NAME = re.compile(r"^[a-z0-9_]+_level$")


def _read_entries(path: Path) -> list[dict]:
    """Reads a JSON file containing a list of entries. A missing or empty file is treated as having no entries."""

    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        return []

    entries = json.loads(text)
    if not isinstance(entries, list) or not all(isinstance(entry, dict) for entry in entries):
        raise ValueError(f"{path.name}: expected a list of objects.")
    return entries


def check_formula(formula: str) -> None:
    """Raises ValueError unless the formula is an integer or a name services/derived.py can evaluate."""

    if formula.lstrip("-").isdigit() or formula in FORMULA_NAMES or _CLASS_LEVEL_NAME.match(formula):
        return
    raise ValueError(f"'{formula}' is not a valid formula. Use an integer, {', '.join(sorted(FORMULA_NAMES))} or <class_key>_level.")


def _find_by_key(model: type[ModelBase], key: str, field: str, filename: str, db: Session) -> ModelBase:
    found = db.execute(select(model).where(model.key == key)).scalar_one_or_none()
    if found is None:
        raise ValueError(f"{filename}: '{field}' refers to {model.__name__} '{key}', which does not exist.")
    return found


def _entry_to_values(entry: dict, model: type[ModelBase], filename: str, db: Session) -> tuple[dict, dict]:
    """Converts a JSON entry into column values and relationship values for the model: resolves key references,
    converts enum values and validates effects."""

    mapper = inspect(model)
    columns = mapper.columns
    values = {}
    relationships = {}

    for field, value in entry.items():
        if field in KEY_REFERENCES:
            column_name, referenced_model = KEY_REFERENCES[field]
            if column_name not in columns:
                raise ValueError(f"{filename}: '{field}' is not valid for {model.__name__}.")
            values[column_name] = None if value is None else _find_by_key(referenced_model, value, field, filename, db).id
        elif field in KEY_LIST_REFERENCES:
            attribute, referenced_model = KEY_LIST_REFERENCES[field]
            if attribute not in mapper.relationships:
                raise ValueError(f"{filename}: '{field}' is not valid for {model.__name__}.")
            relationships[attribute] = [_find_by_key(referenced_model, key, field, filename, db) for key in value]
        elif field == "effects" and field in columns:
            try:
                values[field] = [effect.model_dump(mode="json") for effect in parse_effects(value)]
            except ValidationError as error:
                raise ValueError(f"{filename}: invalid effects in '{entry.get('key', entry)}': {error}")
        elif field in ENUM_LISTS and field in columns:
            enum_class = ENUM_LISTS[field]
            invalid = [item for item in value if item not in {member.value for member in enum_class}]
            if invalid:
                raise ValueError(f"{filename}: invalid {enum_class.__name__} values in '{field}': {', '.join(map(str, invalid))}.")
            values[field] = value
        elif field in JSON_MODELS and field in columns:
            try:
                values[field] = None if value is None else JSON_MODELS[field].dump_python(JSON_MODELS[field].validate_python(value), mode="json")
            except ValidationError as error:
                raise ValueError(f"{filename}: invalid '{field}' in '{entry.get('key', entry)}': {error}")
            if isinstance(value, list):  # Starting equipment: its items must exist
                for option in values[field]:
                    for item in option["items"]:
                        _find_by_key(Item, item["key"], field, filename, db)
        elif field in columns and field != "id":
            column_type = columns[field].type
            if value is not None and isinstance(column_type, Enum):
                try:
                    value = column_type.enum_class(value)
                except ValueError:
                    raise ValueError(f"{filename}: '{value}' is not a valid value for '{field}'.")
            if field == "max_formula" and value is not None:
                try:
                    check_formula(value)
                except ValueError as error:
                    raise ValueError(f"{filename}: {error}")
            values[field] = value
        else:
            raise ValueError(f"{filename}: unknown field '{field}' for {model.__name__}.")

    return values, relationships


def _check_item(item: Item, filename: str) -> None:
    """Checks that weapons have weapon stats, and that armor and shields have armor stats of the matching
    category."""

    label = f"{filename}: item '{item.key}'"
    if item.category == ItemCategory.WEAPON and item.weapon is None:
        raise ValueError(f"{label} is a weapon but has no 'weapon' stats.")
    if item.category in (ItemCategory.ARMOR, ItemCategory.SHIELD):
        if item.armor is None:
            raise ValueError(f"{label} needs 'armor' stats.")
        if (item.armor["category"] == "shield") != (item.category == ItemCategory.SHIELD):
            raise ValueError(f"{label}: a shield's armor category must be 'shield', and only a shield's.")


def _apply(instance: ModelBase, values: dict, relationships: dict) -> None:
    for field, value in {**values, **relationships}.items():
        setattr(instance, field, value)


def _check_choice_options(choice: ProgressionChoice, filename: str) -> None:
    """Checks that a choice has the source of options its type needs, and that fixed options are valid."""

    label = f"{filename}: choice '{choice.selector_key}'"
    if choice.choice_type == ChoiceType.SPELL:
        if choice.spell_list_id is None:
            raise ValueError(f"{label} needs a spell_list_key.")
        if choice.options is not None and not all(isinstance(level, int) and 0 <= level <= 9 for level in choice.options):
            raise ValueError(f"{label}: a spell choice's options must be spell levels (0-9).")
    if choice.choice_type == ChoiceType.FEATURE and choice.feature_list_id is None:
        raise ValueError(f"{label} needs a feature_list_key.")

    valid = {
        ChoiceType.SKILL: {skill.value for skill in Skill},
        ChoiceType.EXPERTISE: {skill.value for skill in Skill},
        ChoiceType.ABILITY: {ability.value for ability in Ability},
        ChoiceType.FEAT: {category.value for category in FeatCategory},
    }.get(choice.choice_type)
    if valid is not None:
        if not choice.options:
            raise ValueError(f"{label} needs options.")
        invalid = set(choice.options) - valid
        if invalid:
            raise ValueError(f"{label} has invalid options: {', '.join(sorted(invalid))}.")


def _upsert_choices(owner: Progression | Feat, choices: list[dict], filename: str, db: Session) -> None:
    """Creates or updates the choices of a Progression or Feat, matched on selector_key."""

    existing_choices = {choice.selector_key: choice for choice in owner.choices}
    for choice_entry in choices:
        if "selector_key" not in choice_entry:
            raise ValueError(f"{filename}: choice is missing 'selector_key': {choice_entry}")
        choice_values, choice_relationships = _entry_to_values(choice_entry, ProgressionChoice, filename, db)
        choice = existing_choices.get(choice_entry["selector_key"])
        if choice is None:
            choice = ProgressionChoice()
            owner.choices.append(choice)
        _apply(choice, choice_values, choice_relationships)
        _check_choice_options(choice, filename)


def _load_progressions(db: Session) -> None:
    """Loads Progressions.json. Each entry is matched on its owner (class_key, subclass_key or species_key) and
    level, and each of its choices on selector_key. Like the other files, nothing is deleted."""

    for entry in _read_entries(SRD_DIR / PROGRESSIONS_FILE):
        entry = dict(entry)
        choices = entry.pop("choices", [])
        owners = [field for field in ("class_key", "subclass_key", "species_key") if entry.get(field) is not None]
        if len(owners) != 1 or "level" not in entry:
            raise ValueError(f"{PROGRESSIONS_FILE}: each entry needs a level and exactly one of class_key, subclass_key or species_key: {entry}")

        values, relationships = _entry_to_values(entry, Progression, PROGRESSIONS_FILE, db)
        owner_column = KEY_REFERENCES[owners[0]][0]
        progression = db.execute(select(Progression).where(
            getattr(Progression, owner_column) == values[owner_column],
            Progression.level == values["level"],
        )).scalar_one_or_none()
        if progression is None:
            progression = Progression()
            db.add(progression)
        _apply(progression, values, relationships)

        _upsert_choices(progression, choices, PROGRESSIONS_FILE, db)
        db.flush()


def load_srd_content(db: Session) -> None:
    """Parses the JSON files in content/srd/ and ensures their entries are present in the database.

    Entries are matched on `key`: missing entries are created, and existing entries are updated to
    match the file, so the JSON files are the source of truth for SRD content. Nothing is deleted.
    Changes are committed together, so a bad entry leaves the database untouched.
    """

    try:
        for filename, model in SRD_FILES:
            for entry in _read_entries(SRD_DIR / filename):
                if "key" not in entry:
                    raise ValueError(f"{filename}: entry is missing 'key': {entry}")

                entry = dict(entry)
                choices = entry.pop("choices", None) if model is Feat else None  # Feats own choices, like progressions
                values, relationships = _entry_to_values(entry, model, filename, db)
                existing = db.execute(select(model).where(model.key == entry["key"])).scalar_one_or_none()

                if existing is None:
                    existing = model()
                    db.add(existing)
                _apply(existing, values, relationships)
                if model is Item:
                    _check_item(existing, filename)
                if choices:
                    _upsert_choices(existing, choices, filename, db)

                db.flush()  # Later entries and files can reference this one by key
        _load_progressions(db)
        db.commit()
    except Exception:
        db.rollback()
        raise
