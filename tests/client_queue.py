"""Exercise the actual Manual client button callbacks and outbox without Kivy or AP."""
import ast, asyncio, logging, time
from collections import Counter
from pathlib import Path
from types import SimpleNamespace as NS

root=Path(__file__).resolve().parents[1]/'phasmophobia_manual'
tree=ast.parse((root/'ManualClient.py').read_text())
scope=dict(asyncio=asyncio,time=time,logger=logging.getLogger(__name__),game_name='Phasmophobia (Manual)',SHOP_PREFIX="Shop Purchase - ",tracker_loaded=False,Counter=Counter,ClientStatus=NS(CLIENT_GOAL=30),Utils=NS(get_intended_text=lambda text,names:(text,text in names,'')))
from scripts.standalone_import import public_exports, load_pure_module
scope.update(public_exports('PhasmoConfig'))
scope.update(public_exports('PhasmoShop'))
def compile_nodes(nodes):
    exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'client-test','exec'),scope)
def extract_class(name,methods,as_name):
    original=next(n for n in ast.walk(tree) if isinstance(n,ast.ClassDef) and n.name==name)
    body=[m for m in original.body if isinstance(m,ast.FunctionDef) and m.name in methods]
    for m in body:m.decorator_list=[]
    compile_nodes([ast.ClassDef(name=as_name,bases=[],keywords=[],decorator_list=[],body=body)])
scope['TestClient']=load_pure_module('client.session').PhasmoSessionMixin
extract_class('ManualManager',{'location_button_callback'},'TestUI')
extract_class('ManualClientCommandProcessor',{'_cmd_send'},'TestCommand')
scope["ManualContext"]=scope["TestClient"]
compile_nodes([n for n in tree.body if isinstance(n,ast.AsyncFunctionDef) and n.name=='game_watcher_manual'])
C=scope['COIN'];M=scope['MAP_PREFIX'];shop=scope['SHOP_PREFIX'];S=scope['SOUL']
# AP has a set, not a list. Keep it as the exact same object throughout.
for base_state in ({999},[999]):
    ctx=scope['TestClient']()
    ctx.game=scope['game_name'];ctx.slot=1;ctx.server=True;ctx.phasmo_ready=True
    ctx.locations_checked=base_state;ctx.manual_pending_checks=set();ctx.phasmo_shop_pending=set();ctx.phasmo_shop_checked=set()
    ctx.checked_locations=set();ctx.missing_locations={1,2,3,4}
    ctx.phasmo_slot_data={'phasmo_shop_version':2,'victory_goal':1,'phasmo_goal_target':15}
    ctx.phasmo_shop_stock=[dict(id=2,location=shop+M+'A',item=M+'A',price=12),dict(id=3,location=shop+'Multiworld Offer 1',item='A gift',price=8,randomized=True,remote=True,recipient_slot=2)]
    ctx.location_names_to_id={'Check A':1,'Check B':4,**{e['location']:e['id'] for e in ctx.phasmo_shop_stock}}
    ctx.item_names_to_id={C:1,S:2}
    ctx.items_received=[NS(item=1,player=2,location=500+i) for i in range(20)]
    ctx.phasmo_accessible=lambda name:True
    ctx.phasmo_last_shop_send=0
    removed=[]
    ui=scope['TestUI']();ui.ctx=ctx;ui.are_top_controls_at_mouse_pos=lambda:False
    button=NS(text='Check A',parent=NS(remove_widget=lambda btn:removed.append(btn)))
    ui.location_button_callback(1,button)
    assert removed==[button] and ctx.manual_pending_checks=={1}
    ui.location_button_callback(1,button)
    assert removed==[button]
    cmd=scope['TestCommand']();cmd.ctx=ctx;cmd.output=lambda text:None
    assert cmd._cmd_send('Check B')
    assert not cmd._cmd_send('Check B')
    assert not cmd._cmd_send(shop+M+'A')
    assert ctx.phasmo_buy(2) and not ctx.phasmo_buy(2) and ctx.phasmo_buy(3)
    assert ctx.manual_pending_checks=={1,2,3,4}
    assert ctx.phasmo_shop_pending=={2,3}
    assert scope['balance'](ctx.phasmo_shop_stock,ctx.phasmo_shop_checked,ctx.phasmo_shop_pending,ctx.phasmo_counts())==0
    packets=[]
    async def run():
        ctx.exit_event=asyncio.Event();ctx.ui=None;ctx.set_deathlink=False;ctx.deathlink_out=False;ctx.phasmo_victory_requested=False;ctx.finished_game=False
        async def send(msgs):
            packets.extend(msgs);ctx.exit_event.set()
        ctx.send_msgs=send
        await scope['game_watcher_manual'](ctx)
    asyncio.run(run())
    assert packets==[{'cmd':'LocationChecks','locations':[1,2,3,4]},{'cmd':'Sync'}],packets
    assert ctx.locations_checked is base_state and list(base_state)==[999]
    assert ctx.manual_pending_checks=={1,2,3,4}
    # Same numeric location from another player's world is not our receipt.
    assert not ctx.manual_confirm_item_send({'type':'ItemSend','item':NS(player=2,location=3),'receiving':1})
    assert ctx.phasmo_shop_pending=={2,3}
    # Confirm the remote purchase even though buyer gets NO ReceivedItems.
    assert ctx.manual_confirm_item_send({'type':'ItemSend','item':NS(player=1,location=3),'receiving':2})
    assert ctx.phasmo_shop_checked=={3} and ctx.phasmo_shop_pending=={2}
    ctx.phasmo_acknowledge([1,2,4])
    assert ctx.phasmo_shop_checked=={2,3} and not ctx.manual_pending_checks and not ctx.phasmo_shop_pending
    assert ctx.checked_locations=={1,2,3,4} and not ctx.missing_locations
    assert scope['balance'](ctx.phasmo_shop_stock,ctx.phasmo_shop_checked,ctx.phasmo_shop_pending,ctx.phasmo_counts())==0
    assert ctx.locations_checked is base_state and list(base_state)==[999]
print('GUI button, /send, shop, network packet, duplicate click, remote receipt, and set/list compatibility tests passed.')
