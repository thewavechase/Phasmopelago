"""Seed shop stock, offer selection and item placement restrictions."""
from ..logic.constants import (
    COIN, SOUL, SHOP_PREFIX, MAP_PREFIX, GEAR_PREFIX, SOUL_GOAL,
    MAX_SOUL_STOCK, MAX_MULTIWORLD_STOCK, MULTIWORLD_PREFIX,
    SMALL_MAPS, OPTIONAL_GEAR, PROGRESSIVE_DIFFICULTY,
)
from ..logic.maps import enabled_maps
from ..logic.requirements import randomized_gear
from .affordability import soul_capacity, projected_coin_supply, reachable_coin_capacity

def choose_shop(world, previous=None, multiplayer=False):
    options = world.options
    if not options.shop_enabled.value:
        world.phasmo_shop_stock = []
        return
    # Never sell early/small maps or starter evidence/media unlocks.
    map_items = [MAP_PREFIX + m for m in enabled_maps(world)
                 if m not in world.phasmo_starting_maps and m not in SMALL_MAPS]
    gear_items = [GEAR_PREFIX + g for g in randomized_gear(options)
                  if g in OPTIONAL_GEAR and g not in ("Photo Camera", "Sound Recorder")
                  and GEAR_PREFIX + g not in world.phasmo_planned_gear]
    possible = {}
    for items, price in ((map_items, options.shop_map_price.value), (gear_items, options.shop_equipment_price.value)):
        for item in items:
            possible[SHOP_PREFIX + item] = dict(location=SHOP_PREFIX + item, item=item, price=price)
    if options.victory_goal.value == SOUL_GOAL:
        for n in range(1, MAX_SOUL_STOCK+1):
            name = SHOP_PREFIX + SOUL + " " + str(n)
            possible[name] = dict(location=name, item=SOUL, price=options.shop_soul_price.value)
    if options.progressive_difficulty.value:
        name = SHOP_PREFIX + PROGRESSIVE_DIFFICULTY
        possible[name] = dict(location=name, item=PROGRESSIVE_DIFFICULTY, price=options.shop_difficulty_price.value)
    for n in range(1, MAX_MULTIWORLD_STOCK+1):
        name = MULTIWORLD_PREFIX + str(n)
        possible[name] = dict(location=name, item=None, price=options.shop_multiworld_price.value, randomized=True)
    # Tracker generation restores the exact offer plans, even if it is
    # regenerating a single slot from a multiplayer seed. Never treat a
    # scouted cross-player item name as a locally reserved item.
    if previous is not None and previous.get("phasmo_shop_version") == 3 and "phasmo_shop_stock" in previous:
        saved = previous["phasmo_shop_stock"]
        all_gear = {GEAR_PREFIX + g for g in randomized_gear(options)}
        for item in all_gear:
            possible.setdefault(SHOP_PREFIX+item,dict(location=SHOP_PREFIX+item,item=item,price=options.shop_equipment_price.value))
        names = [entry.get("location") for entry in saved]
        if len(names) == len(set(names)) and all(n in possible for n in names):
            world.phasmo_shop_stock = [dict(possible[entry["location"]], price=entry.get("logic_price", entry["price"]))
                                       for entry in saved]
            world.phasmo_shop_replay = {entry["location"]: entry for entry in saved}
            return
    def pick(items, limit):
        return world.random.sample(items, min(limit, len(items)))
    locked_maps = len(enabled_maps(world)) - len(world.phasmo_starting_maps)
    multiworld_count = options.shop_multiworld_slots.value if multiplayer else 0
    # Reserve part of the existing seven-listing budget rather than adding
    # more paid locations on top of the regular stock.
    names = [SHOP_PREFIX + item for item in pick(map_items, min(3, max(0, locked_maps-2))) + pick(gear_items, 4-multiworld_count)]
    names.extend(MULTIWORLD_PREFIX+str(n) for n in range(1, multiworld_count+1))
    if options.victory_goal.value == SOUL_GOAL:
        # Two independent 50% rolls: 0/1/2 Soul listings (25/50/25%).
        names.extend(SHOP_PREFIX+SOUL+" "+str(n) for n in range(1, MAX_SOUL_STOCK+1) if world.random.random() < .5)
    if options.progressive_difficulty.value and world.random.random() < .5:
        names.append(SHOP_PREFIX + PROGRESSIVE_DIFFICULTY)
    excluded = set(getattr(getattr(options, "exclude_locations", None), "value", ()))
    forced_starts = set()
    for setting in ("start_inventory", "start_inventory_from_pool"):
        forced_starts.update(getattr(getattr(options, setting, None), "value", {}).keys())
    world.phasmo_shop_stock = [possible[n] for n in names
                              if n not in excluded and possible[n]["item"] not in forced_starts]

