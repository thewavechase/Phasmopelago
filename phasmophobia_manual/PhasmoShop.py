"""Compatibility exports. New code should import from shop/logic modules."""
from .shop.stock import choose_shop, multiworld_item_allowed, select_affordable_stock, prune_unused_shop_slots
from .shop.affordability import reachable_coin_capacity, reserve_solo_shop_route, soul_capacity, projected_coin_supply
from .shop.wallet import milestone_progress, shop_accessible, spent_coins, balance, offer_status, received_counts
from .logic.victory import goal_progress, unlocked_difficulty
from .logic.requirements import actual_location_accessible
