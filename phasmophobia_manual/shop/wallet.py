"""Pure purchase status, receipt costs and received item accounting.

The gate checks are retained for old rooms only; newly generated shops are open.
"""
from collections import Counter
from ..logic.constants import COIN, SOUL, PROGRESSIVE_DIFFICULTY, DIFFICULTY_UNLOCKS

def milestone_progress(gate, count_item):
    if not gate:
        return 0, 0
    received = sum((count_item(name) > 0) if gate["mode"] == "distinct"
                   else count_item(name) for name in gate["items"])
    return received, gate["count"]

def shop_accessible(entry, count_item):
    progress, target = milestone_progress(entry.get("gate"), count_item)
    return progress >= target and count_item(PROGRESSIVE_DIFFICULTY) >= entry.get("difficulty_min", 0)

def spent_coins(stock, checked, pending=()):
    paid = set(checked) | set(pending)
    return sum(entry["price"] for entry in stock if entry["id"] in paid)

def balance(stock, checked, pending, received):
    return received.get(COIN, 0) - spent_coins(stock, checked, pending)

def offer_status(entry, stock, checked, pending, received, ready):
    """Only an available, unowned, affordable one-time offer can be bought."""
    if entry["id"] in checked:
        return "Purchased"
    if entry["id"] in pending:
        return "Pending"
    if not entry.get("item"):
        return "Waiting for item"
    if not entry.get("randomized"):
        if entry["item"] == PROGRESSIVE_DIFFICULTY:
            if received.get(PROGRESSIVE_DIFFICULTY, 0) >= DIFFICULTY_UNLOCKS:
                return "All unlocked"
        elif entry["item"] != SOUL and received.get(entry["item"], 0):
            return "Already owned"
    if not ready:
        return "Syncing"
    progress, target = milestone_progress(entry.get("gate"), lambda name: received.get(name, 0))
    if progress < target:
        return f"Locked ({progress}/{target})"
    if received.get(PROGRESSIVE_DIFFICULTY, 0) < entry.get("difficulty_min", 0):
        return "Need Professional"
    missing = entry["price"] - balance(stock, checked, pending, received)
    return f"Need {missing} more" if missing > 0 else "Buy"

def received_counts(items, item_ids):
    names = {v:k for k,v in item_ids.items() if v is not None}
    return Counter(names[i.item] for i in items if getattr(i, "item", None) in names)
