"""Deterministic, locally simulated practice seeds. No AP generator or room writes.

These are playable demonstration placements, not real generated Archipelago seeds.
The real v1.9 catalog, media selection and accessibility rules are reused.
"""
from collections import Counter
import json
import random
import secrets
from pathlib import Path
from types import SimpleNamespace as NS

from .catalog import LOCATIONS, LOCATION_IDS, LOCATION_NAMES
from ..logic.constants import (
    MAPS, MAP_PREFIX, GEAR_PREFIX, TROPHY_PREFIX, OPTIONAL_GEAR, COIN,
    SOUL, PROGRESSIVE_DIFFICULTY, DIFFICULTY_UNLOCKS, SHOP_PREFIX,
    GOAL_NAME, DIFFICULTIES, MAP_GOAL, SOUL_GOAL, RNG_CATEGORIES,
)
from ..logic.maps import choose_maps
from ..logic.equipment import choose_starting_gear
from ..logic.media import choose_media
from ..logic.requirements import actual_location_accessible
from ..shop.stock import choose_shop

FIXTURE = Path(__file__).with_name('demo.json')
REMOTE_ITEMS = (
    (2, 'PEAK Player', ('Climbing Gear', 'Backpack Upgrade', 'Energy Bar', 'Rope Cannon')),
    (3, 'Noita Player', ('Spell Unlock', 'Wand Upgrade', 'Health Upgrade', 'Perk Unlock')),
    (4, 'Autopelago Player', ('Tool Upgrade', 'Resource Bundle', 'Equipment Upgrade')),
)

def _active(slot):
    pool = set(slot['phasmo_map_pool'])
    media = set(slot['phasmo_media_rolls'])
    stock = {e['location'] for e in slot['phasmo_shop_stock']}
    result = set()
    for name,row in LOCATIONS.items():
        cats = set(row['category'])
        if name == GOAL_NAME:
            continue
        if row['region'] in MAPS and row['region'] not in pool:
            continue
        if name.startswith(SHOP_PREFIX):
            enabled = name in stock
        elif 'Victory Contracts' in cats:
            enabled = slot['victory_goal'] == MAP_GOAL and DIFFICULTIES[slot['victory_difficulty']] + ' Wins' in cats
        elif 'Media' in cats:
            enabled = name in media
        elif 'Perfect Investigations' in cats:
            enabled = slot['perfect_investigation_checks']
        elif 'Optional Objectives' in cats:
            enabled = slot['optional_objective_checks']
        elif 'Ghost Discoveries' in cats:
            enabled = slot['ghost_discovery_checks']
        elif 'Cursed Objects' in cats:
            enabled = slot['cursed_object_checks']
        else:
            enabled = True
        if enabled:
            result.add(row['id'])
    return result

def _plan(slot, active, inventory, checked, rng):
    """Place rewards along a reachable route before randomizing spare filler.

    Stock is removed from ordinary rewards, including one difficulty copy per
    listing. The complete shop budget is available before any purchase is needed.
    No RNG-dependent checks hold required progression; trophies always award
    their own trophy. A plan that cannot fit is rejected rather than deadlocking.
    """
    counts = Counter(inventory)
    shop = slot['phasmo_shop_stock']
    stock_counts = Counter(e['item'] for e in shop if not e.get('remote'))
    available = set(active) - set(checked) - {e['id'] for e in shop}
    placements = {}
    for loc in sorted(available):
        row = LOCATIONS[LOCATION_NAMES[loc]]
        if 'Victory Contracts' in row['category']:
            placements[loc] = TROPHY_PREFIX + row['region']
    available.difference_update(placements)
    reliable = {i for i in available if not set(LOCATIONS[LOCATION_NAMES[i]]['category']) & RNG_CATEGORIES}
    def reachable():
        return [i for i in sorted(reliable) if actual_location_accessible(LOCATIONS[LOCATION_NAMES[i]], slot, counts)]
    def put(item):
        possible = reachable()
        if not possible:
            raise ValueError('Practice seed could not fit a reachable progression route.')
        loc = rng.choice(possible)
        reliable.remove(loc)
        available.remove(loc)
        placements[loc] = item
        counts[item] += 1
    maps = [MAP_PREFIX+m for m in slot['phasmo_map_pool']
            if not counts[MAP_PREFIX+m] and not stock_counts[MAP_PREFIX+m]]
    rng.shuffle(maps)
    for name in maps:
        put(name)
    gears = [GEAR_PREFIX+g for g in OPTIONAL_GEAR
             if not counts[GEAR_PREFIX+g] and not stock_counts[GEAR_PREFIX+g]]
    # Prefer unlocks expanding reachable checks. Random tie breaks keep seeds varied.
    while gears:
        rng.shuffle(gears)
        def gain(name):
            counts[name] += 1
            result = len(reachable())
            counts[name] -= 1
            return result
        item = max(gears, key=gain)
        gears.remove(item)
        put(item)
    for _ in range(max(0, sum(e['price'] for e in shop) - counts[COIN])):
        put(COIN)
    counts.update(stock_counts)
    for _ in range(max(0, DIFFICULTY_UNLOCKS-counts[PROGRESSIVE_DIFFICULTY])):
        put(PROGRESSIVE_DIFFICULTY)
    if slot['victory_goal'] == SOUL_GOAL:
        for _ in range(max(0, slot['phasmo_goal_target']-counts[SOUL])):
            put(SOUL)
    # Remaining checks carry only harmless filler (including extra Souls).
    rest = sorted(available)
    rng.shuffle(rest)
    bonus = min(len(rest), slot['extra_souls']) if slot['victory_goal'] == SOUL_GOAL else 0
    for i,loc in enumerate(rest):
        placements[loc] = SOUL if i < bonus else COIN
    assert set(placements) | {e['id'] for e in shop} | set(checked) == set(active)
    return placements

