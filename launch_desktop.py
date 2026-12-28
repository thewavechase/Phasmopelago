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
                    # Validate real WebView2 grid bounds and the independent activity settings.
                    native_width=window.width
                    layout=window.evaluate_js("""(() => {
                      const w=document.querySelector('#workspace'),t=document.querySelector('#truck-inventory'),
                        j=document.querySelector('#main-content'),a=document.querySelector('#activity-dock');
                      const rect=e=>e.getBoundingClientRect();
                      const before={truck:rect(t).width,journal:rect(j).width,activity:rect(a).width,viewport:innerWidth};
                      if(innerWidth>740){
                        resizeDivider('truck',24);
                        const after={truck:rect(t).width,journal:rect(j).width,activity:rect(a).width,viewport:innerWidth};
                        if(!(after.truck>before.truck+5&&after.journal<before.journal-5&&Math.abs(after.activity-before.activity)<3))
                          throw Error('Resizing the left divider did not redistribute space: '+JSON.stringify({before,after}));
                        Object.assign(preferences,LAYOUT_DEFAULTS);resizeLayout();
                      }
                      const result={before,windowFit:rect(w).right<=document.documentElement.clientWidth+1,
                        noOverflow:document.documentElement.scrollWidth<=innerWidth+1,
                        tabs:[...document.querySelectorAll('.nav')].every(e=>rect(e).width>0&&rect(e).right<=innerWidth),
                        checksAdjacent:rect(document.querySelector('.discoveries-grid').children[1]).left>rect(document.querySelector('.discoveries-grid').children[0]).left,
                        iconDefault:preferences.truck_icon_size,chatDisabled:document.querySelector('#activity-message').disabled};
                      preferences.activity_black=true;preferences.activity_font_size=19;applyPreferences();
                      result.logColor=getComputedStyle(a).backgroundColor;
                      result.logFont=getComputedStyle(document.querySelector('.activity-row')).fontSize;
                      preferences.activity_black=false;preferences.activity_font_size=15;applyPreferences();
                      return result;
                    })()""")
                    assert window.width==native_width,'Dock resizing changed native window dimensions'
                    assert layout['windowFit'] and layout['noOverflow'] and layout['tabs'],layout
                    assert layout['checksAdjacent'] and layout['iconDefault']==72 and layout['chatDisabled'],layout
                    assert layout['logColor']=='rgb(0, 0, 0)' and layout['logFont']=='19px',layout
                    logging.info('Viewport layout and console verified: %s',layout)
                    shop=window.evaluate_js("""(() => {
                      const truck=document.querySelector('#truck-summary .shop-shortcut'),journal=document.querySelector('.section-nav .shop-shortcut');
                      const badges=[truck?.querySelector('.nav-count')?.textContent,journal?.querySelector('.nav-count')?.textContent];
                      if(!truck||!journal)throw Error('Shop entry points are missing');
                      truck.click();const fromTruck=page==='shop';document.querySelector('#page [data-action="nav:journal"]').click();const backFromTruck=page==='journal';
                      document.querySelector('.section-nav .shop-shortcut').click();const fromJournal=page==='shop';document.querySelector('#page [data-action="nav:journal"]').click();const backFromJournal=page==='journal';
                      return {badges,expected:String(affordableShopCount()),fromTruck,fromJournal,backFromTruck,backFromJournal,topShop:!!document.querySelector('.nav[data-page=shop]')};
                    })()""")
                    assert shop['fromTruck'] and shop['fromJournal'] and shop['backFromTruck'] and shop['backFromJournal'] and not shop['topShop'] and shop['badges']==[shop['expected']]*2,shop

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
