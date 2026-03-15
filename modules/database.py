"""
Speak2Order v2 – Database Module
MongoDB connection with 5-collection support + in-memory fallback.
Collections: orders, menu, restaurants, offers, users
"""

import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME   = os.getenv("DB_NAME",   "speak2order_db")

_client          = None
_db              = None
_mongo_available = False

# ── In-memory fallback stores ─────────────────────────────────────────────────
_mem = {
    "orders":      {},
    "menu":        {},
    "restaurants": {},
    "offers":      {},
    "users":       {},
}
_next_order_id_val = 101


def _connect():
    global _client, _db, _mongo_available
    try:
        from pymongo import MongoClient
        _client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
        _client.admin.command("ping")
        _db = _client[DB_NAME]
        _mongo_available = True
        print(f"[DB] Connected to MongoDB → {DB_NAME}")
    except Exception as e:
        _mongo_available = False
        print(f"[DB] MongoDB unavailable ({e}). Using in-memory store.")


_connect()


def _col(name):
    return _db[name] if (_mongo_available and _db is not None) else None


def db_status() -> str:
    return "MongoDB" if _mongo_available else "In-Memory (MongoDB unavailable)"


# ── Order ID generator ────────────────────────────────────────────────────────

def _next_order_id() -> int:
    global _next_order_id_val
    col = _col("orders")
    if col is not None:
        last = col.find_one(sort=[("order_id", -1)])
        return (last["order_id"] + 1) if last else 101
    nid = _next_order_id_val
    _next_order_id_val += 1
    return nid


# ══════════════════════════════════════════════════════════════════════════════
#  ORDERS
# ══════════════════════════════════════════════════════════════════════════════

