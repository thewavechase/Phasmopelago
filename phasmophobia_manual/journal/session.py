"""Journal connection and view model. Gameplay rules remain in v1.9 modules."""
import asyncio
import json
import uuid
import time
from collections import deque
from types import SimpleNamespace
from urllib.parse import urlsplit, urlunsplit

from .catalog import LOCATIONS, LOCATION_IDS, LOCATION_NAMES, ITEM_IDS
from .activity import RoomActivity, styled
from .demo_plan import showcase, fresh
from ..client.session import PhasmoSessionMixin
from ..logic.constants import (GAME_NAME, MAPS, MAP_PREFIX, TROPHY_PREFIX, GEAR_PREFIX, STARTER_GEAR,
    OPTIONAL_GEAR, COIN, SOUL, PROGRESSIVE_DIFFICULTY, DIFFICULTIES, GOAL_NAME, SHOP_PREFIX, MULTIWORLD_PREFIX, RNG_CATEGORIES, DIFFICULTY_UNLOCKS)
from ..logic.requirements import requirement_terms, randomized_gear_for_mode, victory_requirements
from ..logic.victory import unlocked_difficulty
from ..shop.wallet import balance, offer_status, spent_coins

def address_for(raw):
    raw = raw.strip()
    # Standard Archipelago web-host rooms need only their numeric port.
    # Preserve full host:port and explicit ws:// / wss:// URLs for self-hosts.
    if raw.isascii() and raw.isdigit():
        if len(raw) > 5 or not 1 <= int(raw) <= 65535:
            raise ValueError('Enter a valid room port (1–65535).')
        return 'wss://archipelago.gg:'+str(int(raw))
    if '://' not in raw:
        raw = ('ws://' if raw.startswith(('localhost:', '127.0.0.1:', '[::1]:')) else 'wss://') + raw
    parts = urlsplit(raw)
    if parts.scheme not in ('ws', 'wss') or not parts.hostname or parts.username or parts.password or parts.fragment:
        raise ValueError('Enter an Archipelago hostname and port (or ws:// / wss:// URL).')
    try:
        port = parts.port
    except ValueError:
        raise ValueError('Invalid server port.') from None
    if port == 0:
        raise ValueError('Invalid server port.')
    if port is None:
        host = '[' + parts.hostname + ']' if ':' in parts.hostname else parts.hostname
        return urlunsplit((parts.scheme, host+':38281', parts.path, parts.query, ''))
    return raw

def network_item(obj):
    return SimpleNamespace(**{k: int(obj[k]) for k in ('item','location','player','flags')})

def local_coin_offer(entry):
    """A local currency reward is never an item a player can purchase."""
    return entry.get('item') == COIN and not entry.get('remote')

def free_coin_fallback(entry, player):
    """Only actual free, non-advancement fallback locations may auto-complete."""
    return (local_coin_offer(entry) and entry.get('randomized') is True
            and entry.get('remote') is False and entry.get('advancement') is False
            and entry.get('recipient_slot') == player and entry.get('price') == 0
            and entry['location'].startswith(MULTIWORLD_PREFIX))

