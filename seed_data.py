"""
Speak2Order v2 – Seed Data
Populates MongoDB (or in-memory) with sample restaurants, menu items, and offers.
Run: python seed_data.py
"""

import sys
sys.path.insert(0, ".")
from modules.database import upsert_restaurant, upsert_menu_item, upsert_offer, db_status

# ── Restaurants ───────────────────────────────────────────────────────────────
RESTAURANTS = [
    {
        "restaurant_id": "r001",
        "name":          "Spice Garden",
        "cuisine":       "Indian / Hyderabadi",
        "rating":        4.5,
        "address":       "MG Road, Bengaluru",
        "open":          True,
        "prep_base_min": 10,
    },
    {
        "restaurant_id": "r002",
        "name":          "Royal Biryani House",
        "cuisine":       "Multi-Cuisine / Continental",
        "rating":        4.3,
        "address":       "Koramangala, Bengaluru",
        "open":          True,
        "prep_base_min": 8,
    },
    {
        "restaurant_id": "r003",
        "name":          "Green Leaf Veg Restaurant",
        "cuisine":       "Pure Vegetarian / South Indian",
        "rating":        4.6,
        "address":       "Jayanagar, Bengaluru",
        "open":          True,
        "prep_base_min": 7,
    },
]

# ── Menu Items ────────────────────────────────────────────────────────────────
MENU = [
    # ── Spice Garden (r001) ──────────────────────
    {
        "dish_id": "d001", "restaurant_id": "r001",
        "dish_name": "Chicken Biryani",    "category": "nonveg",
        "price": 250, "availability": True, "prep_time": 22, "order_count": 312,
        "description": "Slow-cooked Hyderabadi dum biryani with tender chicken.",
    },
    {
        "dish_id": "d002", "restaurant_id": "r001",
        "dish_name": "Veg Biryani",        "category": "veg",
        "price": 180, "availability": True, "prep_time": 18, "order_count": 198,
        "description": "Aromatic basmati rice with fresh vegetables and spices.",
    },
    {
        "dish_id": "d003", "restaurant_id": "r001",
        "dish_name": "Paneer Butter Masala", "category": "veg",
        "price": 200, "availability": True, "prep_time": 15, "order_count": 256,
        "description": "Creamy tomato-based gravy with soft paneer cubes.",
    },
    {
        "dish_id": "d004", "restaurant_id": "r001",
        "dish_name": "Butter Naan",        "category": "veg",
        "price": 40,  "availability": True, "prep_time": 8,  "order_count": 410,
        "description": "Soft leavened flatbread brushed with butter.",
    },
    {
        "dish_id": "d005", "restaurant_id": "r001",
        "dish_name": "Dal Fry",            "category": "veg",
        "price": 120, "availability": True, "prep_time": 12, "order_count": 142,
        "description": "Yellow lentils tempered with cumin and garlic.",
    },
    {
        "dish_id": "d006", "restaurant_id": "r001",
        "dish_name": "Chicken Curry",      "category": "nonveg",
        "price": 220, "availability": True, "prep_time": 20, "order_count": 187,
        "description": "Home-style spicy chicken curry with fresh masala.",
    },
    {
        "dish_id": "d007", "restaurant_id": "r001",
        "dish_name": "Gulab Jamun",        "category": "veg",
        "price": 80,  "availability": True, "prep_time": 5,  "order_count": 95,
        "description": "Soft milk-solid dumplings soaked in rose sugar syrup.",
    },
    {
        "dish_id": "d008", "restaurant_id": "r001",
        "dish_name": "Mutton Biryani",     "category": "nonveg",
        "price": 320, "availability": True, "prep_time": 30, "order_count": 220,
        "description": "Slow-cooked dum biryani with tender mutton pieces.",
    },
    # ── Green Bowl (r002) ────────────────────────
    {
        "dish_id": "d009", "restaurant_id": "r002",
        "dish_name": "Margherita Pizza",   "category": "veg",
        "price": 299, "availability": True, "prep_time": 20, "order_count": 178,
        "description": "Classic thin-crust pizza with mozzarella and basil.",
    },
    {
        "dish_id": "d010", "restaurant_id": "r002",
        "dish_name": "Veg Fried Rice",     "category": "veg",
        "price": 150, "availability": True, "prep_time": 12, "order_count": 234,
        "description": "Wok-tossed rice with seasonal vegetables and soy sauce.",
    },
    {
        "dish_id": "d011", "restaurant_id": "r002",
        "dish_name": "Pasta Arrabbiata",   "category": "veg",
        "price": 220, "availability": True, "prep_time": 15, "order_count": 132,
        "description": "Penne pasta in spicy tomato-garlic sauce.",
    },
    {
        "dish_id": "d012", "restaurant_id": "r002",
        "dish_name": "Caesar Salad",       "category": "veg",
        "price": 180, "availability": True, "prep_time": 8,  "order_count": 89,
        "description": "Crisp romaine lettuce with parmesan and house dressing.",
    },
    {
        "dish_id": "d013", "restaurant_id": "r002",
        "dish_name": "Chicken Burger",     "category": "nonveg",
        "price": 249, "availability": True, "prep_time": 15, "order_count": 195,
        "description": "Crispy grilled chicken patty with lettuce and mayo.",
    },
    {
        "dish_id": "d014", "restaurant_id": "r002",
        "dish_name": "Chocolate Brownie",  "category": "veg",
        "price": 120, "availability": True, "prep_time": 5,  "order_count": 143,
        "description": "Warm chocolate brownie served with vanilla ice cream.",
    },
    {
        "dish_id": "d015", "restaurant_id": "r002",
        "dish_name": "Masala Chai",        "category": "veg",
        "price": 40,  "availability": True, "prep_time": 5,  "order_count": 380,
        "description": "Spiced Indian tea brewed with ginger and cardamom.",
    },
    {
        "dish_id": "d016", "restaurant_id": "r002",
        "dish_name": "Paneer Tikka",       "category": "veg",
        "price": 210, "availability": True, "prep_time": 18, "order_count": 167,
        "description": "Marinated paneer grilled in tandoor with bell peppers.",
    },
    # ── Green Leaf Veg Restaurant (r003) ────────────
    {
        "dish_id": "d017", "restaurant_id": "r003",
        "dish_name": "Veg Thali",           "category": "veg",
        "price": 180, "availability": True, "prep_time": 12, "order_count": 289,
        "description": "Complete South Indian meal: rice, dal, sabzi, roti, pickle & papad.",
    },
    {
        "dish_id": "d018", "restaurant_id": "r003",
        "dish_name": "Dal Tadka",           "category": "veg",
        "price": 110, "availability": True, "prep_time": 10, "order_count": 214,
        "description": "Yellow lentils tempered with ghee, mustard seeds and red chillies.",
    },
    {
        "dish_id": "d019", "restaurant_id": "r003",
        "dish_name": "Palak Paneer",        "category": "veg",
        "price": 195, "availability": True, "prep_time": 15, "order_count": 178,
        "description": "Fresh spinach curry with soft paneer in aromatic spices.",
    },
    {
        "dish_id": "d020", "restaurant_id": "r003",
        "dish_name": "Aloo Gobi",           "category": "veg",
        "price": 130, "availability": True, "prep_time": 12, "order_count": 122,
        "description": "Classic dry curry of potatoes and cauliflower with masala.",
    },
    {
        "dish_id": "d021", "restaurant_id": "r003",
        "dish_name": "Jeera Rice",          "category": "veg",
        "price": 100, "availability": True, "prep_time": 8,  "order_count": 265,
        "description": "Fragrant basmati rice tempered with cumin seeds and ghee.",
    },
    {
        "dish_id": "d022", "restaurant_id": "r003",
        "dish_name": "Tandoori Roti",       "category": "veg",
        "price": 25,  "availability": True, "prep_time": 5,  "order_count": 348,
        "description": "Whole wheat flatbread baked in clay tandoor oven.",
    },
    {
        "dish_id": "d023", "restaurant_id": "r003",
        "dish_name": "Mango Lassi",         "category": "veg",
        "price": 80,  "availability": True, "prep_time": 5,  "order_count": 192,
        "description": "Refreshing yogurt smoothie with sweet Alphonso mangoes.",
    },
    {
        "dish_id": "d024", "restaurant_id": "r003",
        "dish_name": "Raita",               "category": "veg",
        "price": 50,  "availability": True, "prep_time": 3,  "order_count": 156,
        "description": "Cool yogurt dip with cucumber, mint, and roasted cumin.",
    },
]

