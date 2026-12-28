"""Run the actual Archipelago restrictive fill on the generated Manual rules.

Requires an Archipelago source checkout (including its Python dependencies) on
PYTHONPATH. The adapter supplies our standalone generator fixture, but all
state sweeping, can_fill, item selection and restrictive swapping are the real
AP BaseClasses / Fill engine. This is not a complete launcher/output test.
"""
import argparse
import logging
from collections import Counter
from types import SimpleNamespace
from BaseClasses import MultiWorld, CollectionState, Region, Entrance, Location, Item, ItemClassification, LocationProgressType
from Fill import distribute_items_restrictive, balance_multiworld_progression, FillError
from tests.options import config, scope, funcs, regions, locations, LOC_IDS, ITEM_IDS



def fixture(seed, options, fixed, players=1):
    world, old, result = config(options, seed=seed, players=players, return_fixture='before_random_shop_fill' if players>1 else True)
    mw = MultiWorld(players)
    mw.set_seed(seed)
    mw.player_name = {p: "PhasmoPlayer" if p==1 else f"TestWorld{p}" for p in mw.player_ids}
    mw.game = {p: world.game if p==1 else f"Generic Test {p}" for p in mw.player_ids}
    mw.worlds[1] = world
    world.multiworld = mw
    world.player = 1
    world.origin_region_name = 'Menu'
    world.explicit_indirect_conditions = True
    world.get_region = lambda name: mw.get_region(name, 1)
    world.reached_region = lambda *args: None
    world.options.accessibility = "items"
    world.options.non_local_items = set()
    def collect(state, item):
        if not item.advancement:
            return False
        state.prog_items[item.player][item.name] += 1
        return True
    def remove(state, item):
        if not item.advancement or not state.prog_items[item.player][item.name]:
            return False
        state.prog_items[item.player][item.name] -= 1
        return True
    world.collect = collect
    world.remove = remove
    world.fill_hook = lambda prog, useful, filler, locs: (
        scope['reserve_solo_shop_route'](world, prog, locs) if fixed else None)
    # Representative companion worlds: genuine AP locations/items and
    # dependency gates, not actual implementations of specific games.
    for player in range(2,players+1):
        other = SimpleNamespace(
            player=player, multiworld=mw, origin_region_name="Menu",
            explicit_indirect_conditions=True, reached_region=lambda *a: None,
            get_region=lambda name,p=player: mw.get_region(name,p),
            collect=collect, remove=remove, fill_hook=lambda *a: None,
            options=SimpleNamespace(accessibility="items", non_local_items=set()))
        mw.worlds[player] = other
    mw.state = CollectionState(mw)
    def item_from_fixture(item):
        classification = (ItemClassification(item.classification) if item.classification is not None
                          else ItemClassification.progression if item.advancement
                          else ItemClassification.useful if item.useful else ItemClassification.filler)
        return Item(item.name, classification, ITEM_IDS.get(item.name), 1)
    for item in old.started:
        mw.push_precollected(item_from_fixture(item))
    mw.local_early_items[1] = old.local_early_items[1].copy()
    mw.completion_condition[1] = old.completion_condition[1]
    # Real AP regions and entrances; the Manual parser already applies these
    # same map restrictions to the per-location access rules in the fixture.
    for name in ['Menu','Manual'] + list(regions):
        mw.regions.append(Region(name, 1, mw))
    def connect(source, destination):
        src = mw.get_region(source, 1)
        ent = Entrance(1, source+'To'+destination, src)
        src.exits.append(ent)
        ent.connect(mw.get_region(destination, 1))
        if destination in scope['MAPS']:
            ent.access_rule = lambda state, dest=destination: state.has(scope['MAP_PREFIX']+dest, 1)
    connect('Menu','Manual')
    for name, data in regions.items():
        if data.get('starting'):
            connect('Manual',name)
        for dest in data.get('connects_to', []):
            connect(name,dest)
    data_by_name = {l['name']:l for l in locations}
    for name, old_loc in old.locs.items():
        if name == scope['GOAL_NAME']:
            code = None
        else:
            code = LOC_IDS[name]
        parent = mw.get_region(data_by_name[name]['region'], 1)
        loc = Location(1,name,code,parent)
        parent.locations.append(loc)
        loc.access_rule = old_loc.access_rule
        loc.item_rule = old_loc.item_rule
        if name in world.phasmo_excluded_ordinary:
            loc.progress_type = LocationProgressType.EXCLUDED
        if name == scope['GOAL_NAME']:
            loc.place_locked_item(Item('__Victory__',ItemClassification.progression,None,1))
        elif old_loc.item:
            loc.place_locked_item(item_from_fixture(old_loc.item))
    mw.itempool = [item_from_fixture(i) for i in old.itempool]
    for player in range(2,players+1):
        names = [f"Test Key {player}-{i}" for i in range(8)]
        root = Region("Menu",player,mw)
        mw.regions.append(root)
        for i in range(40):
            loc = Location(player,f"Test Check {player}-{i}",player*10000+i,root)
            root.locations.append(loc)
            if i>=20:
                loc.access_rule = lambda state, n=names[(i-20)%8],p=player: state.has(n,p)
        for i,n in enumerate(names):
            mw.itempool.append(Item(n,ItemClassification.progression,player*20000+i,player))
        for i in range(32):
            mw.itempool.append(Item(f"Test Filler {player}",ItemClassification.filler,player*20000+9,player))
        victory = Location(player,f"Test Victory {player}",None,root)
        root.locations.append(victory)
        victory.access_rule = lambda state,p=player,keys=names: all(state.has(n,p) for n in keys)
        victory.place_locked_item(Item(f"Test Win {player}",ItemClassification.progression,None,player))
        mw.completion_condition[player] = lambda state,p=player: state.has(f"Test Win {p}",p)
    expected = Counter((i.player,i.name,int(i.classification)) for i in mw.itempool +
                       [i for items in mw.precollected_items.values() for i in items] +
                       [l.item for l in mw.get_filled_locations()])
    return mw, expected, result

