"""Practice-seed replay, reachable progression and real check/trophy tests."""
import asyncio
import random
from collections import Counter
from scripts.standalone_import import load_pure_module
D=load_pure_module('journal.demo_plan')
C=load_pure_module('journal.catalog')
K=load_pure_module('logic.constants')
R=load_pure_module('logic.requirements')
W=load_pure_module('shop.wallet')
J=load_pure_module('journal.session')

def simulate(plan):
    slot,active,starts,checked,placements,_=plan
    counts=Counter(starts)
    shop=slot['phasmo_shop_stock']
    stock_ids={e['id'] for e in shop}
    assert set(placements)|stock_ids|checked==active
    assert not set(placements)&stock_ids
    assert all(sum('Media' in C.LOCATIONS[C.LOCATION_NAMES[i]]['category'] and C.LOCATIONS[C.LOCATION_NAMES[i]]['region']==m for i in active)==3 for m in slot['phasmo_map_pool'])
    for i,name in placements.items():
        row=C.LOCATIONS[C.LOCATION_NAMES[i]]
        if set(row['category']) & K.RNG_CATEGORIES:
            assert name in (K.COIN,K.SOUL)
        if 'Victory Contracts' in row['category']:
            assert name == K.TROPHY_PREFIX+row['region']
    for e in shop:
        if e.get('remote'):continue
        if e['item'].startswith((K.MAP_PREFIX,K.GEAR_PREFIX)):
            assert not counts[e['item']] and e['item'] not in placements.values()
    # Claim all initially/currently accessible checks and affordable purchases
    # in a deterministic arbitrary order, not the route that created the plan.
    remaining=set(active)-checked
    paid=set()
    while remaining:
        progressed=False
        for i in sorted(remaining-stock_ids):
            if R.actual_location_accessible(C.LOCATIONS[C.LOCATION_NAMES[i]],slot,counts):
                counts[placements[i]]+=1
                remaining.remove(i);progressed=True
        for e in reversed(shop):
            i=e['id']
            if i in remaining and W.offer_status(e,shop,paid,set(),counts,True)=='Buy':
                if not e.get('remote'):counts[e['item']]+=1
                paid.add(i);remaining.remove(i);progressed=True
        if not progressed:raise AssertionError((slot['victory_goal'],plan[-1],len(remaining)))
    assert all(counts[K.MAP_PREFIX+m]==1 for m in slot['phasmo_map_pool'])
    assert all(counts[K.GEAR_PREFIX+g]==1 for g in K.OPTIONAL_GEAR)
    assert counts[K.PROGRESSIVE_DIFFICULTY]==K.DIFFICULTY_UNLOCKS
    assert counts[K.COIN]>=sum(e['price'] for e in shop)
    if slot['victory_goal']==K.MAP_GOAL:
        assert all(counts[K.TROPHY_PREFIX+m]==1 for m in slot['phasmo_map_pool'])
        assert counts[K.SOUL]==0
    else:
        assert counts[K.SOUL]>=slot['phasmo_goal_target']
        assert not any(n.startswith(K.TROPHY_PREFIX) for n in counts)

async def play():
    j=J.Journal()
    await j.demo('maps',19)
    snap=j.snapshot()
    contracts=[r for r in snap['checks'] if 'Victory Contracts' in r['categories']]
    assert len(contracts)==len(snap['maps']) and all(r['title']=='Perfect investigation on Nightmare' for r in contracts)
    assert snap['goal']['progress']==0 and snap['difficulty']=='Amateur'
    contract=next(r for r in contracts if r['map'] in j.phasmo_slot_data['phasmo_starting_maps'])
    try:await j.perform('check',contract['id'])
    except ValueError:pass
    else:raise AssertionError('Difficulty/gear gate bypassed')
    # Collect legal practice rewards (including shop) using the client itself.
    while not j.phasmo_goal_met():
        snap=j.snapshot()
        valid=[r for r in snap['checks'] if r['accessible'] and not r['checked'] and not r['pending']]
        buys=[e for e in snap['shop'] if e['status']=='Buy']
        if valid:await j.perform('check',valid[0]['id'])
        elif buys:await j.perform('buy',buys[0]['id'])
        else:raise AssertionError('No accessible checks or purchases')
    trophy=next(r for r in j.snapshot()['checks'] if 'Victory Contracts' in r['categories'] and r['checked'])
    n=j.snapshot()['goal']['progress']
    try:await j.perform('check',trophy['id'])
    except ValueError:pass
    else:raise AssertionError('Repeat trophy accepted')
    assert j.snapshot()['goal']['progress']==n
    await j.perform('goal')
    assert j.goal_sent
    old_seed=j.demo_seed
    await j.reroll_demo('souls')
    s=j.snapshot()
    assert s['demo_seed']!=old_seed and not s['goal']['sent'] and s['goal']['progress']==0
    assert all('Victory Contracts' not in r['categories'] for r in s['checks'])
    assert not j.checked_locations
    await j.disconnect()
    try:await j.reroll_demo('maps')
    except ValueError:pass
    else:raise AssertionError('Offline reroll accepted')


