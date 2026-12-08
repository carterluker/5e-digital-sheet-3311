"""Short and long rests (SRD 5.2).

Short rest: spend hit dice to heal (the player rolls them and sends the total; each die adds the Constitution
modifier), and recover resources that recharge on a short rest, such as Pact Magic slots.
Long rest: HP back to max, temporary HP and death saves cleared, every spent hit die regained, and every resource
and spell slot recovered.
"""

from ..errors import RuleError
from ..models.Character import Character
from ..models.Enums import Ability, Recharge
from ..schemas.Choices import RestRequest

from sqlalchemy.orm import Session

from .derived import get_computed_stats


class RestError(RuleError):
    """The rest can't be taken as asked. The message is shown to the player."""


def check_hit_dice(dice: dict[int, int], spent: dict[int, int], totals: dict[int, int]) -> None:
    """Raises RestError unless the character has enough unspent dice of each size."""

    for die, count in dice.items():
        available = totals.get(die, 0) - spent.get(die, 0)
        if count > available:
            raise RestError(f"You have {max(0, available)} unspent d{die} hit dice.")


def short_rest_healing(dice: dict[int, int], rolled_total: int | None, constitution_modifier: int) -> int:
    """HP regained from spending hit dice: the rolled total plus the Constitution modifier for each die, and never
    negative. The total must be possible for the dice spent."""

    count = sum(dice.values())
    if count == 0:
        return 0
    if rolled_total is None:
        raise RestError("Enter the total you rolled on your hit dice.")
    highest = sum(die * n for die, n in dice.items())
    if not count <= rolled_total <= highest:
        raise RestError(f"A roll of those dice totals between {count} and {highest}.")
    return max(0, rolled_total + constitution_modifier * count)


def take_rest(character: Character, request: RestRequest, db: Session) -> None:
    stats = get_computed_stats(character, db)
    if request.type == "long":
        character.current_hp = stats.max_hp
        character.temp_hp = 0
        character.spent_hit_dice = {}
        character.death_save_successes = 0
        character.death_save_failures = 0
        for state in character.resource_states:
            state.used = 0
    else:
        dice = {die: count for die, count in request.hit_dice.items() if count > 0}
        spent = character.spent_hit_dice
        check_hit_dice(dice, spent, stats.hit_dice)
        healing = short_rest_healing(dice, request.rolled_total, stats.abilities[Ability.CONSTITUTION.value].modifier)

        character.current_hp = min(stats.max_hp, character.current_hp + healing)
        character.spent_hit_dice = {die: spent.get(die, 0) + dice.get(die, 0) for die in spent | dice}
        for state in character.resource_states:
            if state.resource.recharge == Recharge.SHORT_REST:
                state.used = 0
    db.commit()
