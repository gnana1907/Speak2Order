"""
Speak2Order v3 – Flask Application
Full REST API with login, order lifecycle, menu, offers,
recommendations, restaurant dashboard, kitchen queue, and analytics.
Cart persistence + session timeout support.
"""

import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv
import secrets

from modules.nlp_processor      import process_command
from modules.order_executor     import execute_order
from modules.order_manager      import (
    get_pending, list_all_orders_manager, track_order, cancel_order,
    modify_order, get_cart_summary,
)
from modules.menu_manager       import (
    get_full_menu, check_dish_availability, get_top_dishes,
    toggle_availability, add_dish, remove_dish, update_dish_price,
)
from modules.recommendation_engine import get_recommendations
from modules.response_generator import generate_error_response
from modules.speech_module      import capture_from_microphone, is_available as speech_available
from modules.database           import (
    db_status, get_order, get_all_orders, update_order,
    get_restaurants, get_offers, upsert_offer, delete_offer, get_menu_items
)

load_dotenv()

app  = Flask(__name__, static_folder="static", static_url_path="/static")
app.secret_key = os.getenv("SECRET_KEY", secrets.token_hex(16))
CORS(app)

PORT = int(os.getenv("FLASK_PORT", 5000))

# ── Auto-seed on startup ──────────────────────────────────────────────────────
def _auto_seed():
    try:
        restaurants = get_restaurants()
        if not restaurants:
            from seed_data import seed
            seed()
            print("[App] Database seeded.")
    except Exception as e:
        print(f"[App] Seed skipped: {e}")

_auto_seed()


# ══════════════════════════════════════════════════════════════════════════════
#  FRONTEND SERVING
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/")
def index():
    return send_from_directory("static", "index.html")

@app.route("/login")
@app.route("/login/")
def login_page():
    return send_from_directory("static", "login.html")

@app.route("/restaurant")
@app.route("/restaurant/")
def restaurant_dashboard():
    return send_from_directory("static", "restaurant.html")


# ── Login / Auth API  ─────────────────────────────────────────────────────────

@app.route("/api/login", methods=["POST"])
def do_login():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "Guest").strip()
    role = data.get("role", "user")
    if role not in ("user", "restaurant"):
        return jsonify({"success": False, "message": "Invalid role."}), 400
    return jsonify({"success": True, "name": name, "role": role,
                    "restaurant_id": data.get("restaurant_id", "r001")})

@app.route("/api/logout", methods=["POST"])
def do_logout():
    return jsonify({"success": True})


# ══════════════════════════════════════════════════════════════════════════════
#  HEALTH
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status":       "server running",
        "system":       "Speak2Order v3",
        "db_backend":   db_status(),
        "voice_server": speech_available(),
    })


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN COMMAND ENDPOINT
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/command", methods=["POST"])
def handle_command():
    """
    POST { "text": str, "session_id": str, "user_id": str, "language": str,
           "preference": "any"|"veg"|"nonveg" }
    Flow: Text → NLP → Intent + Entities → execute_order → Response
    """
    data       = request.get_json(silent=True) or {}
    text       = (data.get("text") or "").strip()
    session_id = data.get("session_id") or "default"
    user_id    = data.get("user_id")    or "guest"
    language   = data.get("language")   or "en"
    preference = data.get("preference") or "any"

    if not text:
        return jsonify({
            "success":  False,
            "response": generate_error_response("Please provide a command."),
            "intent":   "NONE",
        }), 400

    parsed = process_command(text, language=language)
    result = execute_order(parsed, session_id=session_id, user_id=user_id, preference=preference)
    return jsonify(result)


# ══════════════════════════════════════════════════════════════════════════════
#  VOICE CAPTURE
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/voice", methods=["POST"])
def voice_capture():
    return jsonify(capture_from_microphone(timeout=7))


