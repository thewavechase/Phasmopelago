"""Room-scoped player and item name resolution for live AP item transfers."""
from .catalog import ITEM_IDS, LOCATION_NAMES
from ..logic.constants import GAME_NAME

def item_color(name, flags=0):
    if name == 'Phasmocoin':
        return 'coin'
    if name in ('Soul','Souls'):
        return 'soul'
    flags = flags if type(flags) is int else 0
    return 'progression' if flags & 1 else 'useful' if flags & 2 else 'trap' if flags & 4 else 'filler'

def styled(text, name, flags=0):
    return dict(text=text, item_name=name, item_color=item_color(name, flags))

class RoomActivity:
    def __init__(self):
        self.team = None
        self.players = {}
        self.games = {}
        self.item_names = {GAME_NAME:{v:k for k,v in ITEM_IDS.items()}}
        self.location_names = {GAME_NAME:LOCATION_NAMES.copy()}
        self.seen = set()

    def update_players(self, packet):
        if isinstance(packet.get('team'), int):
            self.team = packet['team']
        slot_info = packet.get('slot_info', {})
        if isinstance(slot_info, dict):
            for raw, info in slot_info.items():
                try:
                    slot = int(raw)
                except (ValueError, TypeError):
                    continue
                if isinstance(info, dict):
                    if isinstance(info.get('name'), str):
                        self.players.setdefault(slot, info['name'])
                    if isinstance(info.get('game'), str):
                        self.games[slot] = info['game']
        for player in packet.get('players', []):
            if isinstance(player, (tuple, list)) and len(player) >= 4:
                player = dict(zip(('team','slot','alias','name'), player))
            if not isinstance(player, dict) or type(player.get('slot')) is not int:
                continue
            if self.team is not None and player.get('team') != self.team:
                continue
            self.players[player['slot']] = str(player.get('alias') or player.get('name') or f"Player {player['slot']}")

    def update_package(self, packet):
        for game,data in packet.get('data', {}).get('games', {}).items():
            if isinstance(data, dict) and isinstance(data.get('item_name_to_id'), dict):
                self.item_names[game] = {i:n for n,i in data['item_name_to_id'].items() if type(i) is int}
            if isinstance(data, dict) and isinstance(data.get('location_name_to_id'), dict):
                self.location_names[game] = {i:n for n,i in data['location_name_to_id'].items() if type(i) is int}

    def missing_games(self):
        return sorted(set(self.games.values()) - set(self.item_names))

    def transfer(self, source, recipient, item, location, own_slot, flags=0):
        if any(type(x) is not int for x in (source, recipient, item, location)):
            return None
        key = (source, recipient, item, location)
        # Ordinary locations are one-time transfers. A /send or other special
        # negative-location grant can repeat, so only deduplicate real checks.
        if location >= 0:
            if key in self.seen:
                return None
            self.seen.add(key)
        kind = 'received' if recipient == own_slot else 'sent' if source == own_slot else 'other'
        return dict(kind=kind, mine=kind!='other', source=source, recipient=recipient,
                    item=item, location=location, flags=flags)

    def player_name(self, slot, own_slot, own_name):
        if slot == own_slot:
            return own_name
        if slot == 0:
            return 'Server'
        return self.players.get(slot, f'Player {slot}')

    def hint(self, packet, own_slot):
        item = packet.get('item')
        recipient = packet.get('receiving')
        if not isinstance(item, dict) or any(type(x) is not int for x in
                (recipient, item.get('player'), item.get('item'), item.get('location'))):
            return None
        source = item['player']
        return dict(kind='hint', mine=own_slot in (source, recipient), source=source,
                    recipient=recipient, item=item['item'], location=item['location'],
                    flags=item.get('flags', 0), found=bool(packet.get('found')))

    def display(self, row, own_slot, own_name):
        if 'item' not in row:
            return row
        source, recipient, item = row['source'], row['recipient'], row['item']
        sender = self.player_name(source,own_slot,own_name)
        receiver = self.player_name(recipient,own_slot,own_name)
        game = GAME_NAME if recipient==own_slot else self.games.get(recipient)
        name = self.item_names.get(game,{}).get(item) or self.item_names.get('Archipelago',{}).get(item) or f'Item #{item}'
        if row['kind']=='hint':
            source_game = GAME_NAME if source==own_slot else self.games.get(source)
            location = self.location_names.get(source_game,{}).get(row['location'],f"Location #{row['location']}")
            text = f"Hint: {receiver}'s {name} is at {location} in {sender}'s world" + (' (found)' if row.get('found') else '')
        elif source == recipient:
            text = f'{receiver} found {name}'
        elif recipient == own_slot:
            text = f'Received {name} from {sender}'
        elif source == own_slot:
            text = f'Sent {name} to {receiver}'
        else:
            text = f'{sender} sent {name} to {receiver}'
        return dict(**styled(text[:500],name,row.get('flags',0)),kind=row['kind'],mine=row['mine'])
