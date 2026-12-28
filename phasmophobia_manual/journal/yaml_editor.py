"""Round-trip ordinary player YAML using the canonical option schema."""
from .catalog import OPTIONS
from ..logic.constants import GAME_NAME

# Archipelago ProgressionBalancing named range values.
BALANCING_NAMES = {"disabled":0,"normal":50,"extreme":99}

def defaults():
    values = {}
    for key, row in OPTIONS.items():
        val = row['default']
        if row['type'] == 'Choice':
            val = next(name for name,number in row['values'].items() if number == val)
        elif row['type'] == 'Toggle':
            val = bool(val)
        values[key] = val
    return {'name':'PhasmoPlayer','description':'Phasmophobia Archipelago',
            'game': GAME_NAME, GAME_NAME:{'progression_balancing':50,'accessibility':'items',**values}}

def validate(doc):
    if not isinstance(doc, dict) or doc.get('game') != GAME_NAME or not isinstance(doc.get(GAME_NAME), dict):
        raise ValueError('Choose a single-player Phasmophobia (Manual) YAML.')
    if not isinstance(doc.get('name'), str) or not doc['name'].strip():
        raise ValueError('A player slot name is required.')
    settings = doc[GAME_NAME]
    for key,row in OPTIONS.items():
        value = settings.get(key)
        if row['type'] == 'Choice' and (not isinstance(value, str) or value not in row['values']):
            raise ValueError(f'{key}: choose one of '+', '.join(row['values'])+' (weighted choices are not supported).')
        if row['type'] == 'Range' and (type(value) is not int or not row['range_start'] <= value <= row['range_end']):
            raise ValueError(f'{key}: use {row["range_start"]}–{row["range_end"]}.')
        if row['type'] == 'Toggle' and type(value) is not bool:
            raise ValueError(f'{key}: use true or false.')
    if type(settings.get('progression_balancing')) is not int or not 0 <= settings['progression_balancing'] <= 99:
        raise ValueError('Progression balancing must be 0–99 (disabled, normal, or extreme).')
    if settings.get('accessibility') not in ('items','minimal','locations','full'):
        raise ValueError('Invalid accessibility setting.')
    return doc

def load_yaml(raw):
    import yaml
    try:
        doc = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        raise ValueError('Invalid YAML: '+str(exc)[:200]) from None
    if not isinstance(doc,dict) or doc.get('game') != GAME_NAME or not isinstance(doc.get(GAME_NAME),dict):
        raise ValueError('Only a single Phasmophobia (Manual) player YAML can be edited here.')
    # Preserve advanced Archipelago fields. Weighted choices aren't silently converted.
    base = defaults()
    supplied = doc[GAME_NAME]
    balancing = supplied.get('progression_balancing')
    if isinstance(balancing,str) and balancing.lower() in BALANCING_NAMES:
        supplied['progression_balancing'] = BALANCING_NAMES[balancing.lower()]
    for key,row in OPTIONS.items():
        value = supplied.get(key)
        if value is None:
            continue
        if row['type']=='Toggle' and type(value) is int and value in (0,1):
            supplied[key]=bool(value)
        elif row['type']=='Choice' and type(value) is int:
            supplied[key]=next((n for n,v in row['values'].items() if v==value),value)
    return validate({**base,**doc,GAME_NAME:{**base[GAME_NAME],**supplied}})

def dump_yaml(doc):
    import yaml
    return yaml.safe_dump(validate(doc), sort_keys=False, allow_unicode=True, default_flow_style=False)