# ══════════════════════════════════════════════════════════════════════════════
#  PENDING ORDER
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/pending/<session_id>", methods=["GET"])
def get_pending_order(session_id):
    pending = get_pending(session_id)
    if not pending:
        return jsonify({"success": False, "pending": None})
    return jsonify({"success": True, "pending": pending})

@app.route("/api/cart/<session_id>", methods=["GET"])
def get_cart(session_id):
    """Return the current pending cart for a session."""
    result = get_cart_summary(session_id)
    return jsonify(result)

@app.route("/api/confirm/<session_id>", methods=["POST"])
def confirm_pending(session_id):
    from modules.order_manager import confirm_order
    result = confirm_order(session_id)
    return jsonify(result)


# ══════════════════════════════════════════════════════════════════════════════
#  ORDERS (USER & RESTAURANT)
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/orders", methods=["GET"])
def get_orders():
    user_id = request.args.get("user_id")
    return jsonify(list_all_orders_manager() if not user_id else
                   {"success": True, "orders": get_all_orders(user_id=user_id)})

@app.route("/api/orders/<int:order_id>", methods=["GET"])
def get_single_order(order_id):
    doc = get_order(order_id)
    if not doc:
        return jsonify({"success": False, "message": f"Order {order_id} not found."}), 404
    return jsonify({"success": True, "order": doc})

@app.route("/api/orders/<int:order_id>", methods=["DELETE"])
def cancel_order_route(order_id):
    return jsonify(cancel_order(order_id))

@app.route("/api/history/<user_id>", methods=["GET"])
def order_history(user_id):
    from modules.order_manager import get_order_history
    return jsonify(get_order_history(user_id=user_id))

@app.route("/api/track/<int:order_id>", methods=["GET"])
def track_single_order(order_id):
    from modules.order_manager import track_order
    return jsonify(track_order(order_id=order_id))


# ══════════════════════════════════════════════════════════════════════════════
#  MENU
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/menu", methods=["GET"])
def get_menu():
    rid = request.args.get("restaurant_id")
    cat = request.args.get("category")
    return jsonify(get_full_menu(restaurant_id=rid, category=cat))

@app.route("/api/menu/availability/<dish_name>", methods=["GET"])
def dish_availability(dish_name):
    return jsonify(check_dish_availability(dish_name))

@app.route("/api/top-picks", methods=["GET"])
def top_picks():
    return jsonify(get_top_dishes(5))

@app.route("/api/recommendations", methods=["GET"])
def recommendations():
    user_id    = request.args.get("user_id", "guest")
    preference = request.args.get("preference", "any")
    return jsonify(get_recommendations(user_id=user_id, preference=preference))


# ══════════════════════════════════════════════════════════════════════════════
#  OFFERS
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/offers", methods=["GET"])
def list_offers():
    rid    = request.args.get("restaurant_id")
    offers = get_offers(restaurant_id=rid)
    return jsonify({"success": True, "offers": offers})

@app.route("/api/offers", methods=["POST"])
def add_offer():
    data = request.get_json(silent=True) or {}
    if not data.get("offer_id") or not data.get("title"):
        return jsonify({"success": False, "message": "offer_id and title required."}), 400
    upsert_offer(data)
    return jsonify({"success": True, "message": "Offer saved."})

@app.route("/api/offers/<offer_id>", methods=["DELETE"])
def remove_offer(offer_id):
    ok = delete_offer(offer_id)
    return jsonify({"success": ok, "message": "Offer removed." if ok else "Offer not found."})


# ══════════════════════════════════════════════════════════════════════════════
#  RESTAURANTS
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/restaurants", methods=["GET"])
def list_restaurants():
    return jsonify({"success": True, "restaurants": get_restaurants()})


# ══════════════════════════════════════════════════════════════════════════════
#  RESTAURANT DASHBOARD API
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/restaurant/orders", methods=["GET"])
def restaurant_orders():
    rid    = request.args.get("restaurant_id", "r001")
    orders = [o for o in get_all_orders() if o.get("restaurant_id") == rid or not rid]
    return jsonify({"success": True, "orders": orders})

