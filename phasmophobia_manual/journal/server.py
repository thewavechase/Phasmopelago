"""Loopback-only HTTP interface for the desktop-style Journal."""
import asyncio
import json
import secrets
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from .catalog import OPTIONS
from .session import Journal
from .yaml_editor import defaults, load_yaml, dump_yaml
from .preferences import Preferences

ASSETS = Path(__file__).with_name('static')
ART=('equipment','journal-paper','parchment','equipment-revised','truck','maps',
     'archipelago','motion-sensor','dots-projector','thermometer','spirit-igniter','phasmocoin','phasmopelago')
MIME = {'/':'text/html; charset=utf-8','/style.css':'text/css; charset=utf-8',
        '/app.js':'text/javascript; charset=utf-8',
        **{f'/art/{n}.webp':'image/webp' for n in ART}}
ASSET_NAMES = {'/':'index.html','/style.css':'style.css','/app.js':'app.js',
               **{f'/art/{n}.webp':f'art/{n}.webp' for n in ART}}

def start_http(journal, loop, preferences_path=None):
    token = secrets.token_urlsafe(32)
    preferences = Preferences(preferences_path)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass
        def respond(self, status, payload, content_type='application/json; charset=utf-8', cache='no-store'):
            data = payload if isinstance(payload,bytes) else json.dumps(payload,ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header('Content-Type',content_type)
            self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control',cache)
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(data)
        def authorized(self, api=False):
            host = '127.0.0.1:'+str(self.server.server_port)
            origin = self.headers.get('Origin')
            return (self.headers.get('Host')==host and (not origin or origin=='http://'+host)
                    and (not api or secrets.compare_digest(self.headers.get('X-Journal-Token',''),token)))
        def do_GET(self):
            path=urlsplit(self.path).path
            if not self.authorized(path.startswith('/api/')):
                return self.respond(403,{'error':'Unauthorized local request'})
            if path in ASSET_NAMES:
                return self.respond(200,(ASSETS/ASSET_NAMES[path]).read_bytes(),MIME[path],
                                    'private, max-age=86400' if path.startswith('/art/') else 'no-store')
            if path=='/api/options':
                return self.respond(200,{'schema':OPTIONS,'defaults':defaults(),'saved':preferences.get_yaml()})
            if path=='/api/preferences':
                return self.respond(200,{'preferences':preferences.get()})
            if path=='/api/state':
                async def state():
                    return {**journal.snapshot(), 'preferences':preferences.get()}
                try:
                    return self.respond(200,asyncio.run_coroutine_threadsafe(state(),loop).result(5))
                except Exception:
                    return self.respond(503,{'error':'Journal not responding'})
            self.respond(404,{'error':'Not found'})
        def do_POST(self):
            if not self.authorized(True):
                # Consume a bounded rejected request body before closing. On
                # Windows, closing a socket with unread POST data can reset the
                # connection instead of delivering the intended 403 response.
                try:
                    size=int(self.headers.get('Content-Length','0'))
                    if 0 < size <= 131072:
                        self.connection.settimeout(1)
                        self.rfile.read(size)
                except (OSError,ValueError):
                    pass
                return self.respond(403,{'error':'Unauthorized local request'})
            try:
                if self.headers.get('Content-Type','').split(';')[0] != 'application/json':
                    raise ValueError('JSON requests only')
                size=int(self.headers.get('Content-Length','0'))
                if not 0 < size <= 131072:
                    raise ValueError('Request too large or empty')
                data=json.loads(self.rfile.read(size))
                if not isinstance(data,dict):
                    raise ValueError('Invalid request.')
                path=urlsplit(self.path).path
                async def action():
                    if path=='/api/connect':
                        await journal.connect(str(data.get('room','')),str(data.get('name','')),str(data.get('password','')))
                    elif path=='/api/disconnect':
                        await journal.disconnect()
                    elif path=='/api/check':
                        await journal.perform('check',data.get('id'))
                    elif path=='/api/buy':
                        await journal.perform('buy',data.get('id'))
                    elif path=='/api/chat':
                        await journal.say(data.get('text'))
                    elif path=='/api/hint':
                        await journal.request_hint(data.get('item'))
                    elif path=='/api/goal':
                        await journal.perform('goal')
                    elif path=='/api/preferences':
                        return {'preferences':preferences.update(data)}
                    elif path=='/api/yaml/import':
                        return {'document':load_yaml(data.get('text',''))}
                    elif path=='/api/yaml/export':
                        return {'yaml':preferences.save_yaml(data.get('document')) if data.get('save') is True else dump_yaml(data.get('document'))}
                    else:
                        raise ValueError('Unknown action.')
                    return {'ok':True}
                result=asyncio.run_coroutine_threadsafe(action(),loop).result(12)
                self.respond(200,result)
            except (ValueError,TypeError,KeyError) as exc:
                self.respond(400,{'error':str(exc)[:300]})
            except ImportError:
                self.respond(400,{'error':'Install requirements-journal.txt first.'})
            except Exception:
                self.respond(503,{'error':'Action could not be confirmed. Refresh your state or reconnect.'})
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    server.daemon_threads=True
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server,'http://127.0.0.1:'+str(server.server_port)+'/#token='+token

async def main_async(open_browser=True):
    journal=Journal()
    server,url=start_http(journal,asyncio.get_running_loop())
    print('Phasmopelago Journal 2.0 Alpha 12\n'+url+'\nPress Ctrl+C to close.',flush=True)
    if open_browser:
        await asyncio.to_thread(webbrowser.open,url)
    try:
        await asyncio.Event().wait()
    finally:
        await journal.disconnect()
        await asyncio.to_thread(server.shutdown)
        server.server_close()
