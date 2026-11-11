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
| `CharacterClasses.json` | [CharacterClass](../models/CharacterClass.py) | `hit_die` (6, 8, 10 or 12) | `primary_abilities` and `saving_throws` (`[]`), `spellcasting_ability` (`null`), `caster_type` (`"none"`), `prepares_spells` (`false`), `subclass_level` (`3`), `multiclass_prerequisites` (`{}`), `starting_equipment` (`[]`) |
| `Species.json` | [Species](../models/Species.py) | `size` | `speed` (`30`), `creature_type` (`"Humanoid"`) |
| `Backgrounds.json` | [Background](../models/Background.py) | none | `ability_options` (3 abilities), `feat_key`, `skill_proficiencies`, `tool_proficiency`, `equipment` |
| `Subclasses.json` | [Subclass](../models/Subclass.py) | `class_key` | none |

## References between content

A field ending in `_key` is resolved to the referenced row's id when the file loads. The referenced entry must already be in the database, so it has to come from an earlier file or an earlier entry in the same file.

| JSON field | Becomes column | Looks up |
|---|---|---|
| `class_key` | `class_id` | `CharacterClass` |
| `feat_key` | `feat_id` | `Feat` |

To support a new reference, for example `spell_list_key` → `spell_list_id`, add one line to `KEY_REFERENCES` in [services/content.py](../services/content.py).

> **Note:** `Feat` is not loaded from a file yet. A `feat_key` in `Backgrounds.json` fails unless that feat already exists in the database.

## Adding a new content file

Use this for a model that has a `key` (it inherits `ContentMixin`), such as `Feat`, `Spell`, `SpellList`, `Feature` or `Resource`.

1. Create `content/srd/<Name>.json` containing a JSON list. An empty file is allowed.
2. Register it in `SRD_FILES` in [services/content.py](../services/content.py). **Order matters:** put it after every file it references and before every file that references it. For example, `Feats.json` must come before `Backgrounds.json`.
3. Add any new `*_key` fields to `KEY_REFERENCES`.

**Not supported yet:** `Progression`, `ProgressionChoice`, `ProgressionFeature`, `SpellListEntry` and `FeatureListEntry`. These have no `key` and link several tables together, so they need custom loading code.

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
