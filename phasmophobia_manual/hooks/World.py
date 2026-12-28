"""Manual generation lifecycle adapters for Phasmophobia.

Keep scenario-specific rule and planning logic in logic/ and shop/.
Unimplemented hooks remain as no-ops for Manual's lifecycle contract.
"""
from typing import Any
from collections import Counter
from worlds.AutoWorld import World
from BaseClasses import MultiWorld, CollectionState, Item, ItemClassification, LocationProgressType
from ..Items import ManualItem
from ..Helpers import is_location_enabled, remove_specific_item
import logging
from ..logic.constants import (
    MAP_PREFIX, GEAR_PREFIX, GOAL_NAME, SHOP_CATEGORY, COIN, SOUL,
    PROGRESSIVE_DIFFICULTY, DIFFICULTY_UNLOCKS, DIFFICULTIES,
    SOUL_GOAL, RNG_CATEGORIES,
)
from ..logic.maps import choose_maps, enabled_maps
from ..logic.media import choose_media
from ..logic.equipment import rng_reward_allowed, choose_starting_gear, ensure_logical_gear_start
from ..logic.victory import required_maps, goal_trophies
from ..logic.requirements import victory_requirements
from ..shop.stock import choose_shop, select_affordable_stock, multiworld_item_allowed
from ..shop.affordability import soul_capacity

########################################################################################
## Order of method calls when the world generates:
##    1. create_regions - Creates regions and locations
##    2. create_items - Creates the item pool
##    3. set_rules - Creates rules for accessing regions and locations
##    4. generate_basic - Runs any post item pool options, like place item/category
##    5. pre_fill - Creates the victory location
##
## The create_item method is used by plando and start_inventory settings to create an item from an item name.
## The fill_slot_data method will be used to send data to the Manual client for later use, like deathlink.
########################################################################################



# Use this function to change the valid filler items to be created to replace item links or starting items.
# Default value is the `filler_item_name` from game.json
def hook_get_filler_item_name(world: World, multiworld: MultiWorld, player: int) -> str | bool:
    return False

def before_generate_early(world: World, multiworld: MultiWorld, player: int) -> None:
    """
    This is the earliest hook called during generation, before anything else is done.
    Use it to check or modify incompatible options, or to set up variables for later use.
    """
    pass

# Called before regions and locations are created. Not clear why you'd want this, but it's here. Victory location is included, but Victory event is not placed yet.
def before_create_regions(world: World, multiworld: MultiWorld, player: int):
    # Manual restores saved option values in generate_early after its early hook.
    # Choose the pool here, once per slot, after those values have been restored.
    previous = getattr(multiworld, "re_gen_passthrough", {}).get(world.game, {})
    choose_maps(world, previous)
    choose_media(world, previous)
    choose_starting_gear(world, previous)
    # Count actual enabled randomized locations before creating any fixed
    # shop locations. Map trophies and the goal are fixed instead.
    ordinary_locations = [
        location for location in world.location_table
        if not location.get("victory") and SHOP_CATEGORY not in location.get("category", [])
        and "Victory Contracts" not in location.get("category", [])
        and is_location_enabled(multiworld, player, location)
    ]
    # Do not require rolling a specific ghost or cursed possession to advance.
    # Older room replays retain their original location rules; new generations
    # always protect RNG locations, including against other players' items.
    protect_rng = not previous or previous.get("phasmo_rng_filler_only", False)
    world.phasmo_rng_locations = {
        loc["name"] for loc in ordinary_locations
        if protect_rng and RNG_CATEGORIES.intersection(loc.get("category", []))
    }
    ordinary_names = {loc["name"] for loc in ordinary_locations}
    exclusions = world.options.exclude_locations.value
    exclusions.update(previous.get("phasmo_excluded_ordinary", ()))
    exclusions.update(world.phasmo_rng_locations)
    world.phasmo_excluded_ordinary = ordinary_names & exclusions
    reliable = [loc for loc in ordinary_locations if loc["name"] not in exclusions]
    world.phasmo_reliable_count = len(reliable)
    ensure_logical_gear_start(world, reliable)
    choose_shop(world, previous if previous else None, getattr(multiworld, "players", 1) > 1)
    world.phasmo_shop_stock = select_affordable_stock(world, ordinary_locations, previous)

