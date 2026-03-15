"""
Speak2Order v4 – Order Executor (15-Intent Dispatcher + improved ADD_TO_CART)

v4 fixes:
  • ADD_TO_CART always merges into existing cart (never creates new)
  • CREATE_ORDER with active cart → merges, never overwrites
  • Multi-item ADD_TO_CART dispatched correctly
  • Empty dish defensive check with helpful message
"""

import re

from modules.order_manager import (
    preview_order, confirm_order, discard_pending, edit_pending_order,
    track_order, modify_order, cancel_order, get_cart_summary,
    get_order_history, repeat_last_order, list_all_orders_manager,
    get_pending,
)
from modules.menu_manager       import get_full_menu, check_dish_availability, get_top_dishes
from modules.recommendation_engine import get_recommendations
from modules.database           import get_offers
from modules.response_generator import generate_unknown_intent_response, generate_error_response


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN DISPATCH
# ══════════════════════════════════════════════════════════════════════════════

def execute_order(parsed: dict, session_id: str = "default",
                  user_id: str = "guest", preference: str = "any") -> dict:
    """
    Accept NLP-parsed command and automatically execute the matched operation.

    Returns:
        {
          "success":   bool,
          "response":  str,
          "intent":    str,
          "entities":  dict,
          "order":     dict | None,
          "preview":   dict | None,
          "data":      dict | None,   # menu / offers / picks / recs
          "pending":   bool,
          "cart_count": int,
        }
    """
    intent   = parsed.get("intent", "UNKNOWN")
    entities = parsed.get("entities", {})
    text     = parsed.get("normalized") or parsed.get("raw") or parsed.get("original_text", "")

    try:
        result = _dispatch(intent, entities, session_id, user_id, text, preference)
    except Exception as e:
        return _err(intent, entities, f"Execution error: {e}")

    # Count cart items for frontend badge
    pending = get_pending(session_id)
    cart_count = sum(it.get("qty", 1) for it in pending["items"]) if pending else 0

    return {
        "success":    result.get("success", False),
        "response":   result.get("message", ""),
        "intent":     intent,
        "entities":   entities,
        "order":      result.get("order"),
        "preview":    result.get("preview"),
        "data":       result.get("data"),
        "orders":     result.get("orders"),
        "pending":    result.get("pending", False),
        "cart_count": cart_count,
    }


