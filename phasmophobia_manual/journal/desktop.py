"""Native-window host for the same single authenticated Journal session.

No native UI dependency is imported here, so the host and its lifecycle can be
tested with a fake window toolkit on any OS.
"""
import asyncio
import logging
import re
import threading
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, urlencode

from .server import start_http
from .session import Journal
from .yaml_editor import load_yaml, dump_yaml

TITLE = 'Phasmopelago Journal'
VERSION = '2.0.0-alpha7'
PANELS = {
    'journal': ('Journal', 1000, 850),
    'truck': ('Truck inventory', 460, 760),
    'activity': ('Activity log', 460, 790),
}

class Backend:
    """A single asyncio loop and authenticated loopback server for every window."""
    def __init__(self, demo=False, preferences_path=None):
        self.demo = demo
        self.preferences_path = preferences_path
        self.ready = threading.Event()
        self.thread = threading.Thread(target=self._run, name='journal-backend', daemon=True)
        self.url = None
        self.error = None
        self.loop = None
        self.stop_event = None

    def start(self):
        self.thread.start()
        if not self.ready.wait(25):
            raise RuntimeError('The Journal backend did not start.')
        if self.error:
            raise RuntimeError('The Journal backend could not start.') from self.error
        return self.url

    def _run(self):
        try:
            asyncio.run(self._serve())
        except Exception as exc:
            self.error = exc
            self.ready.set()
            logging.exception('Journal backend failed')

    async def _serve(self):
        self.loop = asyncio.get_running_loop()
        self.stop_event = asyncio.Event()
        journal = Journal()
        server = None
        try:
            if self.demo:
                await journal.demo()
            server, self.url = start_http(journal, self.loop, self.preferences_path)
            self.ready.set()
            await self.stop_event.wait()
        finally:
            # Disconnect once when the application closes, not when a dock closes.
            await journal.disconnect()
            if server is not None:
                await asyncio.to_thread(server.shutdown)
                server.server_close()

    def close(self):
        if self.loop is not None and self.stop_event is not None and self.loop.is_running():
            self.loop.call_soon_threadsafe(self.stop_event.set)
        if self.thread.is_alive():
            self.thread.join(timeout=8)