# Shop locations remain unfilled until the real item pool is created and
# counted. The actual items are locked in after_generate_basic, just like
# the existing map victory trophies.
def after_create_regions(world: World, multiworld: MultiWorld, player: int):
    pass

# This hook allows you to access the item names & counts before the items are created. Use this to increase/decrease the amount of a specific item in the pool
# Valid item_config key/values:
# {"Item Name": 5} <- This will create qty 5 items using all the default settings
# {"Item Name": {"useful": 7}} <- This will create qty 7 items and force them to be classified as useful
# {"Item Name": {"progression": 2, "useful": 1}} <- This will create 3 items, with 2 classified as progression and 1 as useful
# {"Item Name": {0b0110: 5}} <- If you know the special flag for the item classes, you can also define non-standard options. This setup
#       will create 5 items that are the "useful trap" class
# {"Item Name": {ItemClassification.useful: 5}} <- You can also use the classification directly
def before_create_items_all(item_config: dict[str, int|dict], world: World, multiworld: MultiWorld, player: int) -> dict[str, int|dict]:
    if world.options.victory_goal.value == SOUL_GOAL:
        # Do not increase the Soul goal merely because the shop adds slots.
        target = soul_capacity(world, world.phasmo_reliable_count)
        if target < 1:
            raise RuntimeError("Soul victory needs at least one randomized check after map unlocks.")
        world.phasmo_soul_target = target
        item_config[SOUL] = target
    else:
        world.phasmo_soul_target = 0
        item_config[SOUL] = 0
    return item_config

# The item pool before starting items are processed, in case you want to see the raw item pool at that stage
def before_create_items_starting(item_pool: list, world: World, multiworld: MultiWorld, player: int) -> list:
    return item_pool

# Select starting items after the normal Manual starter handling (which is empty here).
# Never discard an equipment unlock, even when optional check groups are disabled.
def before_create_items_filler(item_pool: list, world: World, multiworld: MultiWorld, player: int) -> list:
    started = []
    def take(name):
        item = next((i for i in item_pool if i.name == name), None)
        if item is None:
            return False
        multiworld.push_precollected(item)
        remove_specific_item(item_pool, item)
        started.append(name)
        return True

    for map_name in world.phasmo_starting_maps:
        if not take(MAP_PREFIX + map_name):
            raise RuntimeError("Missing selected starting map unlock: " + map_name)

    for name in world.phasmo_planned_gear:
        take(name)
    previous = getattr(multiworld, "re_gen_passthrough", {}).get(world.game, {})
    for name in previous.get("phasmo_starting_unlocks", []):
        if name == PROGRESSIVE_DIFFICULTY:
            take(name)

    # The unfilled locations include fixed trophies and shop stock. Reserve
    # real filler for excluded checks and for any randomized shop fallback.
    # Small check pools must start with extra unlocks rather than force
    # progression into a protected check.
    reserved_filler = len(world.phasmo_excluded_ordinary) + sum(
        bool(e.get("randomized")) for e in world.phasmo_shop_stock)
    usable_slots = len(multiworld.get_unfilled_locations(player=player)) - reserved_filler
    overflow = max(0, len(item_pool) - usable_slots)
    shop_items = Counter(e["item"] for e in world.phasmo_shop_stock if not e.get("randomized"))
    gear = [i for i in item_pool if i.name.startswith(GEAR_PREFIX) and not shop_items[i.name]]
    world.random.shuffle(gear)
    gear.sort(key=lambda i: i.advancement)  # release nonessential gear first
    for item in gear[:overflow]:
        take(item.name)
    overflow = max(0, overflow - len(gear))
    for _ in range(overflow):
        if sum(i.name == PROGRESSIVE_DIFFICULTY for i in item_pool) <= shop_items[PROGRESSIVE_DIFFICULTY] or not take(PROGRESSIVE_DIFFICULTY):
            raise RuntimeError("Not enough checks for the required Phasmophobia map and victory items.")
    world.phasmo_starting_unlocks = started
    world.start_inventory = dict(Counter(started))

    # Check the preview against the actual post-starting-item budget. A
    # mismatch must never silently create an impossible shop.
    available_coins = len(multiworld.get_unfilled_locations(player=player)) - len(item_pool)
    if sum(e["price"] for e in world.phasmo_shop_stock) + reserved_filler > available_coins:
        raise RuntimeError("Shop stock exceeds available Phasmocoin. Check starting inventory and generation options.")
    world.phasmo_coin_supply = available_coins

    # Keep one ordinary map unlock in the initial local sphere when possible.
    # It is a regular shuffled item, not a free starting item or a shop reward.
    # This avoids an opening in which all early returns are coins.
    if world.phasmo_shop_stock:
        reserved = set(shop_items)
        ordinary_keys = [i.name for i in item_pool
                         if i.name.startswith(MAP_PREFIX) and i.name not in reserved]
        local_early = getattr(multiworld, "local_early_items", None)
        if ordinary_keys and local_early is not None:
            name = ordinary_keys[0]
            local_early[player][name] = max(1, local_early[player].get(name, 0))
    return item_pool

