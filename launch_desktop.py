"""Phasmopelago Journal Windows desktop launcher; bundled by PyInstaller."""
import argparse
import ctypes
import json
import logging
import os
from pathlib import Path
import sys
import tempfile
import time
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
    # Importing webview alone does not initialize the Windows CLR. Check the
    # exact CLR/WinForms/Edge assembly imports on the packaged Windows binary.
    import clr
    import webview.platforms.winforms
    import webview.platforms.edgechromium
    from Microsoft.Web.WebView2.Core import CoreWebView2Environment
    version = CoreWebView2Environment.GetAvailableBrowserVersionString(None)
    assert version, 'Edge WebView2 runtime was not found.'
    logging.info('Native CLR, WinForms and WebView2 %s verified.', version)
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
            for asset in ('','app.js','style.css','art/maps.webp','art/phasmocoin.webp','art/equipment.webp','art/truck.webp','art/phasmopelago.webp'):
                with urllib.request.urlopen(base+asset,timeout=10) as result:
                    assert result.status==200 and result.read(20)
            logging.info('Packaged backend and assets verified.')
            # Actually open the Journal, wait for the native page to load and
            # verify the injected bridge round trip before closing it.
            manager=desktop.NativeWindowManager(webview,url)
            window=manager.create_main()
            failures=[]
            verified=[]
            def verify_window():
                try:
                    if not window.events.loaded.wait(35):
                        raise RuntimeError('Native Journal window did not load.')
                    deadline=time.monotonic()+15
                    while time.monotonic()<deadline:
                        available=window.evaluate_js("Boolean(window.pywebview && window.pywebview.api && window.pywebview.api.panels)")
                        if available:
                            break
                        time.sleep(.2)
                    else:
                        raise RuntimeError('Native JS bridge did not initialize.')
                    title=window.evaluate_js('document.title')
                    assert 'Phasmopelago Journal' in title
                    window.evaluate_js("void window.pywebview.api.panels().then(p=>document.documentElement.dataset.nativeSmoke=JSON.stringify(p))")
                    deadline=time.monotonic()+15
                    while time.monotonic()<deadline:
                        if window.evaluate_js("document.documentElement.dataset.nativeSmoke || ''")=='[]':
                            break
                        time.sleep(.2)
                    else:
                        raise RuntimeError('Native JS bridge round trip failed.')
                    deadline=time.monotonic()+15
                    while time.monotonic()<deadline:
                        # Narrow desktop viewports use an expandable dock.
                        # Exercise its real expansion button instead of treating
                        # deliberately collapsed mobile layout as a load failure.
                        window.evaluate_js("""(() => {
                          const body=document.querySelector('#truck-body'), toggle=document.querySelector('#truck-toggle');
                          if(body&&toggle&&getComputedStyle(body).display==='none'&&getComputedStyle(toggle).display!=='none'&&toggle.getAttribute('aria-expanded')!=='true')toggle.click();
                        })()""")
                        truck=window.evaluate_js("""(() => {
                          const image=document.querySelector('.truck-image'), item=document.querySelector('.truck-item'), body=document.querySelector('#truck-body');
                          return {viewport:innerWidth, src:image?.getAttribute('src'), naturalWidth:image?.naturalWidth, imageHeight:image?.getBoundingClientRect().height, itemHeight:item?.getBoundingClientRect().height, itemCount:document.querySelectorAll('.truck-item').length, display:body&&getComputedStyle(body).display};
                        })()""")
                        if truck and truck.get('naturalWidth',0)>0 and truck.get('imageHeight',0)>100 and (truck.get('itemHeight') or 0)>5:
                            break
                        time.sleep(.2)
                    else:
                        raise RuntimeError('Truck image or inventory icons did not render: '+str(truck))
                    logo=window.evaluate_js("Boolean(document.querySelector('.brand-icon')?.complete && document.querySelector('.brand-icon')?.naturalWidth)")
                    assert logo,'Phasmopelago emblem did not render'
                    # Test the styled confirmation rather than a system dialog.
                    window.evaluate_js("void confirmAction('Verify the confirmation popup','Test','Confirm').then(v=>document.documentElement.dataset.confirmSmoke=String(v))")
                    assert window.evaluate_js("document.querySelector('#confirmation').open")
                    window.evaluate_js("document.querySelector('#confirmation').close('cancel')")
                    deadline=time.monotonic()+4
                    while time.monotonic()<deadline:
                        if window.evaluate_js("document.documentElement.dataset.confirmSmoke || ''")=='false':break
                        time.sleep(.1)
                    else:raise RuntimeError('Styled confirmation did not cancel correctly.')
                    logging.info('Rendered truck details: %s',truck)
                    logging.info('Native Journal window, JS bridge and visible truck inventory verified.')
                    verified.append(True)
                except Exception as exc:
                    failures.append(exc)
                    logging.exception('Native window self-test failed')
                finally:
                    window.destroy()
            webview.start(verify_window,gui='edgechromium',debug=False,private_mode=True)
            if failures:
                raise failures[0]
            if not verified:
                raise RuntimeError('Native window exited before the smoke test completed.')
        finally:
            backend.close()

def main():
    args=argparse.ArgumentParser(description='Phasmopelago Journal desktop')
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
        desktop.run_desktop(webview)
        return 0
    except Exception as exc:
        logging.exception('Phasmopelago Journal could not start')
        if not opts.self_test:
            if 'Failed to resolve Python.Runtime.Loader.Initialize' in str(exc):
                startup_error('Windows could not load the bundled .NET bridge.\n\n'
                              'If you extracted this program from a ZIP, right-click the original trusted ZIP, choose Properties, and select Unblock if present, then extract to a new folder.\n\n'
                              'If this persists, send desktop.log from the Phasmopelago Journal folder under LocalAppData.')
                return 1
            startup_error('Phasmopelago Journal could not start.\n\n'+str(exc)[:300]+
                          '\n\nMake sure Microsoft Edge WebView2 Runtime is installed. See desktop.log in the Phasmopelago Journal folder under LocalAppData.')
        return 1

if __name__=='__main__':
    sys.exit(main())
