"""Compatibility exports. New code should import from logic modules."""
from .logic.constants import (
    MAPS, SMALL_MAPS, MEDIUM_MAPS, LARGE_MAPS, DIFFICULTIES, STARTER_GEAR, EVIDENCE_GEAR, OPTIONAL_GEAR, OBJECTIVE_GEAR, GHOSTS, MAP_PREFIX, TROPHY_PREFIX, GEAR_PREFIX, GOAL_NAME, COIN, SOUL, PROGRESSIVE_DIFFICULTY, DIFFICULTY_UNLOCKS, SHOP_PREFIX, SHOP_CATEGORY, RNG_CATEGORIES, MAX_SOUL_STOCK, MAX_MULTIWORLD_STOCK, MULTIWORLD_PREFIX, MAP_GOAL, SOUL_GOAL
)
from .logic.maps import eligible_maps, choose_maps, enabled_maps
from .logic.victory import required_maps, goal_trophies
from .logic.requirements import randomized_gear, perfect_victory_gear, victory_requirements
from .logic.equipment import choose_starting_gear, rng_reward_allowed, ensure_logical_gear_start
from .logic.media import (
    HOUSES, RADIO_MAPS, ROCKING_MAPS, FIRE_SOURCE_MAPS, TOY_MAPS, MEDIA_TOOLS, LEGACY_MEDIA, MEDIA_CATALOG, media, media_candidates, media_location_name, media_locations, choose_media,
)
