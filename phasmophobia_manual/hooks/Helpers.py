from typing import Optional, Any
from BaseClasses import MultiWorld
from ..logic.constants import (
    MAP_PREFIX, TROPHY_PREFIX, GEAR_PREFIX, STARTER_GEAR, DIFFICULTIES,
    SOUL, PROGRESSIVE_DIFFICULTY, SHOP_CATEGORY, MAP_GOAL, SOUL_GOAL, MAPS,
)
from ..logic.maps import enabled_maps


# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the category, False to disable it, or None to use the default behavior
def before_is_category_enabled(multiworld: MultiWorld, player: int, category_name: str) -> Optional[bool]:
    return None

# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the item, False to disable it, or None to use the default behavior
def before_is_item_enabled(multiworld: MultiWorld, player: int, item: dict[str, Any]) -> Optional[bool]:
    world = multiworld.worlds[player]
    options = world.options
    name = item["name"]
    mode = options.victory_goal.value
    if name.startswith(MAP_PREFIX):
        return name[len(MAP_PREFIX):] in enabled_maps(world)
    if name.startswith(TROPHY_PREFIX):
        return mode == MAP_GOAL and name[len(TROPHY_PREFIX):] in enabled_maps(world)
    if name == SOUL:
        return mode == SOUL_GOAL
    if name == PROGRESSIVE_DIFFICULTY:
        return bool(options.progressive_difficulty.value)
    if name.startswith(GEAR_PREFIX):
        mode = options.equipment_randomization.value
        return mode == 2 or (mode == 1 and name[len(GEAR_PREFIX):] not in STARTER_GEAR)
    return None

# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the location, False to disable it, or None to use the default behavior
def before_is_location_enabled(multiworld: MultiWorld, player: int, location: dict[str, Any]) -> Optional[bool]:
    world = multiworld.worlds[player]
    options = world.options
    region = location.get("region")
    if region in MAPS and region not in enabled_maps(world):
        return False
    categories = location.get("category", [])
    mode = options.victory_goal.value
    if "Media" in categories:
        return bool(options.media_checks.value) and location["name"] in world.phasmo_media_rolls
    if "Victory Contracts" in categories:
        return mode == MAP_GOAL and DIFFICULTIES[options.victory_difficulty.value] + " Wins" in categories
    if SHOP_CATEGORY in categories:
        return any(entry["location"] == location["name"] for entry in world.phasmo_shop_stock)
    return None

# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the event, False to disable it, or None to use the default behavior
def before_is_event_enabled(multiworld: MultiWorld, player: int, event:  dict[str, Any]) -> Optional[bool]:
    return None