def after_create_items(item_pool: list, world: World, multiworld: MultiWorld, player: int) -> list:
    # Only the total offer budget needs to be countable in generator logic.
    # Additional coins are true filler and can populate excluded locations.
    logical_budget = sum(offer["price"] for offer in world.phasmo_shop_stock)
    coins = [item for item in item_pool if item.name == COIN]
    if len(coins) < logical_budget:
        raise RuntimeError("Not enough Phasmocoin for the configured shop stock.")
    for i, coin in enumerate(coins):
        coin.classification = ItemClassification.progression_skip_balancing if i < logical_budget else ItemClassification.filler

    # Extra copies of Soul have the same item name and ID but are true
    # filler. CollectionState counts only advancement copies, while the
    # dedicated client counts all received Souls toward the victory goal.
    # Replace only spare coins, not required currency or generic shop
    # fallback coins. Excluded RNG checks may contain either filler type.
    fallback_count = sum(bool(e.get("randomized")) for e in world.phasmo_shop_stock)
    previous = getattr(multiworld, "re_gen_passthrough", {}).get(world.game, {})
    requested = world.options.extra_souls.value if world.options.victory_goal.value == SOUL_GOAL else 0
    if previous:
        # Old room tracker replays predate Extra Souls and must not gain them.
        requested = previous.get("phasmo_bonus_souls", 0)
    # Keep one spare coin, when available, so filler is still a mix.
    extras = min(requested, max(0, len(coins) - logical_budget - fallback_count - 1))
    for coin in coins[len(coins) - extras:] if extras else ():
        remove_specific_item(item_pool, coin)
        item_pool.append(world.create_item(SOUL, ItemClassification.filler))
    world.phasmo_bonus_souls = extras
    world.phasmo_coin_supply = len(coins) - extras
    return item_pool

# Called before rules for accessing regions and locations are created. Not clear why you'd want this, but it's here.
def before_set_rules(world: World, multiworld: MultiWorld, player: int):
    pass

