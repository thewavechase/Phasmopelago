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
    offer. Allowing real filler as a fallback avoids imposing an impossible
    demand for foreign items in worlds with strict locality rules.
    """
    return item.player != player or (item.name == COIN and not item.advancement)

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
