from pathlib import Path
from collections import Counter
from itertools import product
from types import SimpleNamespace as NS
from typing import Any, Optional
import ast, random, re, math, json, logging, inspect
from enum import IntEnum
root=Path(__file__).resolve().parents[1]/'phasmophobia_manual'
def load(n): return json.loads((root/'data'/f'{n}.json').read_text())
items=load('items')['data']; locations=load('locations')['data']; regions=load('regions');regions.pop('$schema')
options_data=load('options')['user']; categories=load('categories'); game=load('game')
scope={'__name__':'test','game_name':'Phasmophobia (Manual)','World':object,'MultiWorld':object,'CollectionState':object,'Item':object,'ManualItem':object,'ItemClassification':NS(useful=2,progression_skip_balancing=9,filler=0),'LocationProgressType':NS(EXCLUDED=2),'Optional':Optional,'Any':Any,'Counter':Counter,'logging':logging,'re':re,'math':math,'IntEnum':IntEnum,'inspect':inspect}
from scripts.standalone_import import public_exports, load_pure_module
scope.update(public_exports('PhasmoConfig'))
def funcs(path,names):
    tree=ast.parse((root/path).read_text())
    body=[x for x in tree.body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in names]
    exec(compile(ast.Module(body=body,type_ignores=[]),str(path),'exec'),scope)
scope.update(public_exports('PhasmoShop'))
funcs('Helpers.py',{'remove_specific_item'})
funcs('hooks/Helpers.py',{'before_is_item_enabled','before_is_location_enabled'})
def enabled_location(mw, player, l):
    ans=scope['before_is_location_enabled'](mw,player,l)
    return ans if ans is not None else all(mw.opts.__dict__[o].value for c in l['category'] for o in categories.get(c,{}).get('yaml_option',[]))
scope['is_location_enabled']=enabled_location
funcs('hooks/World.py',{'before_create_regions','after_create_regions','before_create_items_all','before_create_items_filler','after_set_rules','after_fill_slot_data','after_create_item','after_create_items','after_generate_basic'})
# Run the actual bundled Manual data validator with minimal AP-independent shims.
validator=(root/'DataValidation.py').read_text().replace('from worlds.AutoWorld import World','World = object').replace('from BaseClasses import MultiWorld, ItemClassification','MultiWorld = object\nItemClassification = object').replace('from .Helpers import convert_string_to_itemclassification','def convert_string_to_itemclassification(value): raise AssertionError("Unexpected classification_count")')
ns={};exec(compile(validator,'DataValidation.py','exec'),ns)
v=ns['DataValidation'];v.game_table=game;v.item_table=items;v.item_table_with_events=items;v.location_table=locations;v.location_table_with_events=locations;v.event_table=[];v.region_table=regions
v.location_name_to_location={l['name']:l for l in locations}
ns['runGenerationDataValidation'](NS(game='Phasmophobia (Manual)'))
print('Manual static validation passed',flush=True)
# Use the actual Manual rules parser with dummy AP regions, entrances, locations, state objects.
class State:
    def __init__(self,names): self.names=Counter(names)
    def has(self,n,p,c=1): return self.names[n]>=c
    def count(self,n,p): return self.names[n]
def set_rule(l,r):l.access_rule=r
def add_rule(l,r):
    prev=l.access_rule;l.access_rule=lambda state: prev(state) and r(state)
scope.update(set_rule=set_rule,add_rule=add_rule,regionMap={**regions,'Manual':{'requires':[]}},clamp=lambda v,a,b:max(a,min(v,b)))
funcs('Rules.py',{'LogicErrorSource','construct_logic_error','infix_to_postfix','evaluate_postfix','set_rules'})
def lookup(obj,name):return obj[name]
M=scope['MAP_PREFIX'];T=scope['TROPHY_PREFIX'];G=scope['GEAR_PREFIX'];GOAL=scope['GOAL_NAME']; MAPS=scope['MAPS']
toggles=['ghost_discovery_checks','media_checks','perfect_investigation_checks','optional_objective_checks','cursed_object_checks']
class MW:
    def __init__(self,opts,seed):
        self.worlds={};self.opts=opts;self.seed=seed;self.started=[];self.completion_condition={};self.regions={};self.locs={};self.local_early_items={1:{}};self.players=1
    def get_location(self,n,p):return self.locs[n]
    def get_player_name(self,p):return f"Player {p}"
    def get_region(self,n,p):return self.regions[n]
    def push_precollected(self,item):self.started.append(item)
    def get_unfilled_locations(self,player):return [l for l in self.locs.values() if l.name!=GOAL and l.item is None]

S=scope['SOUL'];P=scope['PROGRESSIVE_DIFFICULTY'];C=scope['COIN'];SHOP=scope['SHOP_PREFIX']
DEFAULT={k:d['default'] for k,d in options_data.items()}
ITEM_IDS={i['name']:n for n,i in enumerate(items,1)}
LOC_IDS={i['name']:n for n,i in enumerate(locations,1)}
class Loc:
    def __init__(self,name):
        self.name=name;self.item=None;self.access_rule=lambda s:True;self.item_rule=lambda i:True
    def place_locked_item(self,item):
        assert self.item is None
        self.item=item