class Journal(PhasmoSessionMixin):
    game = GAME_NAME
    def __init__(self):
        self.task = None
        self.ws = None
        self.client_id = str(uuid.uuid4())
        self.reset()

    def reset(self):
        self.server = False
        self.slot = None
        self.checked_locations = set()
        self.missing_locations = set()
        self.manual_pending_checks = set()
        self.phasmo_shop_pending = set()
        self.phasmo_shop_checked = set()
        self.items_received = []
        self.item_names_to_id = ITEM_IDS.copy()
        self.location_names_to_id = LOCATION_IDS.copy()
        self.phasmo_slot_data = {}
        self.phasmo_shop_stock = []
        self.phasmo_ready = False
        self.syncing = False
        self.goal_sent = False
        self.release_permission = None
        self.released_shop = set()
        self.release_candidates = set()
        self.mode = 'offline'
        self.status = 'Not connected'
        self.name = ''
        self.room = ''
        self.activity = deque(maxlen=200)
        self.room_activity = RoomActivity()
        self.full_item_sync = False
        self.demo_placements = {}
        self.demo_seed = None
        self.hint_cost = None
        self.hint_points = None
        self.hint_requests = {}

    def get_location_by_name(self, name):
        return LOCATIONS.get(name, {})

    def log(self, message, kind='info', mine=True, item=None, flags=0):
        entry = styled(str(message)[:500], item, flags) if item else {'text':str(message)[:500]}
        self.activity.appendleft({**entry, 'kind':kind, 'mine':mine})

    def log_transfer(self, source, recipient, item, location, flags=0):
        entry = self.room_activity.transfer(source, recipient, item, location, self.slot, flags)
        if entry:
            self.activity.appendleft(entry)

    def acknowledge(self, checked=()):
        active = self.checked_locations | self.missing_locations
        checked = set(checked) & active
        own = {i.location for i in self.items_received if i.player == self.slot and i.location in active}
        # After victory, unpurchased shop locations may be released by the
        # server without spending coins. Do not charge for those in this session.
        self.released_shop.update((checked | own) & self.release_candidates)
        pending = (checked | own) & self.manual_pending_checks
        self.manual_confirm_checks(checked | own)
        if self.mode=='live':
            for loc in sorted(pending):
                self.log('Completed: '+LOCATION_NAMES[loc], 'success')

    def phasmo_buy(self, offer_id):
        # No UI or HTTP purchase route can buy one's own currency.
        if any(e['id'] == offer_id and local_coin_offer(e) for e in self.phasmo_shop_stock):
            return False
        return super().phasmo_buy(offer_id)

    async def collect_free_coin_fallbacks(self):
        # APWorld reserves local non-advancement currency as a safe fill
        # fallback when a multiworld slot cannot hold a foreign reward.
        # Retain its real location and claim it once with normal server
        # receipts; never mint currency locally in a live room.
        if not (self.phasmo_ready and self.full_item_sync and self.server):
            return
        ids = sorted(e['id'] for e in self.phasmo_shop_stock
                     if free_coin_fallback(e, self.slot) and self.queue_manual_check(e['id']))
        if not ids:
            return
        if self.mode == 'live':
            await self.send({'cmd':'LocationChecks','locations':ids})
            self.log(f'Automatically collecting {len(ids)} free Phasmocoin from unused shop slots.','info')
        elif self.mode == 'demo':
            for loc in ids:
                self.items_received.append(self.item(COIN,loc,self.slot))
            self.acknowledge(ids)
            self.log(f'Received {len(ids)} free Phasmocoin from unused shop slots.','received',item=COIN)

    def item(self, name, location=-2, player=0):
        return SimpleNamespace(item=ITEM_IDS[name], location=location, player=player, flags=0)

    async def disconnect(self):
        task, self.task = self.task, None
        if task:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        self.ws = None
        self.reset()

    async def demo(self, goal=None, seed=None):
        # Generate and validate first. If a roll fails, keep the current demo.
        slot,active,inventory,checked,placements,seed_label = showcase() if goal is None else fresh(goal,seed)
        await self.disconnect()
        self.mode, self.name, self.room = 'demo', 'Investigator', 'Practice room'
        self.slot = 1
        self.server = self.phasmo_ready = self.full_item_sync = True
        self.status = 'Simulated room'
        self.hint_cost = 0
        self.hint_points = 0
        self.phasmo_slot_data = slot
        self.phasmo_shop_stock = slot['phasmo_shop_stock']
        self.missing_locations = active - checked
        self.checked_locations = checked
        self.items_received = [self.item(n) for n in inventory]
        self.demo_placements, self.demo_seed = placements, seed_label
        self.log('Demo room loaded. Checks and purchases are simulated.', 'success')
        self.log('PEAK Player sent Spell Unlock to Noita Player (demo)', 'other', False, 'Spell Unlock', 1)
        self.log('Noita Player sent a Tool Upgrade to Autopelago Player (demo)', 'other', False, 'Tool Upgrade', 2)
        if seed_label == 'Showcase':
            self.log('Received 4 Souls', 'received', item='Souls')
            self.log('Received 18 Phasmocoin', 'received', item=COIN)
            self.log('Unlocked Intermediate difficulty', 'received', item='Intermediate difficulty', flags=1)
            self.log('Access granted: 10 Ridgeview Court', 'received', item='10 Ridgeview Court', flags=1)
        await self.collect_free_coin_fallbacks()

    async def reroll_demo(self, goal):
        if self.mode != 'demo' or not self.phasmo_ready:
            raise ValueError('Reroll is only available in a ready practice room.')
        if goal not in ('maps', 'souls'):
            raise ValueError('Choose Map Wins or Souls for the practice room.')
        await self.demo(goal)

    async def connect(self, room, name, password):
        url = address_for(room)
        if not name.strip() or len(name) > 128:
            raise ValueError('Enter your player slot name.')
        try:
            import websockets
        except ImportError:
            raise ValueError('Install requirements-journal.txt to enable live connections.')
        await self.disconnect()
        self.mode, self.room, self.name = 'live', url, name.strip()
        self.status = 'Connecting…'
        self.task = asyncio.create_task(self.run_connection(url, password))

    async def send(self, *packets):
        if self.ws is None:
            raise ConnectionError('Not connected.')
        await self.ws.send(json.dumps(packets))

    def validate_package(self, packet):
        data = packet['data']['games'][GAME_NAME]
        for key, local in [('item_name_to_id', ITEM_IDS), ('location_name_to_id', LOCATION_IDS)]:
            remote = data[key]
            # The generator's exact location IDs and requirements must agree.
            if any(remote.get(n) != i for n, i in local.items()):
                raise ValueError('Incompatible Phasmophobia data package. Use a v1.9-compatible seed.')
        self.item_names_to_id = dict(data['item_name_to_id'])
        self.location_names_to_id = dict(data['location_name_to_id'])

    def apply_connected(self, packet):
        slot = packet['slot_data']
        if (slot.get('phasmo_shop_version') != 3 or slot.get('phasmo_media_version') not in (0, 1)
            or not slot.get('phasmo_map_pool') or not set(slot['phasmo_map_pool']) <= set(MAPS)
            or slot.get('victory_goal') not in (0, 1)
            or slot.get('equipment_randomization') not in (0, 1, 2)
            or not isinstance(slot.get('phasmo_goal_target'), int) or slot['phasmo_goal_target'] < 1
            or slot.get('victory_difficulty') not in range(len(DIFFICULTIES))):
            raise ValueError('Unsupported slot data. A v1.9-compatible room is required.')
        checked, missing = set(packet['checked_locations']), set(packet['missing_locations'])
        active = checked | missing
        if not active <= set(LOCATION_NAMES) or checked & missing:
            raise ValueError('Unrecognized active checks. Connection stopped for safety.')
        stock = slot.get('phasmo_shop_stock', [])
        shop_ids = {i for i in active if LOCATION_NAMES[i].startswith(SHOP_PREFIX)}
        if (len(stock) != len(shop_ids) or {e['id'] for e in stock} != shop_ids
            or any(LOCATION_IDS.get(e['location']) != e['id'] or type(e['price']) is not int
                   or e['price'] < 0 or not isinstance(e.get('item'), str) for e in stock)):
            raise ValueError('Shop stock does not match the room. Connection stopped for safety.')
        self.slot = packet['slot']
        self.room_activity.update_players(packet)
        self.phasmo_slot_data = slot
        self.phasmo_shop_stock = stock
        self.missing_locations, self.checked_locations = missing, checked
        self.phasmo_shop_checked = checked & shop_ids
        self.server = True
        self.status = 'Synchronizing inventory…'
        self.log('Authenticated. Waiting for server inventory.')

    async def received(self, packet):
        index = packet['index']
        incoming = [network_item(x) for x in packet['items']]
        if index == 0:
            self.items_received = incoming
            self.full_item_sync = True
        elif self.full_item_sync and 0 <= index <= len(self.items_received):
            overlap = min(len(self.items_received)-index, len(incoming))
            if self.items_received[index:index+overlap] != incoming[:overlap]:
                self.phasmo_ready = self.full_item_sync = False
                await self.send({'cmd':'Sync'})
                return
            self.items_received.extend(incoming[overlap:])
            for item in incoming[overlap:]:
                self.log_transfer(item.player, self.slot, item.item, item.location, item.flags)
        else:
            self.phasmo_ready = self.full_item_sync = False
            await self.send({'cmd':'Sync'})
            return
        self.acknowledge()
        if self.server and self.full_item_sync:
            if not self.phasmo_ready:
                self.log('Inventory synchronized. Checks are ready.', 'success')
            self.phasmo_ready = True
            self.status = 'Connected'
            await self.collect_free_coin_fallbacks()

    async def run_connection(self, url, password):
        import websockets
        try:
            async with websockets.connect(url, open_timeout=12, max_size=16*1024*1024, ping_interval=20) as socket:
                self.ws = socket
                requested = authenticated = False
                while True:
                    try:
                        raw = await asyncio.wait_for(socket.recv(), timeout=5 if self.phasmo_ready else 20)
                    except asyncio.TimeoutError:
                        if not self.phasmo_ready:
                            raise ValueError('Server did not finish synchronizing. Try reconnecting.')
                        if self.manual_pending_checks:
                            await self.send({'cmd':'LocationChecks','locations':sorted(self.manual_pending_checks)}, {'cmd':'Sync'})
                        continue
                    for packet in json.loads(raw):
                        cmd = packet.get('cmd')
                        if cmd in ('RoomInfo','Connected','RoomUpdate'):
                            permissions=packet.get('permissions')
                            if isinstance(permissions,dict):
                                release=permissions.get('release')
                                if type(release) is int and release in (0,1,2,3,6,7):
                                    self.release_permission=release
                            for key in ('hint_cost','hint_points'):
                                if type(packet.get(key)) is int and packet[key]>=0:
                                    setattr(self,key,packet[key])
                        if cmd == 'RoomInfo' and not requested:
                            requested = True
                            await self.send({'cmd':'GetDataPackage','games':[GAME_NAME]})
                        elif cmd == 'DataPackage' and requested and not authenticated:
                            self.validate_package(packet)
                            self.room_activity.update_package(packet)
                            authenticated = True
                            await self.send({'cmd':'Connect','game':GAME_NAME,'name':self.name,
                                'password':password or None,'uuid':self.client_id,'version':{'major':0,'minor':6,'build':8,'class':'Version'},
                                'tags':['AP'],'items_handling':7,'slot_data':True})
                        elif cmd == 'DataPackage' and authenticated:
                            self.room_activity.update_package(packet)
                        elif cmd == 'ConnectionRefused':
                            raise ValueError('Connection refused: '+', '.join(packet.get('errors', ['Unknown reason'])))
                        elif cmd == 'Connected':
                            self.apply_connected(packet)
                            await self.send({'cmd':'Sync'})
                            # Request each other game's own package, never use a global item-ID lookup.
                            for game in self.room_activity.missing_games():
                                await self.send({'cmd':'GetDataPackage','games':[game]})
                        elif cmd == 'ReceivedItems' and self.server:
                            await self.received(packet)
                        elif cmd == 'RoomUpdate' and self.server:
                            self.room_activity.update_players(packet)
                            self.acknowledge(packet.get('checked_locations', []))
                        elif cmd == 'PrintJSON' and self.server and packet.get('type') in ('ItemSend','ItemCheat'):
                            item = packet.get('item', {})
                            if not isinstance(item,dict):
                                continue
                            if (packet.get('type')=='ItemSend' and item.get('player') == self.slot
                                    and item.get('location') in self.checked_locations | self.missing_locations):
                                # Receipt handling stays independent of log filtering and name resolution.
                                self.acknowledge([item['location']])
                            # A non-check gift to this slot is logged by ReceivedItems;
                            # ordinary check transfers are deduplicated from either packet.
                            if packet.get('receiving') != self.slot or (type(item.get('location')) is int and item['location']>=0):
                                self.log_transfer(item.get('player'), packet.get('receiving'),
                                                  item.get('item'), item.get('location'), item.get('flags',0))
                        elif cmd == 'PrintJSON' and self.server and packet.get('type') == 'Hint':
                            entry = self.room_activity.hint(packet,self.slot)
                            if entry:
                                self.activity.appendleft(entry)
                        elif cmd == 'PrintJSON' and self.server and packet.get('type') in ('CommandResult','ServerChat','Chat',None):
                            # !hint cost/failure messages are delivered as command results.
                            parts = packet.get('data',[])
                            if isinstance(parts,list):
                                msg = self.chat_text(parts)
                                if msg:
                                    kind=packet.get('type')
                                    self.log(msg,'hint' if kind=='CommandResult' else 'chat' if kind=='Chat' else 'info',kind!='Chat' or packet.get('slot')==self.slot)
                        elif cmd == 'PrintJSON' and self.server and packet.get('type') in ('Join','Part','Release','Collect'):
                            parts = packet.get('data',[])
                            if isinstance(parts,list):
                                msg = ''.join(str(p.get('text','')) for p in parts if isinstance(p,dict))
                                if msg:self.log(msg,'success' if packet.get('type') in ('Release','Collect') else 'info',packet.get('slot')==self.slot)
                        elif cmd == 'PrintJSON' and self.server and packet.get('type') == 'Goal':
                            if packet.get('slot') == self.slot:
                                self.goal_sent = True
                                self.log('Server acknowledged victory.', 'success')
                            elif type(packet.get('slot')) is int:
                                self.log(self.room_activity.player_name(packet['slot'],self.slot,self.name)+' reached their goal.','success',False)
                        elif cmd == 'InvalidPacket':
                            self.log('Server rejected a network packet; reconnect before continuing.', 'error')
                            raise ValueError('Server rejected a network packet.')
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            self.status = str(exc)[:300] if isinstance(exc, ValueError) else 'Connection closed or unavailable. Check the address and reconnect.'
            self.log(self.status, 'error')
        finally:
            self.ws = None
            self.server = self.phasmo_ready = False
            self.manual_pending_checks.clear()
            self.phasmo_shop_pending.clear()

    def hintable(self):
        counts = self.phasmo_counts()
        slot = self.phasmo_slot_data
        names = {MAP_PREFIX+m for m in slot.get('phasmo_map_pool',[]) if not counts[MAP_PREFIX+m]}
        names.update(GEAR_PREFIX+g for g in randomized_gear_for_mode(slot.get('equipment_randomization')) if not counts[GEAR_PREFIX+g])
        if slot.get('progressive_difficulty') and counts[PROGRESSIVE_DIFFICULTY]<DIFFICULTY_UNLOCKS:
            names.add(PROGRESSIVE_DIFFICULTY)
        return names

    def chat_text(self, parts):
        # PrintJSON encodes player references as numeric IDs, not names.
        out=[]
        for part in parts:
            if not isinstance(part,dict):
                continue
            value=str(part.get('text',''))
            if part.get('type') in ('player_id','player') and value.isdecimal():
                value=self.room_activity.player_name(int(value),self.slot,self.name)
            out.append(value)
        return ''.join(out)

    async def say(self, text):
        if self.mode!='live' or not self.server or not self.phasmo_ready:
            raise ValueError('Connect to a live room before sending chats or commands.')
        if not isinstance(text,str) or not text.strip() or len(text)>500 or any(ord(c)<32 or ord(c)==127 for c in text):
            raise ValueError('Enter a single message or command of up to 500 characters.')
        # Commands are ordinary Say messages; the host handles permission and cost.
        await self.send({'cmd':'Say','text':text.strip()})

    async def request_hint(self, name):
        if not self.server or not self.phasmo_ready:
            raise ValueError('Connect to a room before requesting a hint.')
        if not isinstance(name,str) or name not in self.hintable():
            raise ValueError('Hints are available for locked map, equipment and difficulty unlocks.')
        now = time.monotonic()
        if now - self.hint_requests.get(name,-100) < 3:
            raise ValueError('A hint was just requested. Wait for the room response.')
        self.hint_requests[name] = now
        if self.mode == 'demo':
            locations = [i for i,n in self.demo_placements.items() if n==name and i in self.missing_locations]
            locations += [e['id'] for e in self.phasmo_shop_stock if not e.get('remote') and e['item']==name and e['id'] in self.missing_locations]
            if not locations:
                self.log('Practice hint: no remaining placement for '+name,'hint')
            for i in locations:
                self.log('Practice hint: '+name+' is at '+LOCATION_NAMES[i], 'hint', item=name, flags=1)
        else:
            # Use the host's normal paid hint command, never scout or create free hints.
            await self.send({'cmd':'Say','text':'!hint '+name})
            self.log('Requested hint: '+name, 'hint', item=name, flags=1)

    def journal_can_submit(self, name, *, accessible=None, counts=None):
        """Manual submission exception, separate from seed and tracker logic."""
        if not self.server or not self.phasmo_ready:
            return False
        if accessible is None:
            accessible = self.phasmo_accessible(name)
        if accessible:
            return True
        row = LOCATIONS.get(name, {})
        region = row.get('region')
        # A contract can roll three objectives using only unlocked equipment.
        # Keep the logical guarantee (every possible objective tool) intact,
        # but allow this exact check once the player has actually earned it.
        if (region in self.phasmo_slot_data.get('phasmo_map_pool', [])
                and name == region + ' - Complete all 3 optional objectives'
                and 'Optional Objectives' in row.get('category', [])):
            if counts is None:
                counts = self.phasmo_counts()
            return bool(counts.get(MAP_PREFIX + region, 0))
        return False

    async def perform(self, kind, loc_id=None):
        if not self.phasmo_ready or not self.server:
            raise ValueError('Connect and synchronize before submitting checks.')
        if kind == 'goal':
            if not self.phasmo_goal_met() or self.goal_sent:
                raise ValueError('The victory requirement is not yet met, or victory was already sent.')
            self.goal_sent = True
            self.release_candidates = {e['id'] for e in self.phasmo_shop_stock
                if e['id'] in self.missing_locations and e['id'] not in self.phasmo_shop_pending}
            if self.mode == 'live':
                # Server processes these in order. Auto release needs no duplicate
                # command; goal/enabled rooms get a normal !release after victory.
                # Unknown permission is left for the server to decide.
                packets=[{'cmd':'StatusUpdate','status':30}]
                manual=self.release_permission is None or self.release_permission in (1,2,3)
                if manual:
                    packets.append({'cmd':'Say','text':'!release'})
                try:
                    await self.send(*packets)
                except Exception:
                    self.phasmo_ready=False
                    raise ValueError('Connection interrupted during victory; reconnect to verify submission.')
                self.log('Victory submitted.', 'success')
                if self.release_permission==0:
                    self.log('The room host has disabled release. Remaining checks were not released.','info')
                elif manual:
                    self.log('Requested release of remaining checks. Awaiting the server.','success')
                else:
                    self.log('The room will automatically release remaining checks.','success')
            else:
                self.log('Demo victory completed!', 'success')
                remaining=sorted(self.missing_locations)
                offers={e['id']:e for e in self.phasmo_shop_stock}
                for loc in remaining:
                    if loc in offers and offers[loc].get('remote'):
                        e=offers[loc]
                        self.log('Released '+e['item']+' to '+e['recipient_name'],'sent',item=e['item'],flags=1 if e.get('advancement') else 2)
                    else:
                        name=offers[loc]['item'] if loc in offers else self.demo_placements.get(loc)
                        if name in ITEM_IDS:
                            self.items_received.append(self.item(name,loc,self.slot))
                self.acknowledge(remaining)
                self.log(f'Released {len(remaining)} remaining practice checks.','success')
            return
        if type(loc_id) is not int or loc_id not in self.missing_locations:
            raise ValueError('This check is no longer available.')
        name = LOCATION_NAMES.get(loc_id, '')
        if kind == 'buy':
            accepted = self.phasmo_buy(loc_id)
        elif kind == 'check':
            accepted = (not name.startswith(SHOP_PREFIX) and name != GOAL_NAME
                        and self.journal_can_submit(name) and self.queue_manual_check(loc_id))
        else:
            raise ValueError('Unknown action.')
        if not accepted:
            raise ValueError('Not available, already pending, or missing required items.')
        if self.mode == 'live':
            try:
                await self.send({'cmd':'LocationChecks','locations':[loc_id]})
                self.log('Submitted: '+name)
            except Exception:
                self.phasmo_ready = False
                raise ValueError('Connection interrupted; reconnect to confirm the receipt.')
        else:
            self.acknowledge([loc_id])
            if kind == 'buy':
                offer = next(e for e in self.phasmo_shop_stock if e['id']==loc_id)
                if offer.get('remote'):
                    self.log('Sent '+offer['item']+' to '+offer['recipient_name'], 'sent', item=offer['item'], flags=1 if offer.get('advancement') else 2)
                    return
                reward = offer['item']
            else:
                reward = self.demo_placements[loc_id]
            if reward in ITEM_IDS:
                self.items_received.append(self.item(reward,loc_id,self.slot))
            self.log('Completed: '+name, 'success')
            self.log('Received '+reward+' · '+name, 'received', item=reward, flags=0 if reward==COIN else 1)

    def reason(self, row, counts):
        slot = self.phasmo_slot_data
        if row['region'] in slot.get('phasmo_map_pool',[]) and not counts[MAP_PREFIX+row['region']]:
            return 'Map access required'
        mode = slot.get('equipment_randomization')
        missing = []
        randomized = randomized_gear_for_mode(mode)
        for term in requirement_terms(row.get('requires','')):
            name = term.split(':')[0]
            if name.startswith(GEAR_PREFIX) and name[len(GEAR_PREFIX):] in randomized and not counts[name]:
                missing.append(name[len(GEAR_PREFIX):])
            if name == '@Map Access' and not any(counts[MAP_PREFIX+m] for m in slot.get('phasmo_map_pool',[])):
                return 'Unlock a map'
        if 'Victory Contracts' in row['category']:
            level, gear = victory_requirements(mode, slot.get('victory_difficulty',0),
                slot.get('progressive_difficulty'),slot.get('victory_perfect_investigation'))
            if counts[PROGRESSIVE_DIFFICULTY]<level:
                missing.append(DIFFICULTIES[level]+' difficulty')
            missing.extend(n[len(GEAR_PREFIX):] for n in gear if not counts[n])
        return 'Requires '+', '.join(dict.fromkeys(missing)) if missing else 'Requirements not met'

    def snapshot(self):
        counts = self.phasmo_counts()
        slot = self.phasmo_slot_data
        ready = self.phasmo_ready and self.server
        rows = []
        pool = slot.get('phasmo_map_pool',[])
        maps = [{'name':m,'unlocked':bool(counts[MAP_PREFIX+m]),'trophy':bool(counts[TROPHY_PREFIX+m])} for m in pool]
        for name,row in LOCATIONS.items():
            i = row['id']
            if i not in self.checked_locations | self.missing_locations or name.startswith(SHOP_PREFIX) or name == GOAL_NAME:
                continue
            checked = i in self.checked_locations
            pending = i in self.manual_pending_checks
            accessible = bool(ready and self.phasmo_accessible(name))
            can_submit = self.journal_can_submit(name, accessible=accessible, counts=counts)
            title = name.split(' - ',1)[-1]
            if 'Victory Contracts' in row['category']:
                title = ('Perfect investigation on ' if slot.get('victory_perfect_investigation') else 'Win on ')+DIFFICULTIES[slot['victory_difficulty']]
            rows.append(dict(id=i,name=name,title=title,map=row['region'],categories=row['category'],
                checked=checked,pending=pending,accessible=accessible,can_submit=can_submit,
                rng=bool(set(row['category'])&RNG_CATEGORIES),
                reason='' if checked or accessible else self.reason(row,counts) if ready else 'Not connected'))
        gear = [{'name':g,'type':'Evidence & starter tools' if g in STARTER_GEAR else 'Optional equipment',
                 'unlocked':bool(counts[GEAR_PREFIX+g]) or g not in randomized_gear_for_mode(slot.get('equipment_randomization')),
                 'randomized':g in randomized_gear_for_mode(slot.get('equipment_randomization'))}
                for g in STARTER_GEAR+OPTIONAL_GEAR] if slot else []
        stock = [{**e,'status':'Released' if e['id'] in self.released_shop else offer_status(e,self.phasmo_shop_stock,self.phasmo_shop_checked,
            self.phasmo_shop_pending,counts,ready)} for e in self.phasmo_shop_stock if not local_coin_offer(e)]
        p,t = self.phasmo_goal_progress()
        return dict(mode=self.mode,status=self.status,ready=ready,name=self.name,room=self.room,
            maps=maps,checks=rows,gear=gear,shop=stock,
            activity=[self.room_activity.display(e,self.slot,self.name) for e in self.activity],
            demo_seed=self.demo_seed,
            hint=dict(cost=self.hint_cost,points=self.hint_points,items=sorted(self.hintable()) if ready else []),
            goal=dict(description=slot.get('phasmo_goal_description','Connect to a room'),progress=p,target=t,
                perfect=bool(slot.get('victory_perfect_investigation')),
                met=self.phasmo_goal_met(),sent=self.goal_sent,kind='souls' if slot.get('victory_goal')==1 else 'maps'),
            difficulty=unlocked_difficulty(slot,counts) or ('All unlocked' if slot else '—'),
            progressive=bool(slot.get('progressive_difficulty')),difficulty_count=counts[PROGRESSIVE_DIFFICULTY],
            coin=dict(total=counts[COIN],balance=balance(self.phasmo_shop_stock,self.phasmo_shop_checked-self.released_shop,self.phasmo_shop_pending,counts),
                spent=spent_coins(self.phasmo_shop_stock,self.phasmo_shop_checked-self.released_shop,self.phasmo_shop_pending)),
            souls=counts[SOUL],shop_enabled=bool(slot.get('shop_enabled')),
            victory_difficulty=DIFFICULTIES[slot['victory_difficulty']] if slot else '—')