# Called after rules for accessing regions and locations are created, in case you want to see or modify that information.
def after_set_rules(world: World, multiworld: MultiWorld, player: int):
    # Full-stock budget is a safe, order-independent access rule. The selected
    # stock has a proven route to this many countable coins without purchases.
    # The dedicated client permits earlier purchases using actual balance.
    # Mark the locations as native AP exclusions, and also compose a hard
    # item rule here so trackers/fill implementations cannot put advancement
    # or useful items in these RNG checks. Access and claiming are unchanged.
    for name in world.phasmo_rng_locations:
        location = multiworld.get_location(name, player)
        location.progress_type = LocationProgressType.EXCLUDED
        prior = location.item_rule
        location.item_rule = lambda item, prior=prior: prior(item) and rng_reward_allowed(item)
    shop_budget = sum(e["price"] for e in world.phasmo_shop_stock)
    for offer in world.phasmo_shop_stock:
        location = multiworld.get_location(offer["location"], player)
        location.access_rule = lambda state, budget=shop_budget: state.count(COIN, player) >= budget
        if offer.get("randomized"):
            # AP's own fill and locality rules handle cross-world dependency
            # logic. Keep the previous rule instead of replacing constraints.
            prior = location.item_rule
            location.item_rule = lambda item, prior=prior: prior(item) and multiworld_item_allowed(item, player)
    goal = multiworld.get_location(GOAL_NAME, player)
    if world.options.victory_goal.value == SOUL_GOAL:
        target = world.phasmo_soul_target
        goal.access_rule = lambda state: state.count(SOUL, player) >= target
    else:
        names, target = goal_trophies(world)
        goal.access_rule = lambda state: sum(state.has(n, player) for n in names) >= target
        level = world.options.victory_difficulty.value
        difficulty = DIFFICULTIES[level]
        difficulty_unlocks, gear = victory_requirements(
            world.options.equipment_randomization.value, level,
            world.options.progressive_difficulty.value, world.options.victory_perfect_investigation.value,
        )
        for m in enabled_maps(world):
            location = multiworld.get_location(f"{m} - Win on {difficulty}", player)
            prior = location.access_rule
            location.access_rule = lambda state, prior=prior: (
                prior(state) and state.count(PROGRESSIVE_DIFFICULTY, player) >= difficulty_unlocks
                and all(state.has(name, player) for name in gear)
            )

def before_create_item(item_name: str, world: World, multiworld: MultiWorld, player: int) -> str:
    return item_name

# The item that was created is provided after creation, in case you want to modify the item
def after_create_item(item: ManualItem, world: World, multiworld: MultiWorld, player: int) -> ManualItem:
    return item

# This method is run towards the end of pre-generation, before the place_item options have been handled and before AP generation occurs
def before_generate_basic(world: World, multiworld: MultiWorld, player: int):
    pass

# This method is run at the very end of pre-generation, once the place_item options have been handled and before AP generation occurs
def after_generate_basic(world: World, multiworld: MultiWorld, player: int):
    # Lock and REMOVE the actual item object, preserving its classification.
    # Manual's item counts already include all these items, including copies
    # of Souls or difficulty legitimately reserved by the shop.
    for offer in world.phasmo_shop_stock:
        if offer.get("randomized"):
            continue  # Randomized foreign/fallback item comes from main AP fill.
        item = next((i for i in multiworld.itempool
                     if i.player == player and i.name == offer["item"]
                     and (i.name != SOUL or i.advancement)), None)
        if item is None:
            raise RuntimeError("Missing actual shop item: " + offer["item"])
        multiworld.get_location(offer["location"], player).place_locked_item(item)
        remove_specific_item(multiworld.itempool, item)


# This method is run every time an item is added to the state, can be used to modify the value of an item.
# IMPORTANT! Any changes made in this hook must be cancelled/undone in after_remove_item
def after_collect_item(world: World, state: CollectionState, Changed: bool, item: Item):
    pass

# This method is run every time an item is removed from the state, can be used to modify the value of an item.
# IMPORTANT! Any changes made in this hook must be first done in after_collect_item
def after_remove_item(world: World, state: CollectionState, Changed: bool, item: Item):
    pass