def multiworld_item_allowed(item, player):
    """Regular AP fill may place a foreign item or our own harmless filler.

    Own progression (including countable currency) never goes in a random
    offer. Allowing temporary filler avoids an impossible demand for foreign
    items under strict locality rules. post_fill removes unused slots.
    """
    return (item.player != player and item.name != COIN) or (item.player == player and item.name == COIN and not item.advancement)

def select_affordable_stock(world, ordinary_locations, previous=None):
    """Accept offers only when the total coin supply and safe early route fit."""
    if previous and previous.get("phasmo_shop_version") == 3:
        # Universal Tracker must regenerate the exact server stock, even when
        # common AP options (such as excluded locations) aren't in slot data.
        return list(world.phasmo_shop_stock)
    candidates = world.phasmo_shop_stock
    target = soul_capacity(world, world.phasmo_reliable_count)
    candidates = [e for e in candidates if e["item"] != SOUL or int(e["location"].rsplit(" ", 1)[1]) <= target]
    kept = []
    excluded = set(getattr(getattr(world.options, "exclude_locations", None), "value", ()))
    reserved_filler = sum(loc["name"] in excluded for loc in ordinary_locations)
    # The player's multiworld listing allowance should not be crowded out
    # by a locally stocked Soul. Give compatible foreign-item slots first
    # claim on the safe budget, then special unlocks and optional gear.
    # Maps can remove several reliable checks until purchased, so try them
    # last. The affordability/reachability proof remains unchanged.
    def priority(offer):
        if offer.get("randomized"):
            return 0
        if offer["item"] in (SOUL, PROGRESSIVE_DIFFICULTY):
            return 1
        if offer["item"].startswith(GEAR_PREFIX):
            return 2
        return 3
    for offer in sorted(candidates, key=priority):
        trial = kept + [offer]
        budget = sum(e["price"] for e in trial)
        # Reserve ordinary filler for excluded checks and a fallback coin
        # for each randomized slot; payments never need their own reward.
        fallback = sum(bool(e.get("randomized")) for e in trial)
        supply = projected_coin_supply(world, len(ordinary_locations), previous, len(trial)) - reserved_filler - fallback
        if budget <= supply and budget <= reachable_coin_capacity(world, ordinary_locations, trial):
            kept = trial
    return [offer for offer in candidates if offer in kept]


def prune_unused_shop_slots(world):
    """Remove temporary local filler listings after restrictive fill.

    Every candidate has a temporary local non-advancement coin as a safe
    fallback for strict locality or sparse companion worlds. Never expose that
    coin as a real location or reward in the generated seed. AP's registered
    region location list updates its lookup cache on removal. No progression
    item or foreign reward is deleted, and removing a price only relaxes logic.
    """
    multiworld = world.multiworld
    # Tracker replay must reconstruct older rooms, including historical
    # zero-price coin checks. Do not mutate the saved server location set.
    if getattr(multiworld, "re_gen_passthrough", {}).get(world.game):
        return
    retained = []
    removed = []
    for offer in world.phasmo_shop_stock:
        location = multiworld.get_location(offer["location"], world.player)
        if not offer.get("randomized"):
            retained.append(offer)
            continue
        item = location.item
        if item is None:
            raise RuntimeError("Unfilled Phasmophobia shop location: " + location.name)
        if item.name != COIN:
            retained.append(offer)
            # Progression balancing may swap items after post_fill. Preserve
            # all locality restrictions but never accept another coin.
            prior = location.item_rule
            location.item_rule = lambda candidate, prior=prior: (
                candidate.name != COIN and prior(candidate))
            continue
        if item.player != world.player or item.advancement:
            raise RuntimeError("Unexpected progression or foreign coin in shop: " + location.name)
        removed.append((location, item))
    for location, item in removed:
        # AP retains assigned pool objects, unlike fixed shop unlocks that
        # were removed before fill. Drop exactly the assigned filler instance.
        multiworld.itempool[:] = [candidate for candidate in multiworld.itempool if candidate is not item]
        location.parent_region.locations.remove(location)
        location.item = None
        item.location = None
    world.phasmo_shop_stock = retained
    world.phasmo_coin_supply -= len(removed)
    budget = sum(offer["price"] for offer in retained)
    for offer in retained:
        location = multiworld.get_location(offer["location"], world.player)
        location.access_rule = lambda state, budget=budget: state.count(COIN, world.player) >= budget