@app.route("/api/restaurant/orders/<int:order_id>/status", methods=["POST"])
def update_order_status(order_id):
    data   = request.get_json(silent=True) or {}
    status = data.get("status", "").strip()
    valid  = {"pending", "created", "accepted", "preparing", "ready", "delivered", "cancelled", "rejected", "modified"}
    if status not in valid:
        return jsonify({"success": False, "message": f"Invalid status. Use: {', '.join(sorted(valid))}"}), 400
    ok = update_order(order_id, {"status": status})
    return jsonify({"success": ok, "message": f"Order #{order_id} → {status}." if ok else "Order not found."})

@app.route("/api/restaurant/menu", methods=["POST"])
def restaurant_add_dish():
    data = request.get_json(silent=True) or {}
    return jsonify(add_dish(data))

@app.route("/api/restaurant/menu/<dish_id>", methods=["DELETE"])
def restaurant_remove_dish(dish_id):
    return jsonify(remove_dish(dish_id))

@app.route("/api/restaurant/menu/<dish_id>/availability", methods=["PATCH"])
def restaurant_toggle_availability(dish_id):
    data      = request.get_json(silent=True) or {}
    available = data.get("available", True)
    return jsonify(toggle_availability(dish_id, available))

@app.route("/api/restaurant/menu/<dish_id>/price", methods=["PATCH"])
def restaurant_update_price(dish_id):
    data  = request.get_json(silent=True) or {}
    price = data.get("price")
    if price is None:
        return jsonify({"success": False, "message": "price required."}), 400
    return jsonify(update_dish_price(dish_id, float(price)))

# ── Analytics ─────────────────────────────────────────────────────────────────

@app.route("/api/restaurant/analytics", methods=["GET"])
def restaurant_analytics():
    rid    = request.args.get("restaurant_id", "r001")
    orders = [o for o in get_all_orders() if o.get("restaurant_id") == rid]
    menu   = get_menu_items(restaurant_id=rid)

    # Orders today
    from datetime import datetime
    today  = datetime.now().strftime("%Y-%m-%d")
    today_orders = [o for o in orders if o.get("created_at", "").startswith(today)]

    # Veg vs non-veg
    veg_cnt, nveg_cnt = 0, 0
    for o in orders:
        for it in o.get("items", []):
            if it.get("category") == "veg":
                veg_cnt += 1
            else:
                nveg_cnt += 1

    # Top dish
    from collections import Counter
    dish_counter = Counter()
    for o in orders:
        for it in o.get("items", []):
            dish_counter[it.get("dish_name", "")] += it.get("qty", 1)
    top_dish = dish_counter.most_common(1)[0] if dish_counter else ("—", 0)

    # Peak hour
    from collections import defaultdict
    hour_counter = defaultdict(int)
    for o in orders:
        try:
            hr = int(o.get("created_at", "00:00 00:00").split(" ")[-1].split(":")[0])
            hour_counter[hr] += 1
        except Exception:
            pass
    peak_hour = max(hour_counter, key=hour_counter.get, default=12)

    return jsonify({
        "success":       True,
        "orders_total":  len(orders),
        "orders_today":  len(today_orders),
        "top_dish":      {"name": top_dish[0], "count": top_dish[1]},
        "peak_hour":     f"{peak_hour:02d}:00",
        "veg_orders":    veg_cnt,
        "nonveg_orders": nveg_cnt,
        "menu_count":    len(menu),
    })


# ══════════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 65)
    print("  Speak2Order v3 – AI Voice Order Management System")
    print(f"  User UI:              http://localhost:{PORT}")
    print(f"  Restaurant Dashboard: http://localhost:{PORT}/restaurant")
    print(f"  Database:             {db_status()}")
    print("=" * 65)
    app.run(host="0.0.0.0", port=PORT, debug=True)
