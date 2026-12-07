# Adding Content

Rules content, such as classes, species and backgrounds, is stored as data and not as code. JSON files in `content/srd/` are the source of truth. The backend loads them into the database every time it starts.

The loader is `load_srd_content()` in [services/content.py](../services/content.py).

## How loading works

- **At startup.** All files are loaded in one transaction. A bad entry rolls everything back and stops the server, and the error names the file and the field.
- **Matched by `key`.** A new key creates a row. An existing key updates that row to match the file.
- **Never deletes.** Removing an entry from a file leaves its row in the database. Renaming a key creates a new row next to the old one.
- **Omitted fields:** a new row gets the column's default. On an existing row the field is left unchanged.

## Adding entries to an existing file

1. Add an object to the file's JSON list:

   ```json
   {
       "key": "elf",
       "name": "Elf",
       "description": "…",
       "source": "SRD 5.2",
       "size": "Medium",
       "speed": 30
   }
   ```

2. Restart the backend.

**Rules for fields**

| Rule | Detail |
|---|---|
| Field names | Must match the model's column names exactly. Unknown fields are rejected, so typos fail loudly. |
| `key` | Required and unique across the table. Use `snake_case`, up to 100 characters. Never change it once characters reference it. |
| `id` | Never set it. The database assigns it. |
| Enums | Use the lowercase value from [models/Enums.py](../models/Enums.py), for example `"intelligence"`, `"full"` or `"evocation"`. |
| JSONB columns | Write plain JSON arrays or objects, for example `"saving_throws": ["strength", "constitution"]`. |
| References | Write the other entry's key, never its id, for example `"class_key": "wizard"`. See below. |
| `source` | Write `"SRD 5.2"` for SRD content, or a book or homebrew name for anything else. |

## Loaded content types

Every content model shares `key`, `name`, `description` and `source` ([ContentMixin](../models/ContentMixin.py)). The table below lists only each model's own fields.

