"""Phasmopelago Journal Windows desktop launcher; bundled by PyInstaller."""
import argparse
import ctypes
import json
import logging
import os
from pathlib import Path
import sys
import tempfile
import urllib.request
import urllib.parse
from scripts.standalone_import import load_pure_module

def log_path():
    root=Path(os.environ.get('LOCALAPPDATA') or Path.home())
    directory=root/'Phasmopelago Journal'
    directory.mkdir(parents=True,exist_ok=True)
    return directory/'desktop.log'

def startup_error(message):
    if sys.platform=='win32':
        ctypes.windll.user32.MessageBoxW(None,message,'Phasmopelago Journal',0x10)
    else:
        print(message,file=sys.stderr)

def self_test(desktop):
    # Run in the packaged executable on Windows CI, verifying every required
    # pure module, data file, HTTP token and native-host package import.
    import webview
    with tempfile.TemporaryDirectory() as temporary:
        backend=desktop.Backend(demo=True,preferences_path=Path(temporary)/'settings.json')
        try:
            url=backend.start()
            parts=urllib.parse.urlsplit(url)
            token=urllib.parse.parse_qs(parts.fragment)['token'][0]
            base=urllib.parse.urlunsplit((parts.scheme,parts.netloc,parts.path,'',''))
            request=urllib.request.Request(base+'api/state',headers={'X-Journal-Token':token})
            with urllib.request.urlopen(request,timeout=10) as response:
                state=json.load(response)
            assert state['ready'] and state['mode']=='demo' and state['gear'] and state['maps']
            assert state['hint']['items']
            for asset in ('','app.js','style.css','art/maps.webp','art/phasmocoin.webp','art/equipment.webp'):
                with urllib.request.urlopen(base+asset,timeout=10) as result:
                    assert result.status==200 and result.read(20)
            logging.info('Packaged backend and assets verified.')
        finally:
            backend.close()

def main():
    args=argparse.ArgumentParser(description='Phasmopelago Journal desktop')
    args.add_argument('--demo',action='store_true')
    args.add_argument('--self-test',action='store_true',help=argparse.SUPPRESS)
    opts=args.parse_args()
    try:
        path=log_path()
        logging.basicConfig(filename=path,level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
        desktop=load_pure_module('journal.desktop')
        if opts.self_test:
            self_test(desktop)
            return 0
        if sys.platform!='win32':
            raise RuntimeError('This desktop preview targets Windows. Use launch_journal.py on other platforms.')
        import webview
        desktop.run_desktop(webview,demo=opts.demo)
        return 0
    except Exception as exc:
        logging.exception('Phasmopelago Journal could not start')
        if not opts.self_test:
            startup_error('Phasmopelago Journal could not start.\n\n'+str(exc)[:300]+
                          '\n\nMake sure Microsoft Edge WebView2 Runtime is installed. See desktop.log in the Phasmopelago Journal folder under LocalAppData.')
        return 1

if __name__=='__main__':
    sys.exit(main())
