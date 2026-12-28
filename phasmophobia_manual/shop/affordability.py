"""Prove the whole shop budget is reachable and reserve safe solo routes."""
from ..logic.constants import COIN, MAP_PREFIX, GEAR_PREFIX, SHOP_PREFIX, SOUL_GOAL, DIFFICULTY_UNLOCKS, PROGRESSIVE_DIFFICULTY
from ..logic.maps import enabled_maps
from ..logic.requirements import randomized_gear, requirement_names

def reachable_coin_capacity(world, ordinary_locations, stock):
    """Prove a path to the complete shop budget before making any purchase.

    Place the non-shop map keys and individually useful gear in currently
    accessible ordinary locations. Ignore checks gated by shop unlocks or
    excluded by the player. Remaining reachable slots can hold countable
    coins; all other items can be placed after shopping. This establishes a
    solo route even before Archipelago's own restrictive fill/validation.
    """
    sold = {entry["item"] for entry in stock if not entry.get("randomized")}
    excluded = set(getattr(getattr(world.options, "exclude_locations", None), "value", ()))
    random_gear = {GEAR_PREFIX + g for g in randomized_gear(world.options)}
    have = {MAP_PREFIX + m for m in world.phasmo_starting_maps} | set(world.phasmo_planned_gear)
    free_maps = {MAP_PREFIX + m for m in enabled_maps(world)} - have - sold
    requirements = []
    all_gates = set()
    for loc in ordinary_locations:
        if loc["name"] in excluded:
            continue
        terms = requirement_names(loc.get("requires", ""))
        needed = {term for term in terms if term in random_gear or term.startswith(MAP_PREFIX)}
        if loc.get("region") in enabled_maps(world):
            needed.add(MAP_PREFIX + loc["region"])
        all_gates.update(needed & random_gear)
        if not needed & sold:
            requirements.append(needed)
    def reachable(inventory):
        return sum(req <= inventory for req in requirements)
    gates = set().union(*requirements) & random_gear if requirements else set()
    used = 0
    for pending in (free_maps, gates - have):
        while pending:
            if reachable(have) <= used:
                return 0
            item = min(pending, key=lambda n: (-reachable(have | {n}), n))
            pending.remove(item)
            if item not in have:
                used += 1
                have.add(item)
    # Reserve slots for *all* non-shop gate tools, even those whose checks
    # also need a sold tool. Otherwise a tight all-objective seed could
    # spend its entire reachable stock budget and have nowhere to place
    # the other tools needed to complete that objective bundle.
    remaining_gates = all_gates - have - sold
    return max(0, reachable(have) - used - len(remaining_gates))