# ── Offers ────────────────────────────────────────────────────────────────────
OFFERS = [
    {
        "offer_id": "o001", "restaurant_id": "r001",
        "title": "20% off on Veg Biryani",
        "description": "Get 20% discount on Veg Biryani every weekend.",
        "discount_pct": 20, "applicable_dish": "Veg Biryani", "active": True,
    },
    {
        "offer_id": "o002", "restaurant_id": "r001",
        "title": "Buy 1 Get 1 – Butter Naan",
        "description": "Order 1 Butter Naan, get 1 free. Limited time.",
        "discount_pct": 50, "applicable_dish": "Butter Naan", "active": True,
    },
    {
        "offer_id": "o003", "restaurant_id": "r002",
        "title": "10% off on orders above ₹500",
        "description": "10% cashback on any order above ₹500.",
        "discount_pct": 10, "applicable_dish": None, "active": True,
    },
    {
        "offer_id": "o004", "restaurant_id": "r002",
        "title": "Royal Biryani Monday Special",
        "description": "Every Monday: Margherita Pizza at ₹199.",
        "discount_pct": 33, "applicable_dish": "Margherita Pizza", "active": True,
    },
    {
        "offer_id": "o005", "restaurant_id": "r003",
        "title": "Thali Tuesday – ₹149 Special",
        "description": "Every Tuesday get our full Veg Thali for just ₹149.",
        "discount_pct": 17, "applicable_dish": "Veg Thali", "active": True,
    },
]


def seed():
    print(f"[Seed] Seeding database ({db_status()}) …")
    for r in RESTAURANTS:
        upsert_restaurant(r)
        print(f"  ✓ Restaurant: {r['name']}")
    for m in MENU:
        upsert_menu_item(m)
        print(f"  ✓ Dish: {m['dish_name']} [{m['restaurant_id']}]")
    for o in OFFERS:
        upsert_offer(o)
        print(f"  ✓ Offer: {o['title']}")
    print(f"\n[Seed] Done. {len(RESTAURANTS)} restaurants, {len(MENU)} dishes, {len(OFFERS)} offers seeded.")


if __name__ == "__main__":
    seed()
