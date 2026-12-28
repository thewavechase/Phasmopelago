"""Seed map pool planning and tracker restoration."""
from .constants import MAPS, SMALL_MAPS, MEDIUM_MAPS, LARGE_MAPS

def eligible_maps(options):
    return tuple(m for m in MAPS
                 if (options.restricted_maps.value or not m.endswith(" Restricted"))
                 and (not options.exclude_large_maps.value or m not in LARGE_MAPS)
                 and (not options.exclude_medium_maps.value or m not in MEDIUM_MAPS))

def choose_maps(world, previous=None):
    """Choose starts first, then fill the pool; restore exact slot choices for UT."""
    options = world.options
    eligible = eligible_maps(options)
    pool_size = min(options.map_pool_size.value, len(eligible))
    start_count = min(options.starting_map_count.value, pool_size)
    mode = options.starting_map.value
    candidates = eligible if mode == 1 else tuple(m for m in SMALL_MAPS if m in eligible)
    forced = ("6 Tanglewood Drive",) if mode == 2 else ()
    previous = previous or {}
    saved_pool = tuple(previous.get("phasmo_map_pool", ()))
    saved_starts = tuple(previous.get("phasmo_starting_maps", ()))
    if (len(saved_pool) == len(set(saved_pool)) == pool_size
        and set(saved_pool) <= set(eligible)
        and len(saved_starts) == len(set(saved_starts)) == start_count
        and set(saved_starts) <= set(saved_pool) & set(candidates)
        and set(forced) <= set(saved_starts)):
        world.phasmo_map_pool = saved_pool
        world.phasmo_starting_maps = saved_starts
        return
    starts = forced + tuple(world.random.sample([m for m in candidates if m not in forced], start_count - len(forced)))
    rest = world.random.sample([m for m in eligible if m not in starts], pool_size - start_count)
    world.phasmo_starting_maps = starts
    # Stable ordering for spoilers and tracker regeneration.
    world.phasmo_map_pool = tuple(m for m in MAPS if m in starts or m in rest)

def enabled_maps(world):
    return world.phasmo_map_pool