def reserve_solo_shop_route(world, progitempool, fill_locations):
    """Reserve a randomized and *actually reachable* shop budget during AP fill.

    The stock proof establishes feasibility, but reverse restrictive fill can
    still get stuck: removing even one required coin can close every shop
    unlock, including maps needed for previously placed coins. Use AP's real
    state/rules after plando and early-item distribution to construct the
    already-proven local route instead. The remaining progression, useful and
    filler items still go through AP's normal fill. Ordinary multiworld is untouched; only explicitly all-local progression uses the same local route.
    No items or checks are added and no currency is granted for free.
    """
    from BaseClasses import LocationProgressType
    import logging

    multiworld = world.multiworld
    player = world.player
    budget = sum(offer["price"] for offer in world.phasmo_shop_stock)
    # A sparse ordinary-check pool containing all-gear Perfect Investigation
    # checks can also trap reverse fill even when the shop has no stock.
    sparse_perfect = (world.options.perfect_investigation_checks.value
                      and not world.options.optional_objective_checks.value
                      and not world.options.media_checks.value)
    if (not budget and not sparse_perfect) or getattr(multiworld, "groups", {}):
        return
    if multiworld.players != 1:
        # If the host has explicitly made every one of this player's
        # progression items local, native fill has the same bottleneck as
        # solo. Reserve the proven local route only in that case.
        local = getattr(world.options, "local_items", ())
        local = set(getattr(local, "value", local))
        own_progression = {i.name for i in progitempool if i.player == player}
        if not own_progression or not own_progression <= local:
            return
    if getattr(multiworld, "re_gen_passthrough", {}):
        return

    state = multiworld.state.copy()
    state.sweep_for_advancements()
    if state.count(COIN, player) >= budget and not sparse_perfect:
        return
    sold = {offer["item"] for offer in world.phasmo_shop_stock if not offer.get("randomized")}
    excluded = world.phasmo_excluded_ordinary
    available = [loc for loc in fill_locations if loc.player == player
                 and loc.name not in excluded and loc.progress_type != LocationProgressType.EXCLUDED
                 and not loc.name.startswith(SHOP_PREFIX)]
    ordinary_names = {loc.name for loc in available}
    gear_requirements = set()
    randomized = {GEAR_PREFIX + gear for gear in randomized_gear(world.options)}
    for data in world.location_table:
        if data["name"] not in ordinary_names:
            continue
        terms = requirement_names(data.get("requires", ""))
        if data.get("region") in enabled_maps(world):
            terms.add(MAP_PREFIX + data["region"])
        if not terms & sold:
            gear_requirements.update(terms & randomized)

    # Both lists have already been randomized by AP. Prefer a location
    # marked Priority when placing progression; never use an excluded check.
    # Use object identity: duplicate currency copies compare equal by name.
    remaining = [item for item in progitempool if item.player == player]
    plan = []
    def positions(item, inv):
        return [loc for loc in available if loc.can_fill(inv, item)]
    def reachable(inv):
        return sum(loc.can_reach(inv) for loc in available)
    def remember(item, loc):
        available.remove(loc)
        remaining[:] = [candidate for candidate in remaining if candidate is not item]
        plan.append((loc, item))
        state.collect(item, True)
        state.sweep_for_advancements()
    def place_unlocks(predicate):
        while True:
            choices = [(item, positions(item, state)) for item in remaining
                       if predicate(item) and not state.has(item.name, player)]
            if not choices:
                return True
            choices = [(item, locs) for item, locs in choices if locs]
            if not choices:
                return False
            # Prefer unlocking more checks, with seeded pool order as tie-break.
            def gain(row):
                trial = state.copy()
                trial.collect(row[0], True)
                trial.sweep_for_advancements()
                return reachable(trial)
            item, locs = max(choices, key=gain)
            loc = min(locs, key=lambda l: l.progress_type != LocationProgressType.PRIORITY)
            remember(item, loc)
    # Map keys create more check space, then only the gear useful before
    # shopping. Reserve the whole budget on checks proven reachable without
    # a purchase. The native fill will see those checks as normal locked
    # items and will be able to sweep them to access the shop.
    success = place_unlocks(lambda item: item.name.startswith(MAP_PREFIX))
    if success:
        success = place_unlocks(lambda item: item.name in gear_requirements)
    while success and state.count(COIN, player) < budget:
        coin = next((item for item in remaining if item.name == COIN), None)
        locs = positions(coin, state) if coin is not None else []
        if not locs:
            success = False
            break
        remember(coin, min(locs, key=lambda l: l.progress_type != LocationProgressType.PRIORITY))
    if not success:
        # Do not partially mutate the world if custom plando/locality makes
        # the standard route impossible; let native AP handle those options.
        logging.warning("Phasmophobia: could not reserve a solo shop route; using normal restrictive fill.")
        return

    for loc, item in plan:
        loc.place_locked_item(item)
    placed = {id(item) for _, item in plan}
    reserved_locations = {loc for loc, _ in plan}
    progitempool[:] = [item for item in progitempool if id(item) not in placed]
    fill_locations[:] = [loc for loc in fill_locations if loc not in reserved_locations]
    logging.info("Phasmophobia: reserved %d reachable progression checks for the solo shop route.", len(plan))

def soul_capacity(world, random_checks):
    options = world.options
    if options.victory_goal.value != SOUL_GOAL:
        return 0
    locked_maps = len(enabled_maps(world)) - len(world.phasmo_starting_maps)
    capacity = max(0, random_checks - locked_maps)
    if options.progressive_difficulty.value:
        capacity -= min(DIFFICULTY_UNLOCKS, max(0, capacity - 1))
    return min(options.souls_required.value, capacity)

def projected_coin_supply(world, ordinary_checks, previous=None, shop_count=0):
    """Preview normal filler slot count before creating any fixed shop location."""
    options = world.options
    locked_maps = len(enabled_maps(world)) - len(world.phasmo_starting_maps)
    gear = len(randomized_gear(options)) - len(world.phasmo_planned_gear)
    diff = DIFFICULTY_UNLOCKS if options.progressive_difficulty.value else 0
    diff -= min(diff, (previous or {}).get("phasmo_starting_unlocks", []).count(PROGRESSIVE_DIFFICULTY))
    return max(0, ordinary_checks + shop_count - locked_maps - gear - diff - soul_capacity(world, world.phasmo_reliable_count))
