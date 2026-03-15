"""
Speak2Order v2 – Recommendation Engine
Returns dish recommendations based on:
  1. Top ordered dishes (order_count)
  2. User order history
  3. Time of day (lunch / dinner heuristic)
  4. Veg / Non-Veg preference
"""

from datetime import datetime
from modules.database import get_top_picks, get_all_orders, get_menu_items


def get_recommendations(user_id: str = "guest", preference: str = "any", limit: int = 4) -> dict:
    """
    Generate personalised dish recommendations.

    Args:
        user_id:    Session / user identifier for history lookup.
        preference: "veg" | "nonveg" | "any"
        limit:      Max recommendations to return.

    Returns: { "success": bool, "recommendations": list, "message": str }
    """
    all_menu  = get_menu_items()
    available = [m for m in all_menu if m.get("availability", True)]

    # ── Preference filter ─────────────────────────────────────────────────
    if preference.lower() == "veg":
        available = [m for m in available if m.get("category") == "veg"]
    elif preference.lower() == "nonveg":
        available = [m for m in available if m.get("category") == "nonveg"]

    # ── Time-of-day scoring bonus ─────────────────────────────────────────
    hour = datetime.now().hour
    is_lunch  = 11 <= hour <= 14
    is_dinner = 18 <= hour <= 22

    def score(dish: dict) -> float:
        base  = dish.get("order_count", 0)
        # Boost rice/biryani at meal times
        name  = dish["dish_name"].lower()
        bonus = 0
        if is_lunch  and any(k in name for k in ("biryani", "rice", "curry", "dal")):
            bonus = 30
        if is_dinner and any(k in name for k in ("naan", "paneer", "chicken", "burger")):
            bonus = 30
        return base + bonus

    # ── User history: boost previously ordered dishes ─────────────────────
    user_orders = get_all_orders(user_id=user_id)
    ordered_names = set()
    for o in user_orders:
        for it in o.get("items", []):
            ordered_names.add(it.get("dish_name", "").lower())

    def user_boost(dish: dict) -> float:
        return 20 if dish["dish_name"].lower() in ordered_names else 0

    # ── Rank & return ─────────────────────────────────────────────────────
    ranked = sorted(available, key=lambda d: score(d) + user_boost(d), reverse=True)
    top    = ranked[:limit]

    time_ctx = "lunch" if is_lunch else ("dinner" if is_dinner else "snack")
    pref_str  = f" ({preference})" if preference != "any" else ""

    return {
        "success":         True,
        "recommendations": top,
        "context":         time_ctx,
        "message":         f"🍽️ Recommended for {time_ctx}{pref_str}:",
    }
