"""Headless widget smoke test for the separated shop presentation mixin.

No Kivy renderer is used. Test that the actual widget-building method displays
connection/stock states, creates enabled purchase buttons, and forwards IDs.
"""
import logging
import sys
from types import ModuleType, SimpleNamespace as NS

from scripts.standalone_import import load_pure_module

class Widget:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)
        self.children = []
        self.callbacks = {}
    def add_widget(self, widget):
        self.children.append(widget)
    def clear_widgets(self):
        self.children.clear()
    def bind(self, **callbacks):
        self.callbacks.update(callbacks)
    def setter(self, name):
        return lambda _, value: setattr(self, name, value)

def module(name, **attrs):
    m = ModuleType(name)
    m.__dict__.update(attrs)
    sys.modules[name] = m

module("CommonClient", logger=logging.getLogger(__name__))
module("kivy")
module("kivy.uix")
module("kivy.metrics", dp=lambda n:n)
for name, cls in (("label","Label"),("scrollview","ScrollView"),("gridlayout","GridLayout"),
                  ("boxlayout","BoxLayout"),("button","Button")):
    module(f"kivy.uix.{name}", **{cls: type(cls,(Widget,),{})})

class Panel(load_pure_module("client.shop_panel").PhasmoShopPanelMixin):
    pass

panel = Panel()
panel.phasmo_shop_panel = Widget()
bought = []
panel.ctx = NS(phasmo_slot_data={}, phasmo_goal_description="Perfect investigations: 6 maps (Nightmare)",
               phasmo_shop_stock=[], phasmo_shop_checked=set(), phasmo_shop_pending=set(), server=True,
               phasmo_ready=True, phasmo_counts=lambda:{"Phasmocoin":8},
               phasmo_goal_progress=lambda:(0,6), phasmo_buy=lambda id: bought.append(id) or True)
def descendants(w):
    for child in w.children:
        yield child
        yield from descendants(child)
def labels():
    return [getattr(w,"text","") for w in descendants(panel.phasmo_shop_panel)]
panel.refresh_phasmo_shop()
assert any("Connect to" in s for s in labels())
panel.ctx.phasmo_slot_data={"phasmo_shop_version":3,"shop_enabled":True,"progressive_difficulty":True}
panel.refresh_phasmo_shop()
assert any("No eligible shop items" in s for s in labels())
panel.ctx.phasmo_shop_stock=[dict(id=90,item="Progressive Difficulty",price=6),
                              dict(id=91,item="Example remote item",price=4,randomized=True,remote=True,recipient_name="Friend",advancement=True)]
panel.refresh_phasmo_shop()
assert any("Intermediate" in s for s in labels())
assert any("For Friend" in s for s in labels())
button=next(w for w in descendants(panel.phasmo_shop_panel) if w.__class__.__name__=="Button")
assert button.text=="Buy" and not button.disabled
button.callbacks["on_release"](button)
assert bought==[90]
panel.ctx.phasmo_shop_pending={90}
panel.refresh_phasmo_shop()
assert "Pending" in labels() and "Need 2 more" in labels()
print("Shop panel connection, empty stock, difficulty, remote offer, purchase and pending states passed.")
