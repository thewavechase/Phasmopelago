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
    'truck_width': 310,
    'activity_width': 330,
}

def valid_preference(key, value):
    if key not in DEFAULTS:
        return False
    if key in ('truck_width', 'activity_width'):
        return type(value) is int and 220 <= value <= 650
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
        return {k: raw[k] if valid_preference(k, raw.get(k)) else v for k, v in DEFAULTS.items()}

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
            temporary = None
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                # Atomic write; a new launch on another local port reads the same file.
                with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8',
                        dir=self.path.parent, prefix='.settings-', delete=False) as f:
                    temporary = Path(f.name)
                    json.dump(saved, f, indent=2)
                    f.write('\n')
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(temporary, self.path)
            except OSError:
                if temporary is not None:
                    try:
                        temporary.unlink(missing_ok=True)
                    except OSError:
                        pass
                raise ValueError('Could not save local settings. Check your user-folder permissions.') from None
            return saved
