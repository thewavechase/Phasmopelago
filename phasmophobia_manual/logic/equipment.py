"""Starting inventory and reliable progression safeguards."""
from .constants import GEAR_PREFIX, EVIDENCE_GEAR, OPTIONAL_GEAR
from .maps import enabled_maps
from .requirements import randomized_gear, requirement_names

def choose_starting_gear(world, previous=None):
    """Select starting gear before the shop so normal starting gear is not stocked."""
    options = world.options
    allowed = {GEAR_PREFIX + g for g in randomized_gear(options)}
    saved = (previous or {}).get("phasmo_starting_unlocks", [])
    starts = list(dict.fromkeys(n for n in saved if n in allowed))
    def take(gear, count):
        candidates = [GEAR_PREFIX + g for g in gear if GEAR_PREFIX + g in allowed]
        n = min(len(candidates), max(0, count - sum(g in starts for g in candidates)))
        starts.extend(world.random.sample([g for g in candidates if g not in starts], n))
    if options.equipment_randomization.value == 2:
        take(EVIDENCE_GEAR, 3)
    if options.equipment_randomization.value != 0:
        forced = ('Photo Camera', 'Sound Recorder') if options.start_with_media_equipment.value else ()
        for gear in forced:
            name = GEAR_PREFIX + gear
            if name not in starts:
                starts.append(name)
        take(tuple(g for g in OPTIONAL_GEAR if g not in forced), options.starting_optional_equipment.value)
    world.phasmo_planned_gear = tuple(starts)

def rng_reward_allowed(item):
    """Neither local nor foreign advancement/useful items may be RNG rewards."""
    return not item.advancement and not item.useful

def ensure_logical_gear_start(world, ordinary_locations):
    """Prove there is an early route through gear requirements.

    First plan to place all map keys (each newly opened map contributes at least
    two ordinary checks). Then place gated gear one at a time in reachable
    checks. If a tiny pool would run out of early checks before opening its
    remaining gear-gated checks, precollect the minimum needed by this greedy
    route. This is independent of purchases and avoids an all-objectives lock.
    """
    locked_maps = len(enabled_maps(world)) - len(world.phasmo_starting_maps)
    randomized = {GEAR_PREFIX + g for g in randomized_gear(world.options)}
    requirements = [
        requirement_names(loc.get("requires", "")) & randomized
        for loc in ordinary_locations
    ]
    planned = list(world.phasmo_planned_gear)
    have = set(planned)
    pending = set().union(*requirements) - have if requirements else set()
    used = locked_maps
    def reachable(inv):
        return sum(req <= inv for req in requirements)
    while pending:
        current = reachable(have)
        # Prefer an item unlocking standalone media/cursed checks before
        # one which only contributes toward all-objective bundles.
        gear = min(pending, key=lambda name: (-reachable(have | {name}), name))
        if current <= used:
            planned.append(gear)  # free a slot / expand access without spending
        else:
            used += 1             # hypothetically place it in an open check
        have.add(gear)
        pending.remove(gear)
    world.phasmo_planned_gear = tuple(planned)
