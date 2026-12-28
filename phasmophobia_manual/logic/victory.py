"""Victory targets and inventory-based progress."""
from .constants import TROPHY_PREFIX, MAP_GOAL, SOUL_GOAL, SOUL, PROGRESSIVE_DIFFICULTY, DIFFICULTY_UNLOCKS, DIFFICULTIES
from .maps import enabled_maps

def required_maps(world):
    return min(world.options.maps_required.value, len(enabled_maps(world)))

def goal_trophies(world):
    return tuple(TROPHY_PREFIX + m for m in enabled_maps(world)), required_maps(world)

def goal_progress(slot, counts):
    target = int(slot.get("phasmo_goal_target", 0))
    if slot.get("victory_goal") == SOUL_GOAL:
        return counts.get(SOUL, 0), target
    if slot.get("victory_goal") == MAP_GOAL:
        return sum(counts.get(TROPHY_PREFIX + m, 0) > 0 for m in slot.get("phasmo_map_pool", [])), target
    return 0, 0

def unlocked_difficulty(slot, counts):
    return DIFFICULTIES[min(DIFFICULTY_UNLOCKS, counts.get(PROGRESSIVE_DIFFICULTY, 0))] if slot.get("progressive_difficulty") else None