def config(values, seed=19, previous=None, check_every_gear=False, players=1, fallback=False, return_fixture=False):
    values={**DEFAULT,**values}
    opts=NS(**{k:NS(value=v) for k,v in values.items()},exclude_locations=NS(value=set()))
    mw=MW(opts,seed); mw.players=players; world=NS(options=opts,random=random.Random(seed),game='Phasmophobia (Manual)',location_name_to_id=LOC_IDS,location_table=locations)
    def create_item(name,classification=None):
        item_data=next(i for i in items if i['name']==name)
        item=NS(name=name,player=1,classification=classification,advancement=bool(classification&1) if classification is not None else item_data.get('progression',False),useful=bool(classification&2) if classification is not None else item_data.get('useful',False))
        item=scope['after_create_item'](item,world,mw,1)
        if item.classification==9:item.advancement=True
        return item
    world.create_item=create_item
    mw.worlds[1]=world
    if previous:mw.re_gen_passthrough={world.game:previous}
    scope['before_create_regions'](world,mw,1)
    enabled=scope['enabled_maps'](world);eligible=scope['eligible_maps'](opts)
    assert len(enabled)==len(set(enabled))==min(values['map_pool_size'],len(eligible))
    assert set(enabled)<=set(eligible)
    if values['exclude_large_maps']:
        assert not set(enabled) & scope['LARGE_MAPS']
        assert not set(world.phasmo_starting_maps) & scope['LARGE_MAPS']
    if values['exclude_medium_maps']:
        assert not set(enabled) & scope['MEDIUM_MAPS']
        assert not set(world.phasmo_starting_maps) & scope['MEDIUM_MAPS']
    active=[]
    for l in locations:
        ans=scope['before_is_location_enabled'](mw,1,l)
        if ans is True or (ans is None and all(values[opt] for cat in l['category'] for opt in categories.get(cat,{}).get('yaml_option',[]))):active.append(l)
    for reg in scope['regionMap']:
        mw.regions[reg]=NS(name=reg,locations=[],entrances=[])
    for l in active:
        obj=Loc(l['name']);mw.locs[l['name']]=obj;mw.regions[l['region']].locations.append(obj)
    scope['after_create_regions'](world,mw,1)
    shop=world.phasmo_shop_stock
    local_stock=[e for e in shop if not e.get("randomized")]
    random_stock=[e for e in shop if e.get("randomized")]
    shop_locs={l['name'] for l in active if l['name'].startswith(SHOP)}
    assert shop_locs=={s['location'] for s in shop}
    assert all(mw.locs[e["location"]].item is None for e in shop)
    if not values['shop_enabled']: assert not shop
    assert len(shop)==len(shop_locs)
    assert all(e['price']>0 for e in shop)
    assert all(e['item'][len(M):] in enabled and e['item'][len(M):] not in world.phasmo_starting_maps for e in local_stock if e['item'].startswith(M))
    assert all(e['item'][len(G):] in scope['randomized_gear'](opts) for e in local_stock if e['item'].startswith(G))
    assert all(e['item']!=S or values['victory_goal']==1 for e in shop)
    assert all(e['item']!=P or values['progressive_difficulty'] for e in shop)
    if previous:
        assert [e['location'] for e in shop]==[e['location'] for e in previous['phasmo_shop_stock']]
        assert [e['price'] for e in shop]==[e.get('logic_price',e['price']) for e in previous['phasmo_shop_stock']]
    assert all(e['item'][len(M):] not in scope['SMALL_MAPS'] for e in local_stock if e['item'].startswith(M))
    assert all(e['item'][len(G):] in scope['OPTIONAL_GEAR'] and e['item'][len(G):] not in ('Photo Camera','Sound Recorder') for e in local_stock if e['item'].startswith(G))
    assert all(not e.get('gate') and not e.get('difficulty_min') for e in shop)
    assert len(random_stock)<=values['shop_multiworld_slots']
    if players==1 and not previous:assert not random_stock
    assert len(shop)<=7+(2 if values['victory_goal']==1 else 0)+values['progressive_difficulty']
    potential={i['name']:i.get('count',1) for i in items if i['name']!=C and scope['before_is_item_enabled'](mw,1,i) is not False}
    potential=scope['before_create_items_all'](potential,world,mw,1)
    pool=[world.create_item(n) for n,count in potential.items() for _ in range(count)]
    scope['before_create_items_filler'](pool,world,mw,1)
    names=[i.name for i in mw.started+pool];starts=[i.name for i in mw.started]
    normal_keys=[i.name for i in pool if i.name.startswith(M) and i.name not in {e['item'] for e in shop}]
    assert mw.local_early_items[1]==({normal_keys[0]:1} if shop and normal_keys else {})
    assert Counter(names)==Counter({n:c for n,c in potential.items() if c})
    assert len(pool)<=len(mw.get_unfilled_locations(1))
    start_maps=[n[len(M):] for n in starts if n.startswith(M)]
    assert tuple(start_maps)==world.phasmo_starting_maps and len(start_maps)==min(values['starting_map_count'],len(enabled))
    assert set(start_maps)<=set(enabled)
    if values['starting_map'] in (0,2):assert set(start_maps)<=set(scope['SMALL_MAPS'])
    if values['starting_map']==2:assert start_maps[0]=='6 Tanglewood Drive'
    assert set(n for n in names if n.startswith(M))=={M+m for m in enabled}
    assert all(l['region'] not in MAPS or l['region'] in enabled for l in active)
    mode=values['victory_goal']
    trophy_locs=[l for l in active if 'Victory Contracts' in l['category']]
    assert len(trophy_locs)==(len(enabled) if mode==0 else 0)
    assert all(l['name'].endswith(scope['DIFFICULTIES'][values['victory_difficulty']]) for l in trophy_locs)
    assert not any(l['name'].startswith(('Ghost Goal - Identify ','Successful Investigation - ')) for l in active)
    assert len([l for l in active if 'Cursed Objects' in l['category']])==7*values['cursed_object_checks']
    assert len([l for l in active if 'Ghost Discoveries' in l['category']])==30*values['ghost_discovery_checks']
    assert len([l for l in active if 'Media' in l['category']])==3*len(enabled)*values['media_checks']
    actual_media=[l for l in active if 'Media' in l['category']]
    assert {l['name'] for l in actual_media}==world.phasmo_media_rolls
    if values['media_checks'] and world.phasmo_media_version==1:
        for m in enabled:
            rolled=[l for l in actual_media if l['region']==m]
            assert len(rolled)==3
            assert any('RNG Media' not in l['category'] for l in rolled),rolled
            for kind,base in scope['MEDIA_TOOLS'].items():
                allowed={scope['media_location_name'](m,e):e for e in scope['media_candidates'](m,kind,values['media_coop_checks'])}
                matches=[l for l in rolled if l['name'] in allowed]
                assert len(matches)==1,(m,kind,rolled)
                l=matches[0];e=allowed[l['name']]
                assert ('RNG Media' in l['category'])==e['rng']
                expected_tools={G+g for g in (base,)+e['extra']}
                assert {term.split(':')[0] for term in re.findall(r'\|([^|]+)\|',l['requires']) if term.startswith(G)}==expected_tools
                reduced=[M+m]+[G+g for g in (base,)+e['extra']]
                assert l['region']==m
    if not values['media_coop_checks']:
        assert not any(l['name'].endswith('dead body') for l in actual_media)
    if world.phasmo_media_version==0:
        assert {l['name'] for l in actual_media}=={m+' - '+suffix for m in enabled for suffix in scope['LEGACY_MEDIA'] if values['media_checks']}

    assert len([l for l in active if 'Perfect Investigations' in l['category']])==len(enabled)*values['perfect_investigation_checks']
    assert len([l for l in active if 'Optional Objectives' in l['category']])==2*len(enabled)*values['optional_objective_checks']
    assert sum(n.startswith(G) for n in names)==[0,14,22][values['equipment_randomization']]
    if values['equipment_randomization']!=0:
        forced = {G+'Photo Camera', G+'Sound Recorder'} if values['start_with_media_equipment'] else set()
        optional = {G+g for g in scope['OPTIONAL_GEAR']}
        assert forced <= set(starts)
        assert len(set(starts)&(optional-forced)) >= min(values['starting_optional_equipment'], len(optional-forced))
    else:
        assert not any(n.startswith(G) for n in starts)
    if values['equipment_randomization']==2:assert len(set(starts)&{G+g for g in scope['EVIDENCE_GEAR']})>=3
    assert names.count(P)==(4 if values['progressive_difficulty'] else 0)
    assert names.count(S)==world.phasmo_soul_target
    fixed=[l['place_item'][0] for l in trophy_locs]
    assert set(fixed)=={n for n in names if n.startswith(T)}
    assert len(fixed)==len(set(fixed))
    assert set(fixed)<=set(i.name for i in pool)
    # All real items are counted before locking shop/trophy placements.
    coin_supply=len(mw.get_unfilled_locations(1))-len(pool)
    assert coin_supply==world.phasmo_coin_supply
    assert sum(e['price'] for e in shop)+len(random_stock)+len(world.phasmo_excluded_ordinary)<=coin_supply
    filled=scope['after_create_items'](pool+[world.create_item(C) for _ in range(coin_supply)],world,mw,1)
    coins=[i for i in filled if i.name==C]
    extra_items=[i for i in filled if i.name==S and not i.advancement]
    extra=len(extra_items)
    budget=sum(e['price'] for e in shop)
    requested=values['extra_souls'] if mode==1 else 0
    if previous:requested=previous.get('phasmo_bonus_souls',0)
    assert extra==min(requested,max(0,coin_supply-budget-len(random_stock)-1))
    assert extra==world.phasmo_bonus_souls
    assert all(i.classification==0 and not i.advancement and not i.useful for i in extra_items)
    assert len(coins)==coin_supply-extra==world.phasmo_coin_supply
    for coin in coins:coin.advancement=(coin.classification==9)
    assert sum(c.advancement for c in coins)==budget
    assert sum(not c.advancement for c in coins)>=len(random_stock)
    progression=Counter(i.name for i in mw.started+filled if i.advancement)
    assert progression[S]==world.phasmo_soul_target
    assert Counter(i.name for i in mw.started+filled)==Counter(names+[C]*len(coins)+[S]*extra)
    world.get_item_counts=lambda *a,**k:progression
    world.item_name_to_item={i['name']:i for i in items}
    world.event_name_to_event={};world.location_table=locations;world.event_table=[];world.rules_functions_maximum_recursion=5
    scope['set_rules'](world,mw,1);scope['after_set_rules'](world,mw,1)
    expected_rng={l['name'] for l in active if scope['RNG_CATEGORIES'].intersection(l.get('category',[]))} if not previous or previous.get('phasmo_rng_filler_only') else set()
    assert world.phasmo_rng_locations==expected_rng
    assert expected_rng<=opts.exclude_locations.value
    for name in expected_rng:
        loc=mw.locs[name]
        assert loc.progress_type==scope['LocationProgressType'].EXCLUDED
        for recipient in (1,2):
            for reward in (M+'Map',G+'Tool',S,P,C,'Other progression'):
                assert not loc.item_rule(NS(name=reward,player=recipient,advancement=True,useful=False))
            assert not loc.item_rule(NS(name='Useful gear',player=recipient,advancement=False,useful=True))
            assert loc.item_rule(NS(name=C,player=recipient,advancement=False,useful=False))
            assert loc.item_rule(NS(name='Trap',player=recipient,advancement=False,useful=False))
            assert loc.item_rule(NS(name=S,player=recipient,advancement=False,useful=False))
    assert sum(not c.advancement for c in coins)+extra>=len(expected_rng)+len(random_stock)
    goal=mw.locs[GOAL]
    full=State(names+[C]*len(coins)); initial=State(starts)
    # Simulate actual Manual generate_basic placement (trophies first, then shop).
    mw.itempool=filled
    for l in trophy_locs:
        item=next(i for i in mw.itempool if i.name==l['place_item'][0])
        mw.locs[l['name']].place_locked_item(item)
        scope['remove_specific_item'](mw.itempool,item)
    scope['after_generate_basic'](world,mw,1)
    sold=[mw.locs[e['location']].item for e in local_stock]
    assert [i.name for i in sold]==[e['item'] for e in local_stock]
    assert all(i.advancement==next(n for n in items if n['name']==i.name).get('progression',False) for i in sold)
    if return_fixture == "before_random_shop_fill":
        return world,mw,dict(slot={"phasmo_shop_stock":shop})
    # Stocked fixed items were removed once. Randomized slots remain open
    # to the real AP main fill, which can place items from arbitrary worlds.
    assert all(mw.locs[e["location"]].item is None for e in random_stock)
    exported=[];fallback_coins=[]
    for n,e in enumerate(random_stock):
        loc=mw.locs[e["location"]]
        other=NS(name=G+"Salt" if n==0 else "Foreign Progression",player=2+n%max(1,players-1),advancement=True,classification=1)
        coin=next(i for i in mw.itempool if i.name==C and not i.advancement)
        assert loc.item_rule(other) and loc.item_rule(coin)
        assert not loc.item_rule(NS(name=C,player=1,advancement=True))
        assert not loc.item_rule(NS(name=M+"Test",player=1,advancement=True))
        scope['remove_specific_item'](mw.itempool,coin)
        # This fixture pairs each remote shop item with an actual local
        # filler placed in the other player's world. The alternative
        # exercises local free filler when no foreign item can fit.
        if fallback:
            loc.place_locked_item(coin);fallback_coins.append(coin)
        else:
            loc.place_locked_item(other);exported.append(coin)
    assert Counter(i.name for i in mw.itempool+sold+mw.started+exported+fallback_coins+[mw.locs[l['name']].item for l in trophy_locs])==Counter(names+[C]*len(coins)+[S]*extra)
    assert all(i.name not in {e['item'] for e in local_stock if e['item'].startswith((M,G))} for i in mw.itempool+mw.started)
    assert len(mw.itempool)==len(mw.get_unfilled_locations(1))
    revealed=scope['after_fill_slot_data'](dict(values),world,mw,1)
    published_stock=revealed["phasmo_shop_stock"]
    for offer in published_stock:
        assert offer["item"] and offer["logic_price"]>=offer["price"]
        if offer.get("randomized"):
            assert offer["remote"] != fallback
            assert offer["recipient_slot"]==mw.locs[offer["location"]].item.player
            assert offer["recipient_slot"]==1 if fallback else 2<=offer["recipient_slot"]<=max(2,players)
            assert offer["recipient_name"]==f"Player {offer['recipient_slot']}"
            assert offer["price"]==(0 if fallback else values["shop_multiworld_price"])
            assert scope['offer_status'](offer,published_stock,set(),set(),Counter({C:999,offer["item"]:1}),True)=='Buy'
    assert all(l.access_rule(full) for l in mw.locs.values()),values
    budget=sum(e['price'] for e in shop)
    sold_counts=Counter(e['item'] for e in local_stock)
    nonshop=list((Counter(names)-sold_counts).elements())
    for offer in shop:
        assert not mw.locs[offer['location']].access_rule(State(nonshop+[C]*(budget-1)))
        assert mw.locs[offer['location']].access_rule(State(starts+[C]*budget))
        assert mw.locs[offer['location']].access_rule(State(nonshop+[C]*budget))
        # Normal progress + currency is sufficient even before any purchase.
        assert scope['shop_accessible'](offer,lambda n: Counter(nonshop)[n])
    if shop:
        ordinary=[l for l in active if not l.get('victory') and not l.get('place_item') and not l['name'].startswith(SHOP)]
        assert budget<=scope['reachable_coin_capacity'](world,ordinary,shop)
    # Construct a solo route with actual parser rules and the actual
    # allocated items. First get ordinary map keys and viable gear,
    # then milestone items and the full budget, then buy the shop stock.
    normal_names=[l['name'] for l in active if not l.get('victory') and not l.get('place_item') and not l['name'].startswith(SHOP)]
    remaining=set(normal_names)
    inventory=list(starts)
    shuffled=[i.name for i in mw.itempool]
    def reachable(inv):
        st=State(inv)
        return sorted(n for n in remaining if n not in world.phasmo_excluded_ordinary and mw.locs[n].access_rule(st))
    def place(name):
        available=reachable(inventory)
        assert available, ("Forward route failed",values,inventory,name)
        remaining.remove(available[0]);inventory.append(name);shuffled.remove(name)
    for key in [n for n in shuffled if n.startswith(M)]:place(key)
    if shop:
        attainable=State(nonshop)
        viable=[l for l in active if l['name'] in remaining and l['name'] not in world.phasmo_excluded_ordinary and mw.locs[l['name']].access_rule(attainable)]
        gated={term.split(':')[0] for l in viable for term in re.findall(r'\|([^|]+)\|',l.get('requires','')) if term.startswith(G)}
        while set(shuffled)&gated:
            gear=min(set(shuffled)&gated,key=lambda n:(-len(reachable(inventory+[n])),n))
            place(gear)
        for _ in range(budget):place(C)
        for offer in published_stock:
            assert mw.locs[offer['location']].access_rule(State(inventory))
            # Client wallet and shop gate agree at every purchase, with
            # full budget and arbitrary offer ordering.
            assert scope['offer_status'](offer,published_stock,{e['id'] for e in published_stock[:published_stock.index(offer)]},set(),Counter(inventory),True)=='Buy'
            if not offer.get('remote'):inventory.append(offer['item'])
    gated={term.split(':')[0] for l in active if l['name'] in remaining and l['name'] not in world.phasmo_excluded_ordinary for term in re.findall(r'\|([^|]+)\|',l.get('requires','')) if term.startswith(G)}
    while set(shuffled)&gated:
        gear=min(set(shuffled)&gated,key=lambda n:(-len(reachable(inventory+[n])),n))
        place(gear)
    # Complete the route using only reliable slots. Reserve spare
    # coins for protected checks and do not collect those coins at all.
    assert len(reachable(inventory))==len(remaining-world.phasmo_excluded_ordinary),(values,inventory,remaining)
    assert len(remaining)==len(shuffled)
    # Fill RNG checks with optional Souls first, then spare coins. Any
    # remaining extra Souls fit in reliable slots, but we deliberately do
    # not count them for the logic proof, even when those slots are reached.
    unused_extras=extra
    for _ in remaining & world.phasmo_excluded_ordinary:
        if unused_extras:
            shuffled.remove(S)
            unused_extras-=1
        else:
            shuffled.remove(C)
    for _ in range(unused_extras):
        shuffled.remove(S)
    inventory.extend(shuffled)
    assert all(mw.locs[n].access_rule(State(inventory)) for n in normal_names)
    if mode==0:
        for l in trophy_locs:assert mw.locs[l['name']].access_rule(State(inventory))
        inventory.extend(fixed)
    assert goal.access_rule(State(inventory)),values
    assert mw.locs[start_maps[0]+' - Collect the bone'].access_rule(initial)
    if values['optional_objective_checks']:assert mw.locs[start_maps[0]+' - Complete one optional objective'].access_rule(initial)
    assert not goal.access_rule(initial)
    slot=revealed
    target=slot['phasmo_goal_target']
    if mode==0:
        assert target==min(values['maps_required'],len(enabled))
        assert not goal.access_rule(State(fixed[:target-1]))
        assert goal.access_rule(State(fixed[:target]))
        if target>1:assert not goal.access_rule(State([fixed[0]]*target))
        perfect = values['victory_perfect_investigation']
        gear = list(scope['perfect_victory_gear'](values['equipment_randomization'])) if perfect else []
        level = values['victory_difficulty'] if values['progressive_difficulty'] else 0
        assert ('Perfect investigations' in slot['phasmo_goal_description']) == bool(perfect)
        for l in trophy_locs:
            key=M+l['region']; required=[key]+[P]*level+gear
            rule=mw.locs[l['name']].access_rule
            client=lambda inventory:scope['actual_location_accessible'](l,slot,Counter(inventory))
            assert rule(State(required)) and client(required)
            for missing in set(required):
                incomplete=required.copy();incomplete.remove(missing)
                assert not rule(State(incomplete)) and not client(incomplete), (l,missing,values)
    else:
        assert 1<=target<=values['souls_required']
        assert slot['phasmo_bonus_souls']==extra
        assert slot['phasmo_shop_coin_supply']==len(coins)
        assert not goal.access_rule(State([S]*(target-1)))
        assert goal.access_rule(State([S]*target))
        assert scope['goal_progress'](slot,Counter({S:target}))==(target,target)
    assert not mw.completion_condition[1](full)
    assert mw.completion_condition[1](State(['__Victory__']))
    if check_every_gear:
        gear_names={G+g for g in scope['OBJECTIVE_GEAR']}
        for l in active:
            if l['name'].endswith(' - Complete all 3 optional objectives') or l['name'].endswith(' - Earn the Perfect Investigation bonus'):
                for gear in gear_names:
                    reduced=[n for n in names if n!=gear]
                    assert mw.locs[l['name']].access_rule(State(reduced))==(gear not in names), (l,gear,values)
                    assert scope['actual_location_accessible'](l,slot,Counter(reduced))==(gear not in names)
            if not l.get('victory') and not l['name'].startswith(SHOP):
                assert scope['actual_location_accessible'](l,slot,Counter(names)),(l,slot)
    # No purchase location consumes a random slot or contains somebody else's progression.
    result=dict(protected=len(expected_rng),checks=len(active)-1-len(shop),fixed=len(fixed),shop=len(shop),filler=coin_supply,coins=len(coins),extra=extra,starts=starts,pool=enabled,slot=slot)
    return (world,mw,result) if return_fixture else result


