"""Phasmophobia network check queue, receipts, goal and shop interaction."""
from ..logic.constants import GAME_NAME as game_name
from ..logic.requirements import actual_location_accessible
from ..logic.victory import goal_progress
from ..shop.wallet import offer_status, received_counts

class PhasmoSessionMixin:
    def phasmo_counts(self):
        return received_counts(self.items_received, getattr(self, "item_names_to_id", {}))

    def phasmo_goal_progress(self):
        return goal_progress(self.phasmo_slot_data, self.phasmo_counts())

    def phasmo_goal_met(self):
        progress, target = self.phasmo_goal_progress()
        return self.phasmo_ready and target > 0 and progress >= target

    def phasmo_accessible(self, name):
        return self.game == game_name and self.phasmo_ready and actual_location_accessible(
            self.get_location_by_name(name), self.phasmo_slot_data, self.phasmo_counts())

    def queue_manual_check(self, location_id):
        if not self.server or self.slot is None or location_id not in self.missing_locations:
            return False
        if location_id in self.manual_pending_checks:
            return False
        self.manual_pending_checks.add(location_id)
        self.syncing = True
        return True

    def manual_confirm_checks(self, checked):
        confirmed = {loc for loc in checked if isinstance(loc, int) and loc >= 0}
        self.manual_pending_checks.difference_update(confirmed)
        self.phasmo_shop_checked.update(confirmed & {entry["id"] for entry in self.phasmo_shop_stock})
        self.phasmo_shop_pending.difference_update(self.phasmo_shop_checked)
        # A validated server receipt also corrects UI state on AP versions
        # that do not echo RoomUpdate to the client that sent the check.
        self.checked_locations.update(confirmed)
        self.missing_locations.difference_update(confirmed)

    def manual_confirm_item_send(self, args):
        if args.get("type") != "ItemSend":
            return False
        item = args.get("item")
        if isinstance(item, dict):
            source, location = item.get("player"), item.get("location")
        else:
            source, location = getattr(item, "player", None), getattr(item, "location", None)
        if self.slot is None or source != self.slot or not isinstance(location, int) or location < 0:
            return False
        self.manual_confirm_checks({location})
        return True

    def phasmo_buy(self, offer_id):
        offer = next((e for e in self.phasmo_shop_stock if e["id"] == offer_id), None)
        if offer is None or not self.server or not self.phasmo_ready:
            return False
        if self.location_names_to_id.get(offer["location"]) != offer_id or offer_id not in self.missing_locations:
            return False
        if offer_status(offer, self.phasmo_shop_stock, self.phasmo_shop_checked,
                        self.phasmo_shop_pending, self.phasmo_counts(), True) != "Buy":
            return False
        if not self.queue_manual_check(offer_id):
            return False
        self.phasmo_shop_pending.add(offer_id)
        return True

    def phasmo_acknowledge(self, checked=()):
        # ReceivedItems confirms own rewards; RoomUpdate and ItemSend
        # confirm checks regardless of which player receives the item.
        confirmed = set(checked)
        confirmed.update(item.location for item in self.items_received
                         if self.slot is not None and getattr(item, "player", None) == self.slot
                         and isinstance(getattr(item, "location", None), int))
        self.manual_confirm_checks(confirmed)
