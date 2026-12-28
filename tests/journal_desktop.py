import asyncio
import json
from pathlib import Path
import tempfile
import urllib.request
from urllib.parse import urlsplit,parse_qs
from enum import IntFlag
from types import SimpleNamespace
from scripts.standalone_import import load_pure_module

D=load_pure_module('journal.desktop')
J=load_pure_module('journal.session')
Y=load_pure_module('journal.yaml_editor')
K=load_pure_module('logic.constants')

class Event:
    def __init__(self):self.handlers=[]
    def __iadd__(self,fn):self.handlers.append(fn);return self
    def fire(self):
        for fn in self.handlers:fn()
class FixPoint(IntFlag):
    NORTH=1
    EAST=2
    WEST=4
class FakeWindow:
    def __init__(self, title, **kw):
        self.title=title;self.kw=kw;self.width=kw['width'];self.height=kw['height']
        self.events=SimpleNamespace(closed=Event())
        self.closed=False;self.native=None;self.choices=None;self.fix_point=None
    def destroy(self):
        self.closed=True;self.events.closed.fire()
    def restore(self):pass
    def show(self):pass
    def resize(self,w,h,fix_point):self.width=w;self.height=h;self.fix_point=fix_point
    def create_file_dialog(self,*a,**kw):return self.choices
class FakeWebview:
    FileDialog=SimpleNamespace(SAVE=1,OPEN=2)
    window=SimpleNamespace(FixPoint=FixPoint)
    def create_window(self,title,**kw):return FakeWindow(title,**kw)

def test_backend():
    with tempfile.TemporaryDirectory() as td:
        backend=D.Backend(demo=True,preferences_path=Path(td)/'settings.json')
        try:
            url=backend.start()
            parts=urlsplit(url)
            root=url.split('#')[0]
            token=parse_qs(parts.fragment)['token'][0]
            req=urllib.request.Request(root+'api/state',headers={'X-Journal-Token':token})
            state=json.loads(urllib.request.urlopen(req,timeout=5).read())
            assert state['ready'] and state['mode']=='demo'
            webview=FakeWebview();manager=D.NativeWindowManager(webview,url)
            main=manager.create_main();bridge=main.kw['js_api']
            assert 'desktop=1' in main.kw['url']
            assert bridge.open_panel('truck')==['truck']
            assert bridge.open_panel('truck')==['truck'] # no duplicate window
            truck=manager._window('truck')
            assert token in truck.kw['url'] and 'panel=truck' in truck.kw['url']
            assert truck.kw['js_api'].panels()==['truck']
            bridge.resize_dock('truck',55)
            assert main.width==1555 and main.fix_point & FixPoint.EAST
            bridge.resize_dock('activity',20)
            assert main.width==1575 and main.fix_point & FixPoint.WEST
            bridge.resize_dock('journal',100)
            assert main.width==1675 and main.fix_point & FixPoint.WEST
            assert bridge.dock_panel('truck')==[] and truck.closed
            for bad in ('https://example.com',None,'main'):
                try:bridge.open_panel(bad)
                except ValueError:pass
                else:raise AssertionError('Invalid window accepted')
            main.choices=(str(Path(td)/'player.yaml'),)
            assert bridge.save_yaml(Y.defaults())
            assert bridge.load_yaml()==Y.defaults()
            main.choices=None
            assert not bridge.save_yaml(Y.defaults())
            assert bridge.load_yaml() is None
            bridge.open_panel('activity')
            child=manager._window('activity')
            main.destroy()
            import time
            for _ in range(60):
                if child.closed:break
                time.sleep(.02)
            assert child.closed and manager.exiting
        finally:
            backend.close()
        assert not backend.thread.is_alive()

async def test_release():
    # Check every permission, including servers that omitted permissions.
    for permission,manual in [(None,True),(0,False),(1,True),(2,True),(6,False),(7,False)]:
        j=J.Journal();await j.demo()
        j.mode='live';j.release_permission=permission
        j.items_received.extend(j.item(K.SOUL) for _ in range(j.phasmo_slot_data['phasmo_goal_target']))
        p=[]
        async def send(*packets):p.extend(packets)
        j.send=send
        before=set(j.missing_locations)
        await j.perform('goal')
        assert p[0]=={'cmd':'StatusUpdate','status':30}
        assert (p[1:]==[{'cmd':'Say','text':'!release'}])==manual
        assert j.missing_locations==before # no fabricated live checks
        try:await j.perform('goal')
        except ValueError:pass
        else:raise AssertionError('Repeated victory accepted')
    j=J.Journal();await j.demo()
    j.items_received.extend(j.item(K.SOUL) for _ in range(j.phasmo_slot_data['phasmo_goal_target']))
    spent=j.snapshot()['coin']['spent'];assert j.missing_locations
    await j.perform('goal')
    assert not j.missing_locations
    assert j.snapshot()['coin']['spent']==spent
    assert all(e['status']=='Released' for e in j.snapshot()['shop'])

if __name__=='__main__':
    test_backend()
    asyncio.run(test_release())
    print('PASS: shared native backend, URL isolation, panel life cycle, outward resize, native YAML dialogs, victory release permissions and demo release.')