def showcase():
    """Keep the familiar pre-progressed Alpha 4 launch experience."""
    fixture = json.loads(FIXTURE.read_text(encoding='utf-8'))
    slot = fixture['slot']
    inventory = fixture['starts'] + [MAP_PREFIX+'10 Ridgeview Court', GEAR_PREFIX+'Crucifix',
                PROGRESSIVE_DIFFICULTY] + [COIN]*18 + [SOUL]*4
    checked = {LOCATION_IDS[n] for n in (
        '6 Tanglewood Drive - Identify the ghost and survive',
        '6 Tanglewood Drive - Collect the bone',
        '6 Tanglewood Drive - Complete one optional objective',
        "Nell's Diner - Collect the bone", 'Ghost Discovery - Spirit')}
    active = set(fixture['active'])
    return slot,active,inventory,checked,_plan(slot,active,inventory,checked,random.Random(40)),'Showcase'

def fresh(goal, seed=None):
    if goal not in ('maps','souls'):
        raise ValueError('Choose Map Wins or Souls.')
    # Random seed is displayed for reporting test cases; the same goal and
    # seed always reproduce the exact plan, including retry attempts.
    seed = secrets.randbelow(2**32) if seed is None else seed
    rng = random.Random(seed)
    fixed = json.loads(FIXTURE.read_text(encoding='utf-8'))['slot']
    for attempt in range(100):
        slot = {k:v for k,v in fixed.items() if not k.startswith('phasmo_')}
        slot['victory_goal'] = MAP_GOAL if goal=='maps' else SOUL_GOAL
        slot['starting_map'] = 0  # random small maps; the showcase alone fixes Tanglewood
        world = NS(options=NS(**{k:NS(value=v) for k,v in slot.items()}),random=rng)
        choose_maps(world)
        choose_starting_gear(world)
        choose_media(world)
        choose_shop(world,multiplayer=True)
        # Smaller simulated stock keeps practice playable even if the rolled
        # media require several tools; preserve at least one foreign offer.
        remote = [e for e in world.phasmo_shop_stock if e.get('randomized')]
        local = [e for e in world.phasmo_shop_stock if not e.get('randomized')]
        rng.shuffle(local)
        stock = remote[:2]+local[:3 if attempt<40 else 2 if attempt<80 else 1]
        for e in stock:
            e.update(id=LOCATION_IDS[e['location']],logic_price=e['price'])
            if e.get('randomized'):
                player,name,items = rng.choice(REMOTE_ITEMS)
                e.update(item=rng.choice(items)+' (demo)',recipient_slot=player,
                         recipient_name=name,remote=True,advancement=True)
        starts = [MAP_PREFIX+m for m in world.phasmo_starting_maps]+list(world.phasmo_planned_gear)
        target = slot['maps_required'] if goal=='maps' else slot['souls_required']
        slot.update(phasmo_map_pool=list(world.phasmo_map_pool),
                    phasmo_starting_maps=list(world.phasmo_starting_maps),
                    phasmo_starting_unlocks=starts,
                    phasmo_media_version=1,phasmo_media_rolls=sorted(world.phasmo_media_rolls),
                    phasmo_shop_version=3,phasmo_shop_stock=stock,
                    phasmo_goal_target=target,phasmo_required_wins=slot['maps_required'],
                    phasmo_goal_description=(f'Win on {target} distinct maps' if goal=='maps' else f'Collect {target} Souls'),
                    phasmo_rng_filler_only=True)
        active = _active(slot)
        try:
            placements = _plan(slot,active,starts,set(),rng)
        except ValueError:
            continue
        return slot,active,starts,set(),placements,str(seed)
    raise ValueError('Could not roll a playable practice seed; try rerolling.')
