"""Phasmocoin Shop widgets, separate from the inherited Manual tracker."""
from CommonClient import logger
from ..logic.constants import COIN, PROGRESSIVE_DIFFICULTY, DIFFICULTIES, DIFFICULTY_UNLOCKS
from ..logic.victory import unlocked_difficulty
from ..shop.wallet import balance, milestone_progress, offer_status

class PhasmoShopPanelMixin:
    def refresh_phasmo_shop(self):
        # Import Kivy only when a GUI is actually being rendered.
        from kivy.metrics import dp
        from kivy.uix.label import Label
        from kivy.uix.scrollview import ScrollView
        from kivy.uix.gridlayout import GridLayout
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.button import Button
        if not hasattr(self, "phasmo_shop_panel"):
            return
        panel = self.phasmo_shop_panel
        panel.clear_widgets()
        ctx = self.ctx
        title = Label(text="Phasmocoin Shop", bold=True, font_size=dp(24), size_hint_y=None, height=dp(42))
        panel.add_widget(title)
        if not ctx.phasmo_slot_data:
            panel.add_widget(Label(text="Connect to a Phasmophobia v1.4.0 seed to see your shop."))
            return
        if not ctx.phasmo_slot_data.get("phasmo_shop_version"):
            panel.add_widget(Label(text="This seed predates the Phasmocoin Shop. Generate a new seed."))
            return
        counts = ctx.phasmo_counts()
        stock = ctx.phasmo_shop_stock
        available = balance(stock, ctx.phasmo_shop_checked, ctx.phasmo_shop_pending, counts)
        status = f"Available: {available} Phasmocoin   |   Received: {counts.get(COIN, 0)}" if ctx.phasmo_ready else "Synchronizing your wallet..."
        panel.add_widget(Label(text=status, bold=True, size_hint_y=None, height=dp(39), font_size=dp(19), color=(.93,.83,.42,1)))
        progress, target = ctx.phasmo_goal_progress()
        panel.add_widget(Label(text=f"{ctx.phasmo_goal_description or 'Goal'}  •  {progress}/{target}", size_hint_y=None, height=dp(34)))
        unlocked = unlocked_difficulty(ctx.phasmo_slot_data, counts)
        if unlocked:
            panel.add_widget(Label(text=f"Highest difficulty unlocked: {unlocked}", size_hint_y=None, height=dp(30)))
        if not ctx.phasmo_slot_data.get("shop_enabled"):
            panel.add_widget(Label(text="The shop is disabled for this seed."))
            return
        if not stock:
            panel.add_widget(Label(text="No eligible shop items were rolled for this seed."))
            return
        panel.add_widget(Label(text="Each offer is a permanent, one-time unlock. Stock is fixed for the seed.", size_hint_y=None, height=dp(32)))
        gate = stock[0].get("gate")
        if ctx.phasmo_slot_data.get("phasmo_shop_version", 0) >= 3:
            panel.add_widget(Label(text="Open from the start • Buy for yourself or send to another player.",
                                   size_hint_y=None, height=dp(34)))
        elif gate:
            progress, target = milestone_progress(gate, lambda name: counts.get(name, 0))
            panel.add_widget(Label(text=f"Shop opens after {target} {gate['label']} ({min(progress,target)}/{target}).",
                                   size_hint_y=None, height=dp(34)))
        scroll = ScrollView(do_scroll_x=False, bar_width=dp(10))
        rows = GridLayout(cols=1, padding=dp(5), spacing=dp(7), size_hint_y=None)
        rows.bind(minimum_height=rows.setter("height"))
        for entry in stock:
            row = BoxLayout(orientation="horizontal", spacing=dp(8), padding=dp(8), size_hint_y=None, height=dp(82))
            display_name = entry.get("item") or "Waiting for item"
            if display_name == PROGRESSIVE_DIFFICULTY and not entry.get("randomized"):
                level = counts.get(PROGRESSIVE_DIFFICULTY, 0)
                if level < DIFFICULTY_UNLOCKS:
                    display_name += " → " + DIFFICULTIES[level+1]
            if entry.get("randomized"):
                recipient = entry.get("recipient_name", "Unknown player")
                if entry.get("remote"):
                    display_name += f"\nFor {recipient}" + (" • Progression" if entry.get("advancement") else "")
                elif entry.get("item"):
                    display_name += "\nFor you"
            item_label = Label(text=display_name, halign="left", valign="middle", font_size=dp(17))
            item_label.bind(size=lambda obj, size: setattr(obj, "text_size", size))
            row.add_widget(item_label)
            row.add_widget(Label(text=(f'{entry["price"]} coins' if entry["price"] else "Free"), size_hint_x=None, width=dp(90), color=(.93,.83,.42,1)))
            state = offer_status(entry, stock, ctx.phasmo_shop_checked, ctx.phasmo_shop_pending, counts, ctx.phasmo_ready and bool(ctx.server))
            button = Button(text=state, size_hint_x=None, width=dp(150), disabled=state != "Buy",
                            background_color=(.23,.60,.47,1) if state=="Buy" else (.40,.42,.43,1))
            button.bind(on_release=lambda _, offer_id=entry["id"]: self.purchase_phasmo_item(offer_id))
            row.add_widget(button)
            rows.add_widget(row)
        scroll.add_widget(rows)
        panel.add_widget(scroll)

    def purchase_phasmo_item(self, offer_id):
        if not self.ctx.phasmo_buy(offer_id):
            logger.warning("Shop purchase unavailable. Check your balance and connection.")
        self.refresh_phasmo_shop()