def _dispatch(intent, entities, session_id, user_id, text, preference):
    oid         = entities.get("order_id")
    qty         = entities.get("quantity") or 1
    # Support both 'item_name' (new NLP output) and legacy 'dish' key
    item        = entities.get("item_name") or entities.get("dish") or ""
    multi_items = entities.get("items", [])

    # ── Order lifecycle ─────────────────────────────────────────────────────

    if intent in ("CREATE_ORDER", "ADD_TO_CART"):
        existing_cart = get_pending(session_id)

        # ── If a live cart exists, ALWAYS MERGE (never overwrite) ────────────
        if existing_cart:
            if multi_items:
                result = None
                for mi in multi_items:
                    dish_name = mi.get("dish_name") or mi.get("dish", "")
                    if not dish_name:
                        continue
                    result = edit_pending_order(
                        session_id, "add_dish",
                        dish_name=dish_name,
                        qty=mi.get("qty", 1)
                    )
                if result:
                    return result
                return {"success": False, "message": "Please specify a dish to add to your cart."}
            elif item:
                return edit_pending_order(
                    session_id, "add_dish", dish_name=item, qty=qty
                )
            else:
                return {
                    "success": False,
                    "message": (
                        "🤔 I couldn't identify a dish name. Your cart is still active. "
                        "Try: 'add chicken curry' or 'order 2 biryanis'."
                    ),
                }

        # ── No existing cart: defensive check before creating ─────────────────
        if not multi_items and not item:
            return {
                "success": False,
                "message": (
                    "🤔 I couldn't figure out what dish you want to order. "
                    "Try: 'Order 2 chicken biryani' or say 'Show menu' to browse."
                ),
            }

        # Fresh cart
        return preview_order(
            nlp_items  = multi_items,
            item_name  = item,
            quantity   = qty,
            session_id = session_id,
            user_id    = user_id,
            merge      = False,
        )

    if intent == "VIEW_CART":
        return get_cart_summary(session_id)

    if intent == "CONFIRM_ORDER":
        return confirm_order(session_id)

    if intent == "CANCEL_ORDER":
        # If there's a pending cart, discard it first; else cancel confirmed order
        if get_pending(session_id):
            return discard_pending(session_id)
        if oid:
            return cancel_order(oid)
        return {"success": False, "message": "No active cart or order ID to cancel."}

    if intent == "EDIT_ORDER":
        # Detect action from text
        action = "change_qty"
        if re.search(r"\badd\b", text, re.IGNORECASE):
            action = "add_dish"
        elif re.search(r"\bremove\b|\bdelete\b|\btake\s+off\b", text, re.IGNORECASE):
            action = "remove_dish"
        return edit_pending_order(session_id, action, dish_name=item, qty=qty)

    if intent == "MODIFY_ORDER":
        # Handle pending cart modifications
        pending = get_pending(session_id)
        if pending:
            # Check for replace/swap
            from_dish = entities.get("from_dish", "")
            to_dish   = entities.get("to_dish", "")
            if from_dish and to_dish:
                r1 = edit_pending_order(session_id, "remove_dish", dish_name=from_dish)
                if r1.get("success") or "not found" in r1.get("message", ""):
                    return edit_pending_order(session_id, "add_dish", dish_name=to_dish, qty=qty)
            # Qty change
            if item:
                return edit_pending_order(session_id, "change_qty", dish_name=item, qty=qty)
            # Remove from pending
            if re.search(r"\bremove\b|\bdelete\b|\btake\s+off\b", text, re.IGNORECASE) and item:
                return edit_pending_order(session_id, "remove_dish", dish_name=item)
        # Confirmed order modification
        return modify_order(order_id=oid, quantity=qty, item=item)

    if intent == "TRACK_ORDER":
        return track_order(order_id=oid)

    if intent == "REPEAT_ORDER":
        return repeat_last_order(user_id=user_id, session_id=session_id)

    if intent == "ORDER_HISTORY":
        return get_order_history(user_id=user_id)

    # ── Discovery intents ───────────────────────────────────────────────────
    if intent == "VIEW_MENU":
        # Detect veg/nonveg filter from text
        cat = None
        if re.search(r"\bveg\b", text, re.IGNORECASE) and not re.search(r"\bnonveg\b|\bnon-veg\b|\bnon veg\b", text, re.IGNORECASE):
            cat = "veg"
        elif re.search(r"\bnonveg\b|\bnon-veg\b|\bnon veg\b|\bchicken\b|\bmutton\b|\bfish\b", text, re.IGNORECASE):
            cat = "nonveg"
        menu_result = get_full_menu(category=cat)
        return {
            "success": True,
            "message": f"📋 Showing {'full' if not cat else cat} menu — {menu_result['count']} dish(es).",
            "data":    {"type": "menu", "items": menu_result["items"], "category": cat},
        }

    if intent == "CHECK_AVAILABILITY":
        return check_dish_availability(item or text)

    if intent == "RECOMMEND":
        recs = get_recommendations(user_id=user_id, preference=preference)
        return {
            "success": True,
            "message": recs["message"],
            "data":    {"type": "recommendations", "items": recs["recommendations"]},
        }

    if intent == "VIEW_OFFERS":
        offers = get_offers()
        active = [o for o in offers if o.get("active", True)]
        return {
            "success": True,
            "message": f"🏷️ {len(active)} active offer(s) today!" if active else "No active offers right now.",
            "data":    {"type": "offers", "items": active},
        }

    if intent == "TOP_PICKS":
        picks = get_top_dishes(5)
        return {
            "success": True,
            "message": picks["message"],
            "data":    {"type": "top_picks", "items": picks["picks"]},
        }

    # Fallback
    return {
        "success": False,
        "message": generate_unknown_intent_response(text),
    }


def _err(intent, entities, msg):
    return {
        "success":    False,
        "response":   generate_error_response(msg),
        "intent":     intent,
        "entities":   entities,
        "order":      None,
        "preview":    None,
        "data":       None,
        "pending":    False,
        "cart_count": 0,
    }