async def live_contract():
    # Exercise the actual live check path with perfect and ordinary contracts,
    # including a non-default selected difficulty and server trophy receipt.
    for perfect,difficulty in [(True,3),(False,1)]:
        slot,active,starts,_,_,_=D.fresh('maps',91)
        slot['victory_perfect_investigation']=perfect
        slot['victory_difficulty']=difficulty
        active=D._active(slot)
        j=J.Journal()
        j.mode='live'
        j.apply_connected(dict(slot_data=slot,slot=1,checked_locations=[],missing_locations=list(active)))
        packets=[]
        async def send(*args):packets.extend(args)
        j.send=send
        await j.received(dict(index=0,items=[dict(item=C.ITEM_IDS[n],location=-2,player=0,flags=0) for n in starts]))
        s=j.snapshot()
        row=next(x for x in s['checks'] if x['map'] in slot['phasmo_starting_maps'] and 'Victory Contracts' in x['categories'])
        title=('Perfect investigation on ' if perfect else 'Win on ')+K.DIFFICULTIES[difficulty]
        assert row['title']==title and not row['accessible']
        assert K.DIFFICULTIES[difficulty]+' Wins' in row['categories']
        try:await j.perform('check',row['id'])
        except ValueError:pass
        else:raise AssertionError('Live difficulty gate bypassed')
        j.items_received.extend(j.item(K.GEAR_PREFIX+g) for g in K.OPTIONAL_GEAR)
        j.items_received.extend(j.item(K.PROGRESSIVE_DIFFICULTY) for _ in range(difficulty))
        assert next(x for x in j.snapshot()['checks'] if x['id']==row['id'])['accessible']
        await j.perform('check',row['id'])
        assert packets==[dict(cmd='LocationChecks',locations=[row['id']])]
        assert j.snapshot()['goal']['progress']==0
        try:await j.perform('check',row['id'])
        except ValueError:pass
        else:raise AssertionError('Pending live check duplicated')
        await j.received(dict(index=len(j.items_received),items=[dict(item=C.ITEM_IDS[K.TROPHY_PREFIX+row['map']],location=row['id'],player=1,flags=1)]))
        assert j.snapshot()['goal']['progress']==1
        j.acknowledge([row['id']])
        assert next(x for x in j.snapshot()['checks'] if x['id']==row['id'])['checked']

async def early_objectives():
    # Separate the exact claim permission from shared reachability, on every
    # enabled map. Other checks (including perfect map trophies) must not inherit it.
    for goal in ('maps', 'souls'):
        j=J.Journal()
        await j.demo(goal,19)
        rows=j.snapshot()['checks']
        candidates=[r for r in rows if r['title']=='Complete all 3 optional objectives']
        assert len(candidates)==len(j.phasmo_slot_data['phasmo_map_pool'])
        for r in rows:
            assert r['can_submit']==(r['accessible'] or (
                r['title']=='Complete all 3 optional objectives'
                and bool(j.phasmo_counts()[K.MAP_PREFIX+r['map']])))
        early=next(r for r in candidates if r['can_submit'] and not r['accessible'])
        # The underlying generation rule remains closed.
        assert not R.actual_location_accessible(C.LOCATIONS[early['name']],j.phasmo_slot_data,j.phasmo_counts())
        # Pending checks are still rejected before any receipt or reward.
        j.manual_pending_checks.add(early['id'])
        try:await j.perform('check',early['id'])
        except ValueError:pass
        else:raise AssertionError('Pending all-three check accepted')
        j.manual_pending_checks.remove(early['id'])
        await j.perform('check',early['id'])
        assert early['id'] in j.checked_locations
        await j.disconnect()
        assert not j.journal_can_submit(early['name'])

def main():
    simulate(D.showcase())
    for goal in ('maps','souls'):
        maps=set();starts=set();media=set();shop=set()
        for seed in range(100):
            p=D.fresh(goal,seed)
            if seed<5:assert p==D.fresh(goal,seed)
            simulate(p)
            maps.add(tuple(p[0]['phasmo_map_pool']))
            starts.add(tuple(p[0]['phasmo_starting_maps']))
            media.add(tuple(p[0]['phasmo_media_rolls']))
            shop.add(tuple(e['item'] for e in p[0]['phasmo_shop_stock']))
        assert min(map(len,(maps,starts,media,shop)))>10
        print(f'{goal}: 100 seeds have valid reachable rewards, varied maps, media, gear and shop',flush=True)
    asyncio.run(play())
    asyncio.run(live_contract())
    asyncio.run(early_objectives())
    print('PASS: showcase, 200 simulated seeds, deterministic replay, map trophies, full demo victory, reroll reset and offline guard.')

if __name__=='__main__':main()
