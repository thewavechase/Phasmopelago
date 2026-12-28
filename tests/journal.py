"""Journal smoke tests: actual HTTP, mock AP socket, shared gameplay and options."""
import asyncio
import json
import re
import struct
import tempfile
import urllib.request
import urllib.error
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
from types import SimpleNamespace
from scripts.standalone_import import load_pure_module

J=load_pure_module('journal.session')
Y=load_pure_module('journal.yaml_editor')
S=load_pure_module('journal.server')
C=load_pure_module('journal.catalog')
K=load_pure_module('logic.constants')
P=load_pure_module('journal.preferences')

async def until(condition):
    for _ in range(200):
        if condition():
            return
        await asyncio.sleep(.025)
    raise AssertionError('Timed out')

async def main():
    import websockets
    assert J.address_for('12345')=='wss://archipelago.gg:12345'
    assert J.address_for(' 38281 ')=='wss://archipelago.gg:38281'
    assert J.address_for('archipelago.gg:12345')=='wss://archipelago.gg:12345'
    assert J.address_for('ws://localhost:38281')=='ws://localhost:38281'
    assert J.address_for('custom.example:12345')=='wss://custom.example:12345'
    assert J.address_for('localhost:38281')=='ws://localhost:38281'
    for bad in ('0','65536','123456','ws://localhost:0'):
        try:J.address_for(bad)
        except ValueError:pass
        else:raise AssertionError('Invalid port accepted')
    journal=J.Journal()
    await journal.demo()
    state=journal.snapshot()
    assert state['coin']['balance']==18 and state['goal']['progress']==4
    assert state['difficulty']=='Intermediate'
    assert len(state['maps'])==10
    assert len(state['checks'])==107
    assert sum(x['unlocked'] for x in state['maps'])==3
    for m in state['maps']:
        assert sum('Media' in x['categories'] for x in state['checks'] if x['map']==m['name'])==3
    locked=next(x for x in state['checks'] if not x['can_submit'] and not x['checked'])
    try: await journal.perform('check',locked['id'])
    except ValueError: pass
    else: raise AssertionError('Locked check accepted')
    local=next(x for x in state['shop'] if x['item']=='Soul')
    remote=next(x for x in state['shop'] if x.get('remote'))
    try: await journal.perform('check',local['id'])
    except ValueError: pass
    else: raise AssertionError('Shop bypass accepted')
    await journal.perform('buy',local['id'])
    assert journal.snapshot()['coin']['balance']==10
    assert journal.snapshot()['goal']['progress']==5
    await journal.perform('buy',remote['id'])
    assert journal.snapshot()['coin']['balance']==6
    assert journal.snapshot()['goal']['progress']==5
    # A paid/malformed own-coin offer cannot be purchased even if it
    # bypasses the UI, and only the exact free local filler is auto-claimed.
    other=next(e for e in journal.phasmo_shop_stock if e.get('remote') and e['id']!=remote['id'])
    saved_offer=dict(other)
    other.update(item=K.COIN,remote=False,recipient_slot=journal.slot,advancement=False)
    assert not J.free_coin_fallback(other,journal.slot)
    assert not journal.phasmo_buy(other['id'])
    assert all(e['id']!=other['id'] for e in journal.snapshot()['shop'])
    other.update(price=0)
    assert J.free_coin_fallback(other,journal.slot)
    assert not J.free_coin_fallback(dict(other,advancement=True),journal.slot)
    assert not J.free_coin_fallback(dict(other,recipient_slot=2),journal.slot)
    assert not J.local_coin_offer(dict(other,remote=True,recipient_slot=2))
    other.clear();other.update(saved_offer)
    try: await journal.perform('buy',remote['id'])
    except ValueError: pass
    else: raise AssertionError('Duplicate purchase accepted')
    try: await journal.perform('goal')
    except ValueError: pass
    else: raise AssertionError('Premature victory accepted')
    # Verify YAML export and starting defaults match current real options.
    doc=Y.defaults(); assert doc[K.GAME_NAME]['start_with_media_equipment']
    assert doc[K.GAME_NAME]['victory_perfect_investigation']
    assert doc[K.GAME_NAME]['progressive_difficulty'] and doc[K.GAME_NAME]['maps_required']==5
    assert doc[K.GAME_NAME]['victory_difficulty']=='nightmare'
    assert doc[K.GAME_NAME]['exclude_large_maps'] is False
    assert doc[K.GAME_NAME]['exclude_medium_maps'] is False
    assert Y.load_yaml(Y.dump_yaml(doc))==doc
    old_doc=Y.defaults();del old_doc[K.GAME_NAME]['exclude_large_maps'];del old_doc[K.GAME_NAME]['exclude_medium_maps']
    import yaml
    assert Y.load_yaml(yaml.safe_dump(old_doc))[K.GAME_NAME]['exclude_large_maps'] is False
    assert Y.load_yaml(yaml.safe_dump(old_doc))[K.GAME_NAME]['exclude_medium_maps'] is False
    doc[K.GAME_NAME]['exclude_large_maps']=True
    doc[K.GAME_NAME]['exclude_medium_maps']=True
    doc[K.GAME_NAME]['victory_goal']='souls';doc[K.GAME_NAME]['souls_required']=22
    doc['requires']={'version':'0.6.8'};doc[K.GAME_NAME]['local_items']=['Soul']
    assert Y.load_yaml(Y.dump_yaml(doc))==doc
    # Real local HTTP routing and guard.
    prefs_dir=tempfile.TemporaryDirectory()
    prefs_path=Path(prefs_dir.name)/'settings.json'
    server,url=S.start_http(journal,asyncio.get_running_loop(),preferences_path=prefs_path)
    base=url.split('#')[0];token=parse_qs(urlsplit(url).fragment)['token'][0]
    def request(path,payload=None,authorized=True):
        headers={'Content-Type':'application/json'}
        if authorized: headers['X-Journal-Token']=token
        req=urllib.request.Request(base+path,headers=headers,data=None if payload is None else json.dumps(payload).encode())
        with urllib.request.urlopen(req,timeout=5) as r:return r.read()
    try:
        html=(await asyncio.to_thread(request,'')).decode()
        app=(await asyncio.to_thread(request,'app.js')).decode()
        css=(await asyncio.to_thread(request,'style.css')).decode()
        assert 'Phasmopelago Journal' in html
        assert 'function journal' in app
        assert 'src="/art/truck.webp"' in html
        # Catch stale filename references in the actual HTML/CSS/JS, not
        # merely the server's independent allowlist.
        for path in set(re.findall(r'/art/[a-zA-Z0-9._-]+\.(?:webp|png|jpg|jpeg|svg)',html+css+app)):
            assert await asyncio.to_thread(request,path[1:]),path
        for name in S.ART:
            name+='.webp'
            art=await asyncio.to_thread(request,'art/'+name)
            assert art[:4]==b'RIFF' and art[8:12]==b'WEBP'
            assert art==(S.ASSETS/'art'/name).read_bytes()
            if name=='phasmocoin.webp':
                assert art[12:16]==b'VP8X' and art[20]&0x10, 'Coin must have alpha'
        try:await asyncio.to_thread(request,'art/unlisted.png')
        except urllib.error.HTTPError as e:assert e.code==404
        else:raise AssertionError('Unlisted asset allowed')
        assert json.loads(await asyncio.to_thread(request,'api/preferences'))['preferences']==P.DEFAULTS
        saved={**P.DEFAULTS,'confirm_checks':False,'show_truck_inventory':False,'hide_starter_equipment':True,'dark_mode':True,'truck_share':250,'activity_share':240,'journal_share':510,'truck_icon_size':56,'activity_black':True,'activity_font_size':20}
        assert json.loads(await asyncio.to_thread(request,'api/preferences',{'confirm_checks':False,'show_truck_inventory':False,'hide_starter_equipment':True,'dark_mode':True,'truck_share':250,'activity_share':240,'journal_share':510,'truck_icon_size':56,'activity_black':True,'activity_font_size':20}))['preferences']==saved
        assert P.Preferences(prefs_path).get()==saved
        for payload in ({'activity_font_size':25},{'activity_font_size':True},{'activity_black':'true'},{'journal_share':5000},{'truck_icon_size':12},{'confirm_shop_purchases':'false'},{'unknown':False},{},{'truck_share':-1},{'activity_share':True},{'truck_share':999999}):
            try: await asyncio.to_thread(request,'api/preferences',payload)
            except urllib.error.HTTPError as e: assert e.code==400
            else: raise AssertionError('Invalid preference accepted')
        for payload in (None,{'confirm_checks':True}):
            try: await asyncio.to_thread(request,'api/preferences',payload,False)
            except urllib.error.HTTPError as e: assert e.code==403
            else: raise AssertionError('Unauthenticated preference access')
        assert json.loads(await asyncio.to_thread(request,'api/preferences'))['preferences']==saved
        assert json.loads(prefs_path.read_text())==saved
        state_api=json.loads(await asyncio.to_thread(request,'api/state'))
        assert state_api['goal']['progress']==5 and state_api['preferences']==saved
        item=next(n for n in state_api['hint']['items'] if n.startswith(K.GEAR_PREFIX))
        before=journal.phasmo_counts().copy()
        assert json.loads(await asyncio.to_thread(request,'api/hint',{'item':item}))['ok']
        assert any(e['kind']=='hint' and item in e['text'] and ' is at ' in e['text'] for e in journal.snapshot()['activity'])
        assert journal.phasmo_counts()==before
        for bad in [item,'!getitem Soul','Soul',123]:
            try:await asyncio.to_thread(request,'api/hint',{'item':bad})
            except urllib.error.HTTPError as e:assert e.code==400
            else:raise AssertionError('Duplicate or invalid hint accepted')
        try:await asyncio.to_thread(request,'api/hint',{'item':item},False)
        except urllib.error.HTTPError as e:assert e.code==403
        else:raise AssertionError('Unauthorized hint accepted')
        assert json.loads(await asyncio.to_thread(request,'api/options'))['defaults']==Y.defaults()
        exported=json.loads(await asyncio.to_thread(request,'api/yaml/export',{'document':doc}))['yaml']
        assert Y.load_yaml(exported)==doc
        assert json.loads(await asyncio.to_thread(request,'api/options'))['saved'] is None
        await asyncio.to_thread(request,'api/yaml/export',{'document':doc,'save':True})
        assert P.Preferences(prefs_path).get_yaml()==doc
        assert json.loads(await asyncio.to_thread(request,'api/options'))['saved']==doc
        for alias,n in [('normal',50),('disabled',0),('extreme',99)]:
            import yaml
            alias_doc=Y.defaults();alias_doc[K.GAME_NAME]['progression_balancing']=alias
            imported=json.loads(await asyncio.to_thread(request,'api/yaml/import',{'text':yaml.safe_dump(alias_doc)}))['document']
            assert imported[K.GAME_NAME]['progression_balancing']==n
            assert Y.load_yaml(Y.dump_yaml(imported))==imported
        # Simulation remains internal to regression tests, never exposed to the user.
        for path,payload in (('api/demo',{}),('api/demo/reroll',{'goal':'maps'})):
            try:await asyncio.to_thread(request,path,payload)
            except urllib.error.HTTPError as e:assert e.code==400
            else:raise AssertionError('Public demo route still available')
        await journal.reroll_demo('maps')
        rerolled=journal.snapshot()
        assert rerolled['goal']['kind']=='maps' and rerolled['goal']['progress']==0
        assert len([x for x in rerolled['checks'] if 'Victory Contracts' in x['categories']])==len(rerolled['maps'])
        try:await asyncio.to_thread(request,'api/state',None,False)
        except urllib.error.HTTPError as e:assert e.code==403
        else:raise AssertionError('Unauthenticated API allowed')
    finally:
        await asyncio.to_thread(server.shutdown);server.server_close();prefs_dir.cleanup()
    # Real websocket transport, mock Archipelago room. Local and remote receipts,
    # initial sync, incremental rewards, duplicates, reconnect.
    f=json.loads(Path(J.__file__).with_name('demo.json').read_text())
    slot=f['slot']; active=set(f['active'])
    initial=[dict(item=C.ITEM_IDS[n],location=-2,player=0,flags=0)
             for n in f['starts']+[K.COIN]*20+[K.SOUL]*2]
    local=next(e for e in slot['phasmo_shop_stock'] if e['item']=='Soul')
    remote=next(e for e in slot['phasmo_shop_stock'] if e.get('remote'))
    fallback=next(e for e in slot['phasmo_shop_stock'] if e.get('remote') and e is not remote)
    fallback.update(item=K.COIN,price=0,remote=False,recipient_slot=1,recipient_name='PhasmoPlayer',advancement=False)
    starter=f['slot']['phasmo_starting_maps'][0]
    normal=C.LOCATION_IDS[starter+' - Collect the bone']
    received=list(initial);checked=set();packets=[]
    async def mock(socket):
        async def send(*args): await socket.send(json.dumps(args))
        await send({'cmd':'RoomInfo','hint_cost':10,'permissions':{'release':2}})
        async for raw in socket:
            for p in json.loads(raw):
                packets.append(p)
                if p['cmd']=='GetDataPackage':
                    packages={K.GAME_NAME:{'item_name_to_id':C.ITEM_IDS,'location_name_to_id':C.LOCATION_IDS},
                              'PEAK':{'item_name_to_id':{'Climbing Gear':12345},'location_name_to_id':{'Mountain Cache':800}},
                              'Noita':{'item_name_to_id':{'Spell Unlock':12345}},
                              'Autopelago':{'item_name_to_id':{'Tool Upgrade':12345}}}
                    await send({'cmd':'DataPackage','data':{'games':{game:packages[game] for game in p['games']}}})
                elif p['cmd']=='Connect':
                    assert p['game']==K.GAME_NAME and p['items_handling']==7 and p['name']=='PhasmoPlayer'
                    await send({'cmd':'Connected','slot':1,'team':0,'slot_data':slot,
                                'checked_locations':sorted(checked),'missing_locations':sorted(active-checked),'hint_points':20,
                                'slot_info':{str(i):{'name':n,'game':g,'type':1,'group_members':[]} for i,n,g in [(1,'PhasmoPlayer',K.GAME_NAME),(2,'PEAK Player','PEAK'),(3,'Noita Player','Noita'),(4,'Auto Player','Autopelago')]},
                                'players':[[0,1,'PhasmoPlayer','PhasmoPlayer'],[0,2,'PEAK Alias','PEAK Player'],[0,3,'Noita Alias','Noita Player'],[0,4,'Auto Alias','Auto Player']]})
                elif p['cmd']=='Sync':
                    await send({'cmd':'ReceivedItems','index':0,'items':received})
                    transfer={'cmd':'PrintJSON','type':'ItemSend','receiving':3,'item':{'item':12345,'location':800,'player':2,'flags':1}}
                    await send(transfer,transfer,{'cmd':'PrintJSON','type':'ItemSend','receiving':4,'item':{'item':12345,'location':900,'player':4,'flags':0}})
                elif p['cmd']=='Say':
                    if p['text']=='!release':
                        assert any(q['cmd']=='StatusUpdate' and q['status']==30 for q in packets)
                        checked.update(active)
                        await send({'cmd':'RoomUpdate','checked_locations':sorted(checked)},
                                   {'cmd':'PrintJSON','type':'Release','slot':1,'data':[{'text':'Released remaining locations.'}]})
                        continue
                    if p['text']=='hello from Journal':
                        await send({'cmd':'PrintJSON','type':'Chat','slot':1,'data':[{'type':'player_id','text':'1'},{'text':': hello from Journal'}]},
                                   {'cmd':'PrintJSON','type':'Chat','slot':2,'data':[{'type':'player_id','text':'2'},{'text':': hello back'}]})
                        continue
                    if p['text']=='!players':
                        await send({'cmd':'PrintJSON','type':'CommandResult','data':[{'text':'Room player list'}]})
                        continue
                    assert p['text'].startswith('!hint ')
                    item=p['text'][6:]
                    await send({'cmd':'PrintJSON','type':'Hint','receiving':1,
                                'item':{'item':C.ITEM_IDS[item],'location':800,'player':2,'flags':1},'found':False},
                               {'cmd':'PrintJSON','type':'CommandResult','data':[{'text':'A hint was requested.'}]},
                               {'cmd':'RoomUpdate','hint_points':10})
                elif p['cmd']=='LocationChecks':
                    for i in p['locations']:
                        if i in checked:continue
                        checked.add(i)
                        if i==remote['id']:
                            await send({'cmd':'PrintJSON','type':'ItemSend','receiving':2,'item':{'item':12345,'location':i,'player':1,'flags':1}})
                        else:
                            last=len(received)
                            item=dict(item=C.ITEM_IDS[K.SOUL if i==local['id'] else K.COIN],location=i,player=1,flags=0)
                            received.append(item)
                            await send({'cmd':'ReceivedItems','index':last,'items':[item]})
                            # Duplicate delivery must not duplicate count.
                            await send({'cmd':'ReceivedItems','index':last,'items':[item]})
                    await send({'cmd':'RoomUpdate','checked_locations':sorted(checked)})
    async with websockets.serve(mock,'127.0.0.1',0) as mock_server:
        addr='ws://127.0.0.1:'+str(mock_server.sockets[0].getsockname()[1])
        await journal.connect(addr,'PhasmoPlayer','')
        await until(lambda: journal.phasmo_ready)
        await until(lambda: fallback['id'] in journal.checked_locations and journal.phasmo_counts()[K.COIN]==21)
        assert journal.snapshot()['coin']['balance']==21
        assert journal.snapshot()['coin']['spent']==0
        assert all(e['id']!=fallback['id'] for e in journal.snapshot()['shop'])
        assert not journal.phasmo_buy(fallback['id'])
        assert sum(fallback['id'] in p.get('locations',[]) for p in packets if p['cmd']=='LocationChecks')==1
        assert journal.snapshot()['hint']['cost']==10 and journal.snapshot()['hint']['points']==20
        # The chat endpoint uses the live room's standard Say protocol.
        with tempfile.TemporaryDirectory() as chat_dir:
            chat_server,chat_url=S.start_http(journal,asyncio.get_running_loop(),preferences_path=Path(chat_dir)/'settings.json')
            chat_token=parse_qs(urlsplit(chat_url).fragment)['token'][0]
            def chat_request(message,authorized=True):
                req=urllib.request.Request(chat_url.split('#')[0]+'api/chat',data=json.dumps({'text':message}).encode(),
                    headers={'Content-Type':'application/json','X-Journal-Token':chat_token if authorized else 'bad'})
                return json.loads(urllib.request.urlopen(req,timeout=5).read())
            try:
                assert (await asyncio.to_thread(chat_request,'hello from Journal'))['ok']
                assert (await asyncio.to_thread(chat_request,'!players'))['ok']
                for invalid,auth,code in [('',True,400),('a'*501,True,400),('line\nbreak',True,400),(42,True,400),('not authorized',False,403)]:
                    try:await asyncio.to_thread(chat_request,invalid,auth)
                    except urllib.error.HTTPError as e:assert e.code==code
                    else:raise AssertionError('Invalid chat accepted')
                await until(lambda:any(e['text']=='Room player list' for e in journal.snapshot()['activity']))
                assert any(e['text']=='PhasmoPlayer: hello from Journal' and e['mine'] for e in journal.snapshot()['activity'])
                assert any(e['text']=='PEAK Alias: hello back' and not e['mine'] for e in journal.snapshot()['activity'])
            finally:
                await asyncio.to_thread(chat_server.shutdown);chat_server.server_close()
        locked_hint=next(n for n in journal.hintable() if n.startswith(K.GEAR_PREFIX))
        before=journal.phasmo_counts().copy()
        await journal.request_hint(locked_hint)
        await until(lambda:any(e['kind']=='hint' and 'Mountain Cache' in e['text'] and locked_hint in e['text'] for e in journal.snapshot()['activity']))
        assert journal.phasmo_counts()==before
        assert journal.snapshot()['hint']['points']==10
        assert any(p['cmd']=='Say' and p['text']=='!hint '+locked_hint for p in packets)
        assert any(e['item_color']=='progression' and e['item_name']==locked_hint for e in journal.snapshot()['activity'] if e.get('item_name'))
        try:await journal.request_hint(locked_hint)
        except ValueError:pass
        else:raise AssertionError('Duplicate hint accepted')
        try:await journal.request_hint('Soul')
        except ValueError:pass
        else:raise AssertionError('Unexpected hint accepted')
        await until(lambda:any(e['text']=='PEAK Alias sent Spell Unlock to Noita Alias' for e in journal.snapshot()['activity']))
        activity=journal.snapshot()['activity']
        assert sum(e['text']=='PEAK Alias sent Spell Unlock to Noita Alias' and e['kind']=='other' and not e['mine'] for e in activity)==1
        assert any(e['text']=='Auto Alias found Tool Upgrade' for e in activity)
        try:await journal.reroll_demo('maps')
        except ValueError:pass
        else:raise AssertionError('Live reroll accepted')
        assert journal.phasmo_ready and journal.mode=='live'
        await journal.perform('buy',remote['id'])
        await until(lambda: remote['id'] in journal.checked_locations)
        assert journal.snapshot()['coin']['balance']==17
        assert any(e['text']=='Sent Climbing Gear to PEAK Alias' and e['kind']=='sent' and e['mine'] for e in journal.snapshot()['activity'])
        await journal.perform('buy',local['id'])
        await until(lambda: local['id'] in journal.checked_locations)
        assert journal.snapshot()['goal']['progress']==3
        assert sum(e['text']=='PhasmoPlayer found Soul' and e['kind']=='received' for e in journal.snapshot()['activity'])==1
        assert journal.snapshot()['coin']['balance']==9
        await journal.perform('check',normal)
        await until(lambda: normal in journal.checked_locations)
        assert journal.snapshot()['coin']['balance']==10
        await journal.disconnect()
        await journal.connect(addr,'PhasmoPlayer','')
        await until(lambda: journal.phasmo_ready)
        assert journal.snapshot()['coin']['balance']==10
        assert journal.snapshot()['goal']['progress']==3
        assert journal.phasmo_shop_checked=={local['id'],remote['id'],fallback['id']}
        assert sum(fallback['id'] in p.get('locations',[]) for p in packets if p['cmd']=='LocationChecks')==1
        # Actual live-room check: generation accessibility must still be false,
        # while the specific all-three check is manually submittable.
        early=next(r for r in journal.snapshot()['checks']
                   if r['map']==starter and r['title']=='Complete all 3 optional objectives')
        assert not early['accessible'] and early['can_submit'] and not early['checked']
        assert not journal.phasmo_accessible(early['name'])
        locked_map=next(r for r in journal.snapshot()['checks']
                        if r['title']==early['title'] and r['map'] not in slot['phasmo_starting_maps'])
        assert not locked_map['accessible'] and not locked_map['can_submit']
        try:await journal.perform('check',locked_map['id'])
        except ValueError:pass
        else:raise AssertionError('Locked map all-three check accepted')
        await journal.perform('check',early['id'])
        await until(lambda: early['id'] in journal.checked_locations)
        assert sum(early['id'] in p.get('locations',[]) for p in packets if p['cmd']=='LocationChecks')==1
        assert journal.snapshot()['coin']['balance']==11
        try:await journal.perform('check',early['id'])
        except ValueError:pass
        else:raise AssertionError('Duplicate all-three check accepted')
        # Server-side goal receipt; manually add simulated incoming goal items.
        journal.items_received.extend([journal.item(K.SOUL) for _ in range(slot['phasmo_goal_target']-3)])
        assert journal.phasmo_goal_met()
        await journal.perform('goal')
        await until(lambda: any(p['cmd']=='StatusUpdate' and p['status']==30 for p in packets))
        await until(lambda: not journal.missing_locations)
        assert any(p['cmd']=='Say' and p['text']=='!release' for p in packets)
        assert journal.snapshot()['coin']['spent']==12
        assert any(e['status']=='Released' for e in journal.snapshot()['shop'])
        await journal.disconnect()
    print('PASS: demo, blocked checks, duplicate purchases, local/remote shop, YAML, HTTP token, all art assets, persisted preference validation, mock AP transport, duplicate and reconnect receipts, victory.')

if __name__=='__main__':asyncio.run(main())