# This is called before slot data is set and provides an empty dict ({}), in case you want to modify it before Manual does
def before_fill_slot_data(slot_data: dict, world: World, multiworld: MultiWorld, player: int) -> dict:
    return slot_data

# This is called after slot data is set and provides the slot data at the time, in case you want to check and modify it after Manual is done with it
def after_fill_slot_data(slot_data: dict, world: World, multiworld: MultiWorld, player: int) -> dict:
    slot_data["phasmo_starting_unlocks"] = list(world.phasmo_starting_unlocks)
    slot_data["phasmo_map_pool"] = list(enabled_maps(world))
    slot_data["phasmo_media_version"] = world.phasmo_media_version
    slot_data["phasmo_media_rolls"] = sorted(world.phasmo_media_rolls)
    slot_data["phasmo_starting_maps"] = list(world.phasmo_starting_maps)
    mode = world.options.victory_goal.value
    difficulty = DIFFICULTIES[world.options.victory_difficulty.value]
    target = world.phasmo_soul_target if mode == SOUL_GOAL else required_maps(world)
    slot_data["phasmo_required_wins"] = required_maps(world)
    slot_data["phasmo_goal_target"] = target
    if mode == SOUL_GOAL:
        slot_data["phasmo_goal_description"] = f"Collect {target} Souls"
    elif world.options.victory_perfect_investigation.value:
        slot_data["phasmo_goal_description"] = f"Perfect investigations: {target} maps ({difficulty})"
    else:
        slot_data["phasmo_goal_description"] = f"Win on {target} distinct maps on {difficulty}"
    stock = []
    for entry in world.phasmo_shop_stock:
        row = {**entry, "id": world.location_name_to_id[entry["location"]], "logic_price": entry["price"]}
        if entry.get("randomized"):
            # At real output generation, main fill and progression balancing
            # have already completed. Copy only these few revealed offers.
            item = multiworld.get_location(entry["location"], player).item
            if item is None:
                saved = getattr(world, "phasmo_shop_replay", {}).get(entry["location"])
                if saved:
                    row.update(saved)
                elif not hasattr(multiworld, "generation_is_fake"):
                    raise RuntimeError("Shop location was not filled: " + entry["location"])
            else:
                row.update(item=item.name, recipient_slot=item.player,
                           recipient_name=multiworld.get_player_name(item.player),
                           remote=item.player != player, advancement=bool(item.advancement))
                # Filler fallback is free: never charge eight coins for one.
                if item.player == player and item.name == COIN and not item.advancement:
                    row["price"] = 0
        stock.append(row)
    slot_data["phasmo_shop_stock"] = stock
    slot_data["phasmo_shop_coin_supply"] = world.phasmo_coin_supply
    slot_data["phasmo_bonus_souls"] = world.phasmo_bonus_souls
    slot_data["phasmo_shop_version"] = 3
    previous = getattr(multiworld, "re_gen_passthrough", {}).get(world.game, {})
    slot_data["phasmo_rng_filler_only"] = not previous or previous.get("phasmo_rng_filler_only", False)
    slot_data["phasmo_excluded_ordinary"] = sorted(world.phasmo_excluded_ordinary)
    return slot_data

# This is called right at the end, in case you want to write stuff to the spoiler log
def before_write_spoiler(world: World, multiworld: MultiWorld, spoiler_handle) -> None:
    pass

# This is called when you want to add information to the hint text
def before_extend_hint_information(hint_data: dict[int, dict[int, str]], world: World, multiworld: MultiWorld, player: int) -> None:
    pass

def after_extend_hint_information(hint_data: dict[int, dict[int, str]], world: World, multiworld: MultiWorld, player: int) -> None:
    pass

def hook_interpret_slot_data(world: World, player: int, slot_data: dict[str, Any]) -> dict[str, Any]:
    """
        Called when Universal Tracker wants to perform a fake generation
        Use this if you want to use or modify the slot_data for passed into re_gen_passthrough
    """
    return slot_data