if __name__ == '__main__':
    result=config({},check_every_gear=True)
    assert result['slot']['progressive_difficulty'] and result['slot']['phasmo_goal_target']==5
    assert 37<=result['protected']<=57 and result['checks']==117 and result['fixed']==10 and result['filler']==86+result['shop'] and 0<result['shop']<=8,result
    print(f"Default: 117 ordinary checks, 10 fixed trophies, 107 randomized checks, {result['filler']} Phasmocoin, {result['shop']} unique shop offers.",flush=True)
    restored=config({},seed=991,previous=result['slot'],check_every_gear=True)
    assert restored['pool']==result['pool'] and restored['starts']==result['starts']
    assert restored['slot']['phasmo_shop_stock']==result['slot']['phasmo_shop_stock']
    assert restored['slot']['phasmo_media_rolls']==result['slot']['phasmo_media_rolls']
    assert result['pool']!=config({},seed=99)['pool']
    multi=config({},players=2,check_every_gear=True)
    assert sum(e.get("remote",False) for e in multi['slot']['phasmo_shop_stock'])==2
    assert multi['shop']<=8 and multi['filler']==86+multi['shop']
    fallback_result=config({},players=2,fallback=True,check_every_gear=True)
    assert sum(e.get("randomized",False) and e['price']==0 for e in fallback_result['slot']['phasmo_shop_stock'])==sum(bool(e.get('randomized')) for e in fallback_result['slot']['phasmo_shop_stock'])
    # Simulated single-slot tracker must restore same multiplayer listing plan.
    restored_multi=config({},players=1,previous=multi['slot'],seed=999)
    assert restored_multi['slot']['phasmo_shop_stock']==multi['slot']['phasmo_shop_stock']
    assert not any(e.get('randomized') for e in config({'shop_multiworld_slots':0},players=2)['slot']['phasmo_shop_stock'])
    no_shop=config({'shop_enabled':0},seed=19)
    assert no_shop['filler']==86 and no_shop['shop']==0
    # Test all goal/equipment/starting strategies, restrictions, extreme pool sizes,
    # progressive difficulty and toggled check groups, plus randomized combinations.
    cases=0; soul_sizes=set();difficulty_sizes=set()
    for mode,start,goal,restricted,pool_size,progressive in product(range(3),range(3),range(2),[0,1],[1,5,17],[0,1]):
        opts={**dict.fromkeys(toggles,cases%2),'equipment_randomization':mode,'starting_map':start,'victory_goal':goal,'restricted_maps':restricted,'map_pool_size':pool_size,'starting_map_count':5 if cases%2==0 else 1,'starting_optional_equipment':0 if cases%2==0 else 14,'maps_required':17,'souls_required':50,'victory_difficulty':cases%5,'progressive_difficulty':progressive}
        result=config(opts,seed=cases,check_every_gear=cases%13==0)
        if goal==1:soul_sizes.add(sum(e['item']==S for e in result['slot']['phasmo_shop_stock']))
        if progressive:difficulty_sizes.add(sum(e['item']==P for e in result['slot']['phasmo_shop_stock']))
        cases+=1
    r=random.Random(166)
    for n in range(180):
        options={**{k:r.randrange(2) for k in toggles},'equipment_randomization':r.randrange(3),'starting_map':r.randrange(3),'victory_goal':r.randrange(2),'restricted_maps':r.randrange(2),'map_pool_size':r.randint(1,17),'starting_map_count':r.randint(1,5),'starting_optional_equipment':r.randint(0,14),'maps_required':r.randint(1,17),'souls_required':r.randint(1,50),'extra_souls':r.randint(0,50),'media_coop_checks':r.randrange(2),'victory_difficulty':r.randrange(5),'progressive_difficulty':r.randrange(2),'shop_enabled':r.randrange(2),'shop_map_price':r.randint(1,50),'shop_equipment_price':r.randint(1,50),'shop_soul_price':r.randint(1,50),'shop_difficulty_price':r.randint(1,50)}
        config(options,seed=n,check_every_gear=n%11==0,players=2 if n%2 else 1,fallback=n%3==0)
        cases+=1
    assert soul_sizes<= {0,1,2} and difficulty_sizes=={0,1}
    for goal,progressive,gear_mode,pool_size,checks in product(range(2),range(2),range(3),[1,10],product(range(2),repeat=5)):
        opts={**dict(zip(toggles,checks)),'victory_goal':goal,'progressive_difficulty':progressive,'equipment_randomization':gear_mode,'map_pool_size':pool_size,'starting_map_count':1,'starting_optional_equipment':0,'souls_required':50,'maps_required':17,'victory_difficulty':cases%5}
        config(opts,seed=cases,check_every_gear=cases%29==0)
        cases+=1
    shop_counts=Counter()
    for seed in range(100):
        cfg=config({},seed=seed,check_every_gear=seed%10==0)
        shop_counts[cfg['shop']]+=1
        assert cfg['filler']==86+cfg['shop']
        cfg=config({'victory_goal':1,'progressive_difficulty':1},seed=seed,check_every_gear=seed%10==0)
        assert cfg['filler']==71+cfg['shop']  # 90 - 15 Souls - 4 difficulty tiers
        cases+=2
    # Test full pool caps and exact exclusion of starts, locations, rewards,
    # media rolls and stock in both goals and starting modes. Also replay using
    # a different random seed to exercise tracker stability.
    assert set(scope['SMALL_MAPS']) | scope['MEDIUM_MAPS'] | scope['LARGE_MAPS'] == set(MAPS)
    assert len(scope['SMALL_MAPS'])==9 and len(scope['MEDIUM_MAPS'])==6 and len(scope['LARGE_MAPS'])==2
    for (large, medium), restricted, start, goal, pool_size in product(((1,0),(0,1),(1,1)),(0,1),range(3),range(2),(1,10,17)):
        opts=dict(exclude_large_maps=bool(large),exclude_medium_maps=bool(medium),restricted_maps=restricted,starting_map=start,
                  victory_goal=goal,map_pool_size=pool_size,starting_map_count=5,maps_required=17)
        world,mw,cfg=config(opts,seed=cases,players=1+cases%4,return_fixture=True)
        excluded=(scope['LARGE_MAPS'] if large else set()) | (scope['MEDIUM_MAPS'] if medium else set())
        if not restricted:excluded|={m for m in MAPS if m.endswith(' Restricted')}
        cap=len(MAPS)-len(excluded)
        assert len(cfg['pool'])==min(pool_size,cap)
        assert not set(cfg['pool']) & excluded
        assert not any(n.startswith(tuple(m+' - ' for m in excluded)) for n in mw.locs)
        assert not any(e['item'] in {M+m for m in excluded} for e in cfg['slot']['phasmo_shop_stock'])
        bad_items={p+m for p in (M,T) for m in excluded}
        assert not any(i.name in bad_items for i in mw.started+mw.itempool)
        assert not any(l.item and l.item.name in bad_items for l in mw.locs.values())
        assert not any(n.startswith(tuple(m+' - ' for m in excluded)) for n in cfg['slot']['phasmo_media_rolls'])
        if pool_size==17:
            assert set(cfg['pool'])==set(MAPS)-excluded
        if large and medium:
            assert set(cfg['pool'])<=set(scope['SMALL_MAPS'])
        restored=config(opts,seed=cases+1000,players=1+cases%4,previous=cfg['slot'])
        assert restored['pool']==cfg['pool'] and restored['starts']==cfg['starts']
        assert restored['slot']['phasmo_media_rolls']==cfg['slot']['phasmo_media_rolls']
        cases+=2
    print('Map-size exclusions: 216 generation/replay cases passed (both goals, restrictions, starts, pool caps).',flush=True)
    print('Default stock size distribution across 100 seeds:',dict(sorted(shop_counts.items())),flush=True)
    multi_counts=Counter()
    for seed in range(100):
        cfg=config({},players=2,seed=seed,check_every_gear=seed%10==0,fallback=seed%4==0)
        assert sum(e.get('randomized',False) for e in cfg['slot']['phasmo_shop_stock'])==2
        multi_counts[sum(e.get('randomized',False) for e in cfg['slot']['phasmo_shop_stock'])]+=1
        assert cfg['filler']==86+cfg['shop']
        cfg=config({'victory_goal':1,'progressive_difficulty':1,'shop_multiworld_slots':3},players=3,seed=seed,check_every_gear=seed%10==0,fallback=seed%4==1)
        assert cfg['filler']==71+cfg['shop']
        cases+=2
    print('Default network listing distribution:',dict(sorted(multi_counts.items())),flush=True)
    # Verify the default Soul playtest separately, without Progressive Difficulty.
    soul_stock={1:Counter(),2:Counter()}
    for seed in range(24):
        for players in (1,2):
            cfg=config({'victory_goal':1,'progressive_difficulty':0},seed=seed,players=players,check_every_gear=seed%6==0)
            assert 37<=cfg['protected']<=57 and cfg['slot']['phasmo_goal_target']==15 and cfg['extra']==10
            assert cfg['shop']>=4, cfg
            if players==2:
                assert sum(e.get('randomized',False) for e in cfg['slot']['phasmo_shop_stock'])==2
            soul_stock[players][sum(e['item']==S for e in cfg['slot']['phasmo_shop_stock'])]+=1
            cases+=1
    assert all(set(counts)<= {0,1,2} and any(k>0 for k in counts) for counts in soul_stock.values())
    print('Default Soul shop stock (number of Souls for sale):',soul_stock,flush=True)
    # Extreme requested counts, both goals, enabled/disabled RNG checks, and
    # shop fallback, including exact restore of new and old seed slot data.
    for extra_count,goal,rng,shop,players in product((0,1,10,50),range(2),range(2),range(2),(1,2)):
        cfg=config({'victory_goal':goal,'extra_souls':extra_count,'ghost_discovery_checks':rng,'cursed_object_checks':rng,'shop_enabled':shop},seed=cases,players=players,fallback=cases%2==0)
        assert 0<=cfg['extra']<=extra_count
        if not goal:assert cfg['extra']==0
        if not shop and goal and rng:assert cfg['extra']==extra_count
        cases+=1
    new=config({'victory_goal':1,'extra_souls':10},seed=19,players=2)
    assert new['extra']==10
    replay=config({'victory_goal':1,'extra_souls':10},previous=new['slot'],seed=123,players=1)
    assert replay['extra']==new['extra']
    old_slot={k:v for k,v in new['slot'].items() if k not in ('extra_souls','phasmo_bonus_souls')}
    old=config({'victory_goal':1},previous=old_slot,seed=123,players=1)
    assert old['extra']==0
    # The full catalog is static, unique and map-correct; demonstrate all
    # ordinary/coop candidates are reachable in the dice pool over many rolls.
    expected={loc['name']:loc for loc in scope['media_locations']()}
    assert len(expected)==sum(len(scope['media_candidates'](m,k,True)) for m in MAPS for k in scope['MEDIA_TOOLS'])
    assert {l['name']:l for l in locations if l['name'] in expected}==expected
    for coop in (False,True):
        seen=set()
        base=NS(options=NS(media_checks=NS(value=1),media_coop_checks=NS(value=coop)),phasmo_map_pool=MAPS)
        for seed in range(1500):
            base.random=random.Random(seed)
            scope['choose_media'](base)
            assert len(base.phasmo_media_rolls)==3*len(MAPS)
            seen.update(base.phasmo_media_rolls)
        allowed={scope['media_location_name'](m,e) for m in MAPS for k in scope['MEDIA_TOOLS'] for e in scope['media_candidates'](m,k,coop)}
        assert seen==allowed, (coop,allowed-seen)
    legacy={k:v for k,v in new['slot'].items() if k not in ('phasmo_media_rolls','phasmo_media_version')}
    legacy['phasmo_excluded_ordinary']=[n for n in legacy['phasmo_excluded_ordinary'] if n not in new['slot']['phasmo_media_rolls']]
    legacy_result=config({'victory_goal':1,'extra_souls':10},previous=legacy,seed=123,players=1)
    assert legacy_result['slot']['phasmo_media_version']==0
    assert len(legacy_result['slot']['phasmo_media_rolls'])==30
    shop_regression=Counter()
    for seed in range(40):
        cfg=config({'victory_goal':1,'progressive_difficulty':0},seed=seed,players=2,fallback=seed%3==0)
        assert cfg['shop']>=4
        assert sum(e.get('randomized',False) for e in cfg['slot']['phasmo_shop_stock'])==2
        shop_regression[cfg['shop']]+=1
        cases+=1
        # Higher custom prices remain honored; a small budget can shrink stock.
        pricey=config({'victory_goal':1,'shop_map_price':12,'shop_equipment_price':8,'shop_soul_price':15,'shop_difficulty_price':12,'shop_multiworld_price':8},seed=seed,players=2)
        assert all(e['logic_price']==8 for e in pricey['slot']['phasmo_shop_stock'] if e.get('randomized'))
        cases+=1
    print('Default two-player Soul mode: total shop listings',dict(sorted(shop_regression.items())),flush=True)
    larger=Counter()
    for players,slots,seed in product((3,4,5),(2,3),range(20)):
        cfg=config({'victory_goal':1,'progressive_difficulty':0,'shop_multiworld_slots':slots},seed=seed,players=players,fallback=seed%4==0)
        assert sum(e.get('randomized',False) for e in cfg['slot']['phasmo_shop_stock'])==slots
        assert cfg['shop']>=4
        larger[players,slots,cfg['shop']]+=1
        cases+=1
    print('3–5 player room shop distribution:',dict(sorted(larger.items())),flush=True)
    for eq,difficulty,progressive,media,perfect,goal in product(range(3),range(5),range(2),range(2),range(2),range(2)):
        opts=dict(equipment_randomization=eq,victory_difficulty=difficulty,progressive_difficulty=progressive,start_with_media_equipment=media,victory_perfect_investigation=perfect,victory_goal=goal,starting_optional_equipment=cases%15,map_pool_size=[1,5,10,17][cases%4],optional_objective_checks=cases%2,media_checks=(cases//2)%2,perfect_investigation_checks=(cases//3)%2,shop_enabled=(cases//4)%2)
        config(opts,seed=cases,check_every_gear=True);cases+=1
    print(f'{cases} varied option/seed configurations passed; all-hour shop and randomized foreign/free-fallback stock verified.',flush=True)

    # Client wallet, one-time purchases, pending reservation, inventory, and goal tests.
    stock=[dict(id=1,location=SHOP+M+'Test',item=M+'Test',price=12),
           dict(id=2,location=SHOP+G+'Salt',item=G+'Salt',price=8),
           dict(id=3,location=SHOP+S+' 1',item=S,price=15),
           dict(id=4,location=SHOP+P,item=P,price=12)]
    counts=Counter({C:20})
    status=scope['offer_status'];bal=scope['balance'];spent=scope['spent_coins']
    assert bal(stock,set(),set(),counts)==20
    assert status(stock[0],stock,set(),set(),counts,True)=='Buy'
    assert status(stock[0],stock,set(),set(),Counter({C:10}),True)=='Need 2 more'
    assert status(stock[0],stock,set(),{1},counts,True)=='Pending'
    assert bal(stock,set(),{1},counts)==8
    assert status(stock[1],stock,set(),{1},counts,True)=='Buy'
    assert status(stock[2],stock,set(),{1},counts,True)=='Need 7 more'
    assert bal(stock,{1},set(),counts)==8
    assert spent(stock,{1},{1})==12 # acknowledgement never double charges
    assert status(stock[0],stock,{1},set(),counts,True)=='Purchased'
    assert status(stock[1],stock,set(),set(),Counter({C:20,G+'Salt':1}),True)=='Already owned'
    assert status(stock[3],stock,set(),set(),Counter({C:20,P:3}),True)=='Buy'
    assert status(stock[3],stock,set(),set(),Counter({C:20,P:4}),True)=='All unlocked'
    late={**stock[3],'gate':{'items':[M+'A',M+'B'], 'mode':'distinct','count':2},'difficulty_min':2}
    assert status(late,[late],set(),set(),Counter({C:100}),True)=='Locked (0/2)'
    assert status(late,[late],set(),set(),Counter({C:100,M+'A':1,M+'B':1}),True)=='Need Professional'
    assert status(late,[late],set(),set(),Counter({C:100,M+'A':1,M+'B':1,P:2}),True)=='Buy'
    assert status(stock[2],stock,set(),set(),Counter({C:20,S:14}),False)=='Syncing'
    assert scope['goal_progress']({'victory_goal':1,'phasmo_goal_target':15},Counter({S:14}))==(14,15)
    assert scope['goal_progress']({'victory_goal':1,'phasmo_goal_target':15},Counter({S:15}))==(15,15)
    for n,d in enumerate(scope['DIFFICULTIES']):assert scope['unlocked_difficulty']({'progressive_difficulty':True},Counter({P:n}))==d
    assert scope['unlocked_difficulty']({'progressive_difficulty':False},Counter()) is None
    # Exercise actual ManualContext purchase and goal methods against a stand-in network context.
    client=load_pure_module('client.session').PhasmoSessionMixin()
    client.game='Phasmophobia (Manual)';client.server=True;client.phasmo_ready=True;client.slot=1
    client.phasmo_shop_stock=stock;client.phasmo_shop_checked=set();client.phasmo_shop_pending=set()
    client.locations_checked=set();client.manual_pending_checks=set();client.missing_locations={1,2,3,4};client.checked_locations=set()
    client.location_names_to_id={e['location']:e['id'] for e in stock}
    client.item_names_to_id={C:1,S:2,P:3,M+'Test':4,G+'Salt':5}
    client.items_received=[NS(item=1) for _ in range(20)]
    client.phasmo_slot_data={'victory_goal':1,'phasmo_goal_target':15}
    assert client.phasmo_buy(1)
    assert not client.phasmo_buy(1)
    assert client.phasmo_buy(2)
    assert not client.phasmo_buy(3) and not client.phasmo_buy(4)
    assert client.locations_checked==set() and client.manual_pending_checks=={1,2} and client.phasmo_shop_pending=={1,2}
    assert not client.phasmo_goal_met()
    client.phasmo_acknowledge([1])
    assert client.phasmo_shop_checked=={1} and client.phasmo_shop_pending=={2}
    client.items_received += [NS(item=5,player=2,location=2)]
    client.phasmo_acknowledge()
    assert client.phasmo_shop_pending=={2} # another player's item must not be treated as a receipt
    client.items_received += [NS(item=5,player=1,location=2)]
    client.phasmo_acknowledge()
    assert client.phasmo_shop_checked=={1,2} and not client.phasmo_shop_pending
    assert bal(stock,client.phasmo_shop_checked,client.phasmo_shop_pending,client.phasmo_counts())==0
    client.phasmo_shop_checked=set();client.phasmo_acknowledge([1,2])
    assert bal(stock,client.phasmo_shop_checked,set(),client.phasmo_counts())==0
    client.items_received += [NS(item=2,flags=1) for _ in range(9)] + [NS(item=2,flags=0) for _ in range(6)]
    assert client.phasmo_goal_met()
    client.phasmo_ready=False;assert not client.phasmo_buy(3)
    print('Wallet, purchase guards, acknowledgement accounting, restored stock, Soul victory and difficulty state passed.')