class NativeWindowManager:
    """Restricted bridge: only known local windows and interactive YAML dialogs."""
    def __init__(self, webview, base_url):
        self.webview = webview
        self.base_url = base_url
        self.windows = {}
        self.lock = threading.RLock()
        self.exiting = False

    def _url(self, role):
        parts = urlsplit(self.base_url)
        if role != 'main' and role not in PANELS:
            raise ValueError('Unknown window.')
        query = {'desktop':'1'}
        if role != 'main':
            query['panel'] = role
        return urlunsplit((parts.scheme,parts.netloc,parts.path,urlencode(query),parts.fragment))

    def _window(self, role):
        with self.lock:
            return self.windows.get(role)

    def _create(self, role):
        with self.lock:
            if self.exiting:
                raise RuntimeError('Journal is closing.')
            if role in self.windows:
                return self.windows[role]
            title,width,height = (TITLE,1500,900) if role=='main' else PANELS[role]
            full_title=TITLE if role=='main' else title+' · '+TITLE
            window = self.webview.create_window(
                full_title, url=self._url(role), js_api=WindowBridge(self,role),
                width=width, height=height, min_size=(360,400) if role!='main' else (800,560),
                resizable=True, text_select=True, background_color='#281b13')
            self.windows[role] = window
            window.events.closed += lambda *args: self._closed(role,window)
            return window

    def create_main(self):
        return self._create('main')

    def panels(self):
        with self.lock:
            return [r for r in PANELS if r in self.windows]

    def open_panel(self, role):
        if not isinstance(role,str) or role not in PANELS:
            raise ValueError('Unknown panel.')
        return self._create(role)

    def close_panel(self, role):
        if not isinstance(role,str) or role not in PANELS:
            raise ValueError('Unknown panel.')
        window = self._window(role)
        if window is not None:
            window.destroy()

    def focus_panel(self, role):
        if not isinstance(role,str) or role not in PANELS:
            raise ValueError('Unknown panel.')
        window = self._window(role)
        if window is not None:
            window.restore()
            window.show()
            # WinForms can activate a visible existing window without a permanent
            # always-on-top state. On non-Windows toolkits restore/show suffices.
            try:
                native=window.native
                if native is not None and hasattr(native,'Activate'):
                    from System import Action
                    if native.InvokeRequired:
                        native.BeginInvoke(Action(lambda: native.Activate()))
                    else:
                        native.Activate()
            except Exception:
                logging.debug('Native focus unavailable', exc_info=True)

    def _closed(self, role, window):
        children=[]
        with self.lock:
            if self.windows.get(role) is window:
                self.windows.pop(role,None)
            if role=='main':
                self.exiting=True
                children=[self.windows[r] for r in PANELS if r in self.windows]
        # No lock while closing native windows, which invoke their closed event.
        if children:
            def close_children():
                for child in children:
                    try:
                        child.destroy()
                    except Exception:
                        logging.exception('Could not close detached panel')
            threading.Thread(target=close_children, daemon=True).start()

    def resize_dock(self, side, delta):
        if side not in ('truck','activity') or type(delta) is not int or not -430<=delta<=430:
            raise ValueError('Invalid dock resize.')
        window=self._window('main')
        if window is None or not delta:
            return
        width=max(800,min(4500,window.width+delta))
        # Pin the opposite edge: widening the truck extends left, widening
        # activity extends right. WebView2/WinForms handles OS bounds.
        fix=self.webview.window.FixPoint.NORTH | (self.webview.window.FixPoint.EAST if side=='truck' else self.webview.window.FixPoint.WEST)
        window.resize(width,window.height,fix_point=fix)

    def save_yaml(self, role, document):
        # Validate again even when the renderer already generated its preview.
        yaml_text=dump_yaml(document)
        filename=re.sub(r'[^a-zA-Z0-9_-]','_',document['name'])[:100] or 'PhasmoPlayer'
        window=self._window(role)
        if window is None:
            raise RuntimeError('Window closed.')
        choice=window.create_file_dialog(
            self.webview.FileDialog.SAVE,save_filename=filename+'.yaml',
            file_types=('YAML files (*.yaml;*.yml)',))
        if not choice:
            return False
        selected=choice[0] if isinstance(choice,(tuple,list)) else choice
        target=Path(selected)
        if target.suffix.lower() not in ('.yaml','.yml'):
            raise ValueError('Choose a filename ending in .yaml or .yml.')
        target.write_text(yaml_text,encoding='utf-8')
        return True

    def load_yaml(self, role):
        window=self._window(role)
        if window is None:
            raise RuntimeError('Window closed.')
        choice=window.create_file_dialog(
            self.webview.FileDialog.OPEN,allow_multiple=False,
            file_types=('YAML files (*.yaml;*.yml)',))
        if not choice:
            return None
        selected=choice[0] if isinstance(choice,(tuple,list)) else choice
        target=Path(selected)
        if target.stat().st_size>100000:
            raise ValueError('YAML file too large.')
        return load_yaml(target.read_text(encoding='utf-8-sig'))


class WindowBridge:
    """Only public methods are exposed to JS. No arbitrary filesystem/URL access."""
    def __init__(self, manager, role):
        self._manager=manager
        self._role=role

    def panels(self):
        return self._manager.panels()

    def open_panel(self, role):
        if self._role!='main':
            raise ValueError('Open panels from the main window.')
        self._manager.open_panel(role)
        return self.panels()

    def dock_panel(self, role):
        if self._role!='main' and self._role!=role:
            raise ValueError('This window cannot dock another panel.')
        self._manager.close_panel(role)
        return self.panels()

    def focus_panel(self, role):
        if self._role!='main':
            raise ValueError('Focus panels from the main window.')
        self._manager.focus_panel(role)
        return self.panels()

    def resize_dock(self, side, delta):
        if self._role!='main':
            raise ValueError('Resize docks from the main window.')
        self._manager.resize_dock(side,delta)
        return True

    def save_yaml(self, document):
        if self._role!='main':
            raise ValueError('Use the main window to edit YAML.')
        return self._manager.save_yaml(self._role,document)

    def load_yaml(self):
        if self._role!='main':
            raise ValueError('Use the main window to edit YAML.')
        return self._manager.load_yaml(self._role)


def run_desktop(webview, demo=False):
    backend=Backend(demo=demo)
    try:
        url=backend.start()
        manager=NativeWindowManager(webview,url)
        manager.create_main()
        # Our interface uses only this loopback server, not external websites.
        webview.settings['OPEN_EXTERNAL_LINKS_IN_BROWSER']=False
        webview.settings['ALLOW_DOWNLOADS']=False
        webview.start(gui='edgechromium',debug=False,private_mode=True)
    finally:
        backend.close()