def insert_order(items: list, restaurant_id: str = "r001", user_id: str = "guest") -> dict:
    """Insert a confirmed order. items = [{"dish_id","dish_name","qty","price","category"}]"""
    now = datetime.now()
    order_id    = _next_order_id()
    total_price = sum(it.get("price", 0) * it.get("qty", 1) for it in items)
    doc = {
        "order_id":      order_id,
        "items":         items,
        "status":        "pending",
        "restaurant_id": restaurant_id,
        "user_id":       user_id,
        "total_price":   total_price,
        "created_date":  now.strftime("%Y-%m-%d"),
        "created_time":  now.strftime("%H:%M:%S"),
        "created_at":    now.strftime("%Y-%m-%d %H:%M"),
        "timestamp":     now.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    col = _col("orders")
    if col is not None:
        col.insert_one(doc)
        doc.pop("_id", None)
        # increment order_count on each ordered dish
        menu_col = _col("menu")
        for it in items:
            if it.get("dish_id") and menu_col is not None:
                menu_col.update_one(
                    {"dish_id": it["dish_id"]}, {"$inc": {"order_count": 1}}
                )
    else:
        _mem["orders"][order_id] = dict(doc)
        for it in items:
            did = it.get("dish_id")
            if did and did in _mem["menu"]:
                _mem["menu"][did]["order_count"] = _mem["menu"][did].get("order_count", 0) + 1
    return doc


def get_order(order_id: int) -> dict | None:
    col = _col("orders")
    if col is not None:
        return col.find_one({"order_id": order_id}, {"_id": 0})
    return _mem["orders"].get(order_id)


def get_all_orders(user_id: str = None, limit: int = 50) -> list:
    col = _col("orders")
    if col is not None:
        query = {"user_id": user_id} if user_id else {}
        return list(col.find(query, {"_id": 0}).sort("order_id", -1).limit(limit))
    orders = list(_mem["orders"].values())
    if user_id:
        orders = [o for o in orders if o.get("user_id") == user_id]
    return sorted(orders, key=lambda o: o["order_id"], reverse=True)[:limit]


def update_order(order_id: int, updates: dict) -> bool:
    col = _col("orders")
    if col is not None:
        res = col.update_one({"order_id": order_id}, {"$set": updates})
        return res.matched_count > 0
    if order_id in _mem["orders"]:
        _mem["orders"][order_id].update(updates)
        return True
    return False


# ══════════════════════════════════════════════════════════════════════════════
#  MENU
# ══════════════════════════════════════════════════════════════════════════════

def get_menu_items(restaurant_id: str = None) -> list:
    col = _col("menu")
    if col is not None:
        q = {"restaurant_id": restaurant_id} if restaurant_id else {}
        return list(col.find(q, {"_id": 0}))
    items = list(_mem["menu"].values())
    if restaurant_id:
        items = [m for m in items if m.get("restaurant_id") == restaurant_id]
    return items


def get_dish_by_name(name: str) -> dict | None:
    """Case-insensitive fuzzy match on dish_name."""
    name_l = name.lower().strip()
    col = _col("menu")
    docs = list(col.find({}, {"_id": 0})) if col is not None else list(_mem["menu"].values())
    # Exact or substring match
    for doc in docs:
        dn = doc["dish_name"].lower()
        if name_l == dn or name_l in dn or dn in name_l:
            return doc
    # Partial word match (at least one word)
    name_words = set(name_l.split())
    for doc in docs:
        dn_words = set(doc["dish_name"].lower().split())
        if name_words & dn_words:
            return doc
    return None


def get_top_picks(limit: int = 5) -> list:
    col = _col("menu")
    if col is not None:
        return list(col.find({"availability": True}, {"_id": 0}).sort("order_count", -1).limit(limit))
    items = [m for m in _mem["menu"].values() if m.get("availability", True)]
    return sorted(items, key=lambda m: m.get("order_count", 0), reverse=True)[:limit]


def upsert_menu_item(doc: dict) -> None:
    col = _col("menu")
    if col is not None:
        col.update_one({"dish_id": doc["dish_id"]}, {"$set": doc}, upsert=True)
    else:
        _mem["menu"][doc["dish_id"]] = dict(doc)


def update_menu_item(dish_id: str, updates: dict) -> bool:
    col = _col("menu")
    if col is not None:
        res = col.update_one({"dish_id": dish_id}, {"$set": updates})
        return res.matched_count > 0
    if dish_id in _mem["menu"]:
        _mem["menu"][dish_id].update(updates)
        return True
    return False


def delete_menu_item(dish_id: str) -> bool:
    col = _col("menu")
    if col is not None:
        return col.delete_one({"dish_id": dish_id}).deleted_count > 0
    if dish_id in _mem["menu"]:
        del _mem["menu"][dish_id]
        return True
    return False


# ══════════════════════════════════════════════════════════════════════════════
#  RESTAURANTS
# ══════════════════════════════════════════════════════════════════════════════

def get_restaurants() -> list:
    col = _col("restaurants")
    if col is not None:
        return list(col.find({}, {"_id": 0}))
    return list(_mem["restaurants"].values())


def get_restaurant(restaurant_id: str) -> dict | None:
    col = _col("restaurants")
    if col is not None:
        return col.find_one({"restaurant_id": restaurant_id}, {"_id": 0})
    return _mem["restaurants"].get(restaurant_id)


def upsert_restaurant(doc: dict) -> None:
    col = _col("restaurants")
    if col is not None:
        col.update_one({"restaurant_id": doc["restaurant_id"]}, {"$set": doc}, upsert=True)
    else:
        _mem["restaurants"][doc["restaurant_id"]] = dict(doc)


# ══════════════════════════════════════════════════════════════════════════════
#  OFFERS
# ══════════════════════════════════════════════════════════════════════════════

def get_offers(restaurant_id: str = None) -> list:
    col = _col("offers")
    if col is not None:
        q = {"restaurant_id": restaurant_id} if restaurant_id else {}
        return list(col.find(q, {"_id": 0}))
    offers = list(_mem["offers"].values())
    if restaurant_id:
        offers = [o for o in offers if o.get("restaurant_id") == restaurant_id]
    return offers


def upsert_offer(doc: dict) -> None:
    col = _col("offers")
    if col is not None:
        col.update_one({"offer_id": doc["offer_id"]}, {"$set": doc}, upsert=True)
    else:
        _mem["offers"][doc["offer_id"]] = dict(doc)


def delete_offer(offer_id: str) -> bool:
    col = _col("offers")
    if col is not None:
        return col.delete_one({"offer_id": offer_id}).deleted_count > 0
    if offer_id in _mem["offers"]:
        del _mem["offers"][offer_id]
        return True
    return False


# ══════════════════════════════════════════════════════════════════════════════
#  BACKWARD-COMPAT SHIMS (legacy v1 callers that pass item/quantity strings)
# ══════════════════════════════════════════════════════════════════════════════

def insert_order_legacy(item: str, quantity: int, user_id: str = "guest") -> dict:
    """Wrap single-item string for legacy callers."""
    dish = get_dish_by_name(item) or {}
    items = [{
        "dish_id":   dish.get("dish_id", ""),
        "dish_name": dish.get("dish_name", item),
        "qty":       quantity,
        "price":     dish.get("price", 0),
        "category":  dish.get("category", "veg"),
    }]
    return insert_order(items, restaurant_id=dish.get("restaurant_id", "r001"), user_id=user_id)
