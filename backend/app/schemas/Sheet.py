from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..models.Enums import Advancement

MAX_LAYOUT_ITEMS = 100
MAX_ATTACKS = 20
MAX_SPELLS = 500
MAX_ITEMS = 200
MAX_ATTUNED = 3

ShortText = Annotated[str, Field(max_length=50)]
LongText = Annotated[str, Field(max_length=20_000)]
Count = Annotated[int, Field(ge=0, le=10_000_000)]
DeathSaves = Annotated[int, Field(ge=0, le=3)]
SpellLevel = Annotated[int, Field(ge=1, le=9)]
DieSize = Annotated[int, Field(ge=4, le=12)]
ResourceKey = Annotated[str, Field(min_length=1, max_length=100)]


# --- Shared pieces ---

class LayoutItem(BaseModel):
    """One react-grid-layout item: which panel (i), its position (x, y) and its size (w, h), in grid units."""
    model_config = ConfigDict(extra="ignore")  # RGL adds its own keys (moved, static, ...); they aren't stored

    i: str = Field(min_length=1, max_length=50)
    x: int = Field(ge=0, le=1000)
    y: int = Field(ge=0, le=1000)
    w: int = Field(ge=1, le=1000)
    h: int = Field(ge=1, le=1000)


class SheetSpell(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    spell_id: int
    prepared: bool = False


class SheetAttack(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    name: str = Field(default="", max_length=100)
    attack_bonus: str = Field(default="", max_length=50)
    damage: str = Field(default="", max_length=100)


class SheetItem(BaseModel):
    """One inventory row (a CharacterItem)."""
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    item_id: int
    quantity: int = Field(default=1, ge=1, le=100_000)
    equipped: bool = False
    attuned: bool = False
    notes: str = Field(default="", max_length=255)


class CharacterFields(BaseModel):
    """Every Character column the user can edit on the sheet."""
    model_config = ConfigDict(from_attributes=True)

    name: str = Field(max_length=255)
    alignment: str | None = Field(default=None, max_length=50)
    experience: Count = 0
    advancement: Advancement = Advancement.XP
    current_hp: Count = 0
    temp_hp: Count = 0
    heroic_inspiration: bool = False
    death_save_successes: DeathSaves = 0
    death_save_failures: DeathSaves = 0

    copper: Count = 0
    silver: Count = 0
    electrum: Count = 0
    gold: Count = 0
    platinum: Count = 0

    age: ShortText = ""
    height: ShortText = ""
    weight: ShortText = ""
    eyes: ShortText = ""
    skin: ShortText = ""
    hair: ShortText = ""

    personality_traits: LongText = ""
    ideals: LongText = ""
    bonds: LongText = ""
    flaws: LongText = ""
    appearance: LongText = ""
    backstory: LongText = ""
    allies_organizations: LongText = ""
    organization_name: LongText = ""
    organization_symbol: LongText = ""
    features_traits: LongText = ""
    additional_features: LongText = ""
    other_proficiencies: LongText = ""
    equipment: LongText = ""
    treasure: LongText = ""
    attacks_notes: LongText = ""


# --- GET response ---

class SheetClassLevel(BaseModel):
    class_name: str
    subclass_name: str | None
    levels: int


class AbilityStats(BaseModel):
    score: int
    modifier: int
    save: int
    save_proficient: bool


class SkillStats(BaseModel):
    ability: str
    bonus: int
    proficient: bool
    expertise: bool


class SpellcastingStats(BaseModel):
    class_name: str
    ability: str
    save_dc: int
    attack_bonus: int


class PactSlots(BaseModel):
    level: int
    count: int


class ResourceStats(BaseModel):
    key: str
    name: str
    max: int
    used: int
    recharge: str


class SenseStats(BaseModel):
    name: str
    range: int


class SpellAccess(BaseModel):
    """Which spells the character can know and how many. A max of None means the content sets no limit."""
    spell_ids: list[int]          # Spells on the character's class spell lists or chosen in SPELL choices
    max_level: int                # Highest spell level the character has slots for (0 = cantrips only)
    cantrips_max: int | None
    prepared_max: int | None


class WeaponAttack(BaseModel):
    """An attack computed from an equipped weapon."""
    name: str
    ability: str
    attack_bonus: int
    damage: str               # e.g. "1d8 + 3 slashing"
    proficient: bool
    properties: list[str]
    range: str | None         # e.g. "80/320 ft."


class ComputedStats(BaseModel):
    """Values computed from the character's components by services/derived.py. Read-only on the sheet."""

    level: int
    proficiency_bonus: int
    abilities: dict[str, AbilityStats]   # Ability value -> stats
    skills: dict[str, SkillStats]        # Skill value -> stats
    passive_perception: int
    initiative: int
    speed: int
    armor_class: int
    armor_untrained: bool                # Wearing armor or a shield without the matching proficiency
    stealth_disadvantage: bool
    max_hp: int
    hit_dice: dict[int, int]             # Die size -> number of hit dice
    spellcasting: list[SpellcastingStats]
    spell_slots: dict[int, int]          # Spell level (1-9) -> slots
    pact_slots: PactSlots | None
    spell_access: SpellAccess
    attacks: list[WeaponAttack]
    carried_weight: float
    carrying_capacity: int
    resources: list[ResourceStats]
    proficiencies: dict[str, list[str]]  # "armor", "weapon", "tool", "language" -> names
    senses: list[SenseStats]
    resistances: list[str]


class CharacterSheet(BaseModel):
    """Everything the character sheet page shows. `fields` are editable; the rest of the top level is display-only,
    except layout, spells, attacks and spell_slots_used, which are edited through SheetPatch."""

    id: int
    fields: CharacterFields
    computed: ComputedStats

    player_name: str
    species: str | None
    background: str | None
    class_levels: list[SheetClassLevel]

    layout: list[LayoutItem] | None
    spells: list[SheetSpell]
    attacks: list[SheetAttack]
    items: list[SheetItem]
    spell_slots_used: dict[int, int]  # Spell level -> slots expended
    pact_slots_used: int
    hit_dice_spent: dict[int, int]    # Die size -> dice spent


# --- PATCH body ---

class CharacterFieldsPatch(CharacterFields):
    """Same fields as CharacterFields, all optional. Only the fields sent are changed."""
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, max_length=255)

    @field_validator("name")
    @classmethod
    def _strip_name(cls, name: str | None) -> str | None:
        # Only runs when name is sent, so a sent null is rejected and an omitted name is left alone.
        name = (name or "").strip()
        if not name:
            raise ValueError("Name is required.")
        return name

    @field_validator("alignment")
    @classmethod
    def _strip_alignment(cls, alignment: str | None) -> str | None:
        return (alignment or "").strip() or None


class SheetPatch(BaseModel):
    """Body of the sheet autosave endpoint. Every section is optional; only sections that are sent are changed.

    - fields: only the given columns are changed.
    - layout: replaces the layout. An explicit null clears it (the sheet goes back to the default layout).
    - spells, attacks: replace the character's whole list.
    - items: replaces the character's whole inventory.
    - spell_slots_used, pact_slots_used, resources_used, hit_dice_spent: set the amounts used for the given keys.

    Amounts above what the character has (HP above max, more slots than it has, ...) are lowered to the maximum
    rather than rejected, so the rest of the patch is still saved (see services/limits.py).
    """
    model_config = ConfigDict(extra="forbid")

    fields: CharacterFieldsPatch | None = None
    layout: list[LayoutItem] | None = Field(default=None, max_length=MAX_LAYOUT_ITEMS)
    spells: list[SheetSpell] | None = Field(default=None, max_length=MAX_SPELLS)
    attacks: list[SheetAttack] | None = Field(default=None, max_length=MAX_ATTACKS)
    items: list[SheetItem] | None = Field(default=None, max_length=MAX_ITEMS)
    spell_slots_used: dict[SpellLevel, Count] | None = None
    pact_slots_used: Count | None = None
    resources_used: dict[ResourceKey, Count] | None = Field(default=None, max_length=100)
    hit_dice_spent: dict[DieSize, Count] | None = None