| File | Model | Required fields | Optional fields (default) |
|---|---|---|---|
| `Resources.json` | [Resource](../models/Resource.py) | none | `recharge` (`"long_rest"`), `max_formula` (`null`, see [Resource maximums](#resource-maximums)) |
| `Spells.json` | [Spell](../models/Spell.py) | `level` (0 = cantrip), `school`, `casting_time`, `range`, `duration` | `ritual`, `area`, `components`, `concentration`, `attack_type`, `save_ability`, `damage`, `higher_levels`, `scaling` |
| `SpellLists.json` | [SpellList](../models/SpellList.py) | none | `spell_keys` (`[]`) |
| `Features.json` | [Feature](../models/Feature.py) | none | `effects` (`[]`), `resource_key` (a resource the feature uses, which the character then has) |
| `FeatureLists.json` | [FeatureList](../models/FeatureList.py) | none | `feature_keys` (`[]`) |
| `Feats.json` | [Feat](../models/Feat.py) | `category` | `prerequisites` (`{}`), `repeatable` (`false`), `effects` (`[]`) |
| `CharacterClasses.json` | [CharacterClass](../models/CharacterClass.py) | `hit_die` (6, 8, 10 or 12) | `primary_abilities` and `saving_throws` (`[]`), `spellcasting_ability` (`null`), `caster_type` (`"none"`), `prepares_spells` (`false`), `spell_list_key`, `subclass_level` (`3`), `multiclass_prerequisites` (`{}`), `starting_equipment` (`[]`) |
| `Species.json` | [Species](../models/Species.py) | `size` | `speed` (`30`), `creature_type` (`"Humanoid"`) |
| `Backgrounds.json` | [Background](../models/Background.py) | none | `ability_options` (3 abilities), `feat_key`, `skill_proficiencies`, `tool_proficiency`, `equipment` |
| `Subclasses.json` | [Subclass](../models/Subclass.py) | `class_key` | none |
| `Progressions.json` | [Progression](../models/Progression.py) | see [Progressions](#progressions) | |

Lists of abilities or skills (`saving_throws`, `primary_abilities`, `ability_options`, `skill_proficiencies`) must use values from [Enums.py](../models/Enums.py); anything else stops loading.

## References between content

A field ending in `_key` is resolved to the referenced row's id when the file loads. The referenced entry must already be in the database, so it has to come from an earlier file or an earlier entry in the same file.

| JSON field | Becomes column | Looks up |
|---|---|---|
| `class_key` | `class_id` | `CharacterClass` |
| `subclass_key` | `subclass_id` | `Subclass` |
| `species_key` | `species_id` | `Species` |
| `feat_key` | `feat_id` | `Feat` |
| `resource_key` | `resource_id` | `Resource` |
| `spell_list_key` | `spell_list_id` | `SpellList` |
| `feature_list_key` | `feature_list_id` | `FeatureList` |

A field ending in `_keys` lists several entries and replaces the whole relationship:

| JSON field | Sets | Looks up |
|---|---|---|
| `spell_keys` | `SpellList.spells` | `Spell` |
| `feature_keys` | `FeatureList.features`, `Progression.features` | `Feature` |

To support a new reference, add one line to `KEY_REFERENCES` (or `KEY_LIST_REFERENCES`) in [services/content.py](../services/content.py).

## Adding a new content file

Use this for a model that has a `key` (it inherits `ContentMixin`).

1. Create `content/srd/<Name>.json` containing a JSON list. An empty file is allowed.
2. Register it in `SRD_FILES` in [services/content.py](../services/content.py). **Order matters:** put it after every file it references and before every file that references it. For example, `Feats.json` must come before `Backgrounds.json`.
3. Add any new `*_key` fields to `KEY_REFERENCES`.

## Progressions

`Progressions.json` says what a class, subclass or species grants at each level. It loads last, after every other file. Each entry has:

- **Owner and level:** exactly one of `class_key`, `subclass_key` or `species_key`, and a `level` (1-20). An entry is matched on its owner and level.
- `effects`: automatic grants (see [Effects](#effects)).
- `feature_keys`: features granted at this level. Their effects apply too.
- `allow_improvement`, `grants_subclass` (`false`).
- `choices`: what the player picks at this level. A choice is matched on its `selector_key`:

  | Field | Notes |
  |---|---|
  | `selector_key` | Required, stable identifier, e.g. `"barbarian_skills"` |
  | `choice_type` | `skill`, `expertise`, `ability`, `spell` or `feature` |
  | `label` | Shown to the player |
  | `count`, `replace_count` | Defaults `1` and `0` |
  | `options` | Required for `skill`, `expertise` (skill values) and `ability` (ability values) |
  | `spell_list_key` / `feature_list_key` | Required for `spell` / `feature` |

Species progressions apply up to the character's total level; class and subclass progressions up to the levels taken in that class.

> **Limitation:** a class's level 1 proficiencies (armor, weapons) apply whether it is the starting class or a multiclass. Saving throws already come only from the starting class.

## Effects

`effects` on progressions, features and feats is a list of objects; `type` picks the kind. They are validated when loading ([schemas/Effects.py](../schemas/Effects.py)), and [services/derived.py](../services/derived.py) turns them into the sheet's computed values.

| type | Fields | Example |
|---|---|---|
| `proficiency` | `category` (`saving_throw`, `skill`, `armor`, `weapon`, `tool`, `language`), `value` | `{"type": "proficiency", "category": "armor", "value": "Shields"}` |
| `expertise` | `skill` | Scholar |
| `ability_bonus` | `ability`, `amount`, `max` (default 20) | Ability Score Improvement |
| `speed_bonus` | `amount` | Fast Movement |
| `hp_per_level` | `amount` | Tough |
| `armor_class` | `base`, `abilities`, `shield_allowed` | `{"type": "armor_class", "base": 10, "abilities": ["dexterity", "constitution"]}` |
| `resource` | `resource_key`, `max` (omit to use the resource's `max_formula`) | Rage: `max` 2 at level 1, 3 at level 3. The highest level wins. |
| `sense` | `name`, `range` | Darkvision 60 |
| `resistance` | `damage_type` | Draconic ancestry |

A player's choices become effects too: a skill choice grants `proficiency`, an expertise choice `expertise`, an ability choice `ability_bonus` +1, and a feature choice that feature's effects.

## Resource maximums

A resource's maximum comes from a `resource` effect's `max`, or else from its `max_formula`: an integer, `proficiency_bonus`, `level`, `<ability>_modifier` or `<class_key>_level`, with a minimum of 1. Anything else stops loading.

## Exposing content through the API

Content in the database is not visible to the frontend until it has an endpoint. Currently classes, subclasses, species, backgrounds, feats and spells have one. To add another type:

1. Add a `<Model>Schema(ContentSchema)` in [schemas/CharacterModels.py](../schemas/CharacterModels.py).
2. Add a `get_<models>(db)` function in [services/character_models.py](../services/character_models.py) that uses `_list_models()`.
3. Add a `GET /api/model/<name>/` endpoint in [main.py](../main.py) under "Character Component Models", with `response_model=list[<Model>Schema]` and the `get_current_user` dependency.

## Changing a model's columns

`create_all` creates missing tables but never alters existing ones. After adding or changing a column, reset the development database:

```sh
docker compose down -v   # deletes the Postgres volume
docker compose up -d
```

The content files reload on the next startup. User accounts and characters are lost.
