"""User-side presentation preferences. Never stores room names or passwords."""
import json
import os
import tempfile
from pathlib import Path
from threading import RLock

DEFAULTS = {
    'confirm_checks': True,
    'confirm_shop_purchases': True,
    'show_activity_log': True,
    'show_truck_inventory': True,
    'hide_starter_equipment': False,
    'dark_mode': False,
    'truck_share': 215,
    'journal_share': 555,
    'activity_share': 230,
    'truck_icon_size': 72,
    'activity_black': False,
    'activity_font_size': 15,
}

def valid_preference(key, value):
    if key not in DEFAULTS:
        return False
    if key in ('truck_share', 'journal_share', 'activity_share'):
        return type(value) is int and 1 <= value <= 1000
    if key == 'activity_font_size':
        return type(value) is int and 12 <= value <= 24
    if key == 'truck_icon_size':
        return type(value) is int and 24 <= value <= 80
    return type(value) is bool

def settings_path():
    if os.name == 'nt':
        root = Path(os.environ.get('APPDATA') or Path.home() / 'AppData' / 'Roaming')
        return root / 'PhasmophobiaJournal' / 'settings.json'
    root = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config')
    return root / 'phasmophobia-journal' / 'settings.json'

class Preferences:
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else settings_path()
        self.lock = RLock()

    def _load(self):
        try:
            raw = json.loads(self.path.read_text(encoding='utf-8'))
        except (OSError, ValueError, UnicodeError):
            raw = {}
        if not isinstance(raw, dict):
            raw = {}
        if 'truck_share' not in raw and raw.get('truck_icon_size') == 40:
            raw['truck_icon_size'] = DEFAULTS['truck_icon_size']
        values={k: raw[k] if valid_preference(k, raw.get(k)) else v for k, v in DEFAULTS.items()}
        layout_keys=('truck_share','journal_share','activity_share')
        if sum(values[k] for k in layout_keys)!=1000:
            values.update({k: DEFAULTS[k] for k in layout_keys})
        return values

    def get(self):
        with self.lock:
            return self._load()

    def update(self, data):
        if not isinstance(data, dict) or not data:
            raise ValueError('Choose at least one preference.')
        if any(not valid_preference(k, v) for k, v in data.items()):
            raise ValueError('Unknown preference or invalid value.')
        with self.lock:
            saved = {**self._load(), **data}
            if sum(saved[k] for k in ('truck_share','journal_share','activity_share'))!=1000:
                raise ValueError('Layout proportions must total 1000.')
            self._write(self.path, json.dumps(saved, indent=2) + '\n')
            return saved

    @staticmethod
    def _write(path, content):
        temporary = None
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8',
                    dir=path.parent, prefix='.settings-', delete=False) as f:
                temporary = Path(f.name)
                f.write(content)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temporary, path)
        except OSError:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass
            raise ValueError('Could not save local settings. Check your user-folder permissions.') from None

    def get_yaml(self):
        from .yaml_editor import load_yaml
        with self.lock:
            try:
                return load_yaml(self.path.with_name('player.yaml').read_text(encoding='utf-8'))
            except (OSError, ValueError, UnicodeError):
                return None

    def save_yaml(self, document):
        from .yaml_editor import dump_yaml
        with self.lock:
            text = dump_yaml(document)
            self._write(self.path.with_name('player.yaml'), text)
            return text