def check(seed, options, fixed=True, players=1, strict_locality=False):
    mw, expected, result = fixture(seed, options, fixed, players)
    if strict_locality:
        mw.worlds[1].options.local_items={i.name for i in mw.itempool if i.player==1}
        # A legitimate all-local game configuration has no foreign item
        # that can occupy a shop slot. Simulate that restriction exactly.
        for loc in mw.get_locations():
            prior=loc.item_rule
            loc.item_rule=lambda item, loc=loc, prior=prior: prior(item) and item.player==loc.player
    distribute_items_restrictive(mw)
    assert not mw.get_unfilled_locations()
    world=mw.worlds[1]
    old_stock=list(world.phasmo_shop_stock)
    removed=[mw.get_location(e['location'],1) for e in old_stock if e.get('randomized') and mw.get_location(e['location'],1).item.name==scope['COIN']]
    removed_names={loc.name for loc in removed}
    for loc in removed:
        item=loc.item
        assert item.player==1 and not item.advancement
        expected[(item.player,item.name,int(item.classification))]-=1
    scope['prune_unused_shop_slots'](world)
    if players>1:
        for w in mw.worlds.values(): w.options.progression_balancing=50
        balance_multiworld_progression(mw)
    assert all(loc.name not in removed_names for loc in mw.get_locations())
    assert all(e['location'] not in removed_names for e in world.phasmo_shop_stock)
    for offer in world.phasmo_shop_stock:
        loc=mw.get_location(offer['location'],1)
        assert loc.item.name!=scope['COIN']
        if offer.get('randomized'):
            assert loc.item.player!=1
            for recipient in mw.player_ids:
                assert not loc.item_rule(Item(scope['COIN'],ItemClassification.filler,ITEM_IDS[scope['COIN']],recipient))
    if strict_locality:
        assert all(not e.get('randomized') for e in world.phasmo_shop_stock)
    published=scope['after_fill_slot_data'](dict(options),world,mw,1)
    assert all(e['item']!=scope['COIN'] for e in published['phasmo_shop_stock'])
    assert {e['location'] for e in published['phasmo_shop_stock']}=={l.name for l in mw.get_locations(1) if l.name.startswith(scope['SHOP_PREFIX'])}
    if removed:
        print('Removed',len(removed),'unused listings at seed',seed,flush=True)
    assert not mw.get_unfilled_locations()
    actual = Counter((i.player,i.name,int(i.classification)) for i in [i for items in mw.precollected_items.values() for i in items]+[l.item for l in mw.get_filled_locations()])
    assert expected == actual, (seed, 'item pool count changed')
    assert all(l.item.excludable for l in mw.get_locations() if l.progress_type == LocationProgressType.EXCLUDED)
    state = CollectionState(mw)
    state.sweep_for_advancements(locations=[l for l in mw.get_filled_locations() if l.progress_type != LocationProgressType.EXCLUDED])
    assert mw.has_beaten_game(state), (seed, 'unbeatable without RNG')
    assert all(l.can_reach(state) for l in mw.get_locations()), (seed, 'unreachable checks')
    assert state.count(scope['COIN'],1) >= sum(o['price'] for o in published['phasmo_shop_stock'])
    if players>1:
        for offer in published['phasmo_shop_stock']:
            if offer.get('randomized'):
                item = mw.get_location(offer['location'],1).item
                assert item.player!=1 or (item.name==scope['COIN'] and not item.advancement)
    return result

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--seeds', type=int, default=100)
    parser.add_argument('--baseline', action='store_true')
    parser.add_argument('--start', type=int, default=0)
    parser.add_argument('--varied', action='store_true')
    parser.add_argument('--perfect', action='store_true')
    parser.add_argument('--default-map-wins', action='store_true')
    parser.add_argument('--multiworld', action='store_true')
    parser.add_argument('--strict-locality', action='store_true')
    parser.add_argument('--map-size-filters', action='store_true')
    args = parser.parse_args()
    logging.basicConfig(level=logging.ERROR)
    failed=[]
    for seed in range(args.start,args.start+args.seeds):
        try:
            options = {'victory_goal':0 if args.default_map_wins else 1}
            if args.multiworld:
                options['shop_multiworld_slots'] = 2 + (seed // 4) % 2
            if args.varied:
                options.update(victory_goal=seed % 2,
                               progressive_difficulty=(seed // 2) % 2,
                               equipment_randomization=(seed // 4) % 3,
                               starting_map_count=1 + (seed // 12) % 5,
                               map_pool_size=[5,10,17][(seed // 60) % 3],
                               shop_enabled=int(seed % 7 != 0))
            if args.perfect:
                options.update(victory_goal=0, victory_perfect_investigation=True,
                               progressive_difficulty=seed%2, victory_difficulty=(seed//2)%5,
                               equipment_randomization=(seed//10)%3,
                               start_with_media_equipment=(seed//3)%2,
                               perfect_investigation_checks=(seed//6)%2,
                               optional_objective_checks=(seed//4)%2, media_checks=(seed//7)%2,
                               map_pool_size=[1,5,10,17][(seed//8)%4],
                               starting_optional_equipment=seed%5, shop_enabled=int(seed%7!=0))
            if args.map_size_filters:
                large,medium=((True,False),(False,True),(True,True))[(seed//2)%3]
                options.update(exclude_large_maps=large, exclude_medium_maps=medium, restricted_maps=seed%2,
                               starting_map=(seed//6)%3, map_pool_size=[5,10,17][(seed//18)%3])
            check(seed, options, fixed=not args.baseline, players=2+seed%4 if args.multiworld else 1, strict_locality=args.strict_locality)
        except (FillError,AssertionError) as exc:
            failed.append((seed,str(exc).splitlines()[0]))
            if len(failed) <= 3: print('FAIL', failed[-1],flush=True)
        if (seed-args.start+1)%20==0:
            print(f'Completed {seed-args.start+1} seeds; {len(failed)} failed',flush=True)
    print(f'{args.seeds-len(failed)}/{args.seeds} {'2–5 player multiworld' if args.multiworld else 'perfect Map Wins solo' if args.perfect else 'varied solo' if args.varied else 'default Map Wins' if args.default_map_wins else 'default solo Souls'} seeds passed actual AP restrictive fill; failure seeds: {[x[0] for x in failed]}')
    if failed and not args.baseline:
        raise SystemExit(1)
