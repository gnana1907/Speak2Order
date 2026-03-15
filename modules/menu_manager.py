"""
Speak2Order v2 – Menu Manager Module
CRUD operations for menu items and availability management.
"""

from modules.database import (
    get_menu_items, get_dish_by_name, get_top_picks,
    upsert_menu_item, update_menu_item, delete_menu_item,
    get_restaurants,
)


def get_full_menu(restaurant_id: str = None, category: str = None) -> dict:
    """Return menu items, optionally filtered by restaurant and/or category."""
    items = get_menu_items(restaurant_id)
    if category and category.lower() in ("veg", "nonveg"):
        items = [m for m in items if m.get("category", "").lower() == category.lower()]
    return {
        "success": True,
        "items":   items,
        "count":   len(items),
    }


def check_dish_availability(dish_name: str) -> dict:
    """Check if a specific dish is available."""
    dish = get_dish_by_name(dish_name)
    if not dish:
        return {
            "success":      False,
            "available":    False,
            "message":      f"Sorry, '{dish_name}' is not on our menu.",
            "dish":         None,
        }
    avail = dish.get("availability", True)
    return {
        "success":   True,
        "available": avail,
        "message":   (
            f"✅ {dish['dish_name']} is available! "
            f"Price: ₹{dish['price']} | Est. time: {dish.get('prep_time', 15)} mins"
            if avail else
            f"❌ Sorry, {dish['dish_name']} is currently out of stock."
        ),
        "dish": dish,
    }


def get_top_dishes(limit: int = 5) -> dict:
    """Return today's top picks based on order count."""
    picks = get_top_picks(limit)
    return {
        "success": True,
        "picks":   picks,
        "message": f"🔥 Today's Top {len(picks)} Picks",
    }


def toggle_availability(dish_id: str, available: bool) -> dict:
    """Restaurant-side: mark dish available or out of stock."""
    ok = update_menu_item(dish_id, {"availability": available})
    if not ok:
        return {"success": False, "message": f"Dish {dish_id} not found."}
    return {
        "success": True,
        "message": f"Dish marked as {'available' if available else 'out of stock'}.",
    }


def add_dish(dish: dict) -> dict:
    """Add a new dish to the menu."""
    required = ("dish_id", "dish_name", "price", "restaurant_id")
    for field in required:
        if not dish.get(field):
            return {"success": False, "message": f"Missing required field: {field}"}
    dish.setdefault("category", "veg")
    dish.setdefault("availability", True)
    dish.setdefault("prep_time", 15)
    dish.setdefault("order_count", 0)
    upsert_menu_item(dish)
    return {"success": True, "message": f"'{dish['dish_name']}' added to menu.", "dish": dish}


def remove_dish(dish_id: str) -> dict:
    """Remove a dish from the menu."""
    ok = delete_menu_item(dish_id)
    return {
        "success": ok,
        "message": "Dish removed." if ok else f"Dish {dish_id} not found.",
    }


def update_dish_price(dish_id: str, price: float) -> dict:
    """Update price of a dish."""
    ok = update_menu_item(dish_id, {"price": price})
    return {
        "success": ok,
        "message": f"Price updated to ₹{price}." if ok else f"Dish {dish_id} not found.",
    }


def resolve_items_from_text(items_list: list) -> list:
    """
    Given a list of {"dish_name": str, "qty": int} from NLP,
    resolve each to a full menu record. Returns enriched item list.
    """
    resolved = []
    not_found = []
    for entry in items_list:
        dish = get_dish_by_name(entry["dish_name"])
        if dish:
            resolved.append({
                "dish_id":     dish["dish_id"],
                "dish_name":   dish["dish_name"],
                "qty":         entry["qty"],
                "price":       dish["price"],
                "category":    dish["category"],
                "availability":dish.get("availability", True),
                "prep_time":   dish.get("prep_time", 15),
                "restaurant_id": dish.get("restaurant_id", "r001"),
            })
        else:
            not_found.append(entry["dish_name"])
    return resolved, not_found
