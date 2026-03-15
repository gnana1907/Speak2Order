"""
Speak2Order v3 – Order Manager
Implements the persistent Cart → Order Preview → Edit → Confirm flow.

Key upgrades:
  • Cart session persists across commands (adds to existing cart)
  • 10-minute session timeout with auto-expiry
  • touch_session() called on every cart access
  • get_cart_summary() for VIEW_CART intent
"""

import time
from modules.database import (
    insert_order, get_order, get_all_orders, update_order,
    get_menu_items,
)
from modules.menu_manager import resolve_items_from_text

# ── Pending order store (session_id → pending_order dict) ────────────────────
_pending:       dict[str, dict]  = {}
_last_activity: dict[str, float] = {}

# Session timeout: 10 minutes inactivity
SESSION_TIMEOUT = 600  # seconds


# ══════════════════════════════════════════════════════════════════════════════
#  SESSION MANAGEMENT
# ══════════════════════════════════════════════════════════════════════════════

def touch_session(session_id: str) -> None:
    """Update the last-activity timestamp for a session."""
    _last_activity[session_id] = time.time()


def _check_timeout(session_id: str) -> str | None:
    """
    Returns an expiry message if the session has timed out and clears it.
    Returns None if session is still active.
    """
    if session_id not in _pending:
        return None
    last = _last_activity.get(session_id, time.time())
    if time.time() - last > SESSION_TIMEOUT:
        _pending.pop(session_id, None)
        _last_activity.pop(session_id, None)
        return "⌛ Your previous cart session has expired. Please create a new order."
    return None


# ══════════════════════════════════════════════════════════════════════════════
#  PRIVATE HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def _build_preview(items: list, restaurant_id: str, user_id: str) -> dict:
    total    = sum(it["price"] * it["qty"] for it in items)
    max_prep = max((it.get("prep_time", 15) for it in items), default=15)
    unavail  = [it["dish_name"] for it in items if not it.get("availability", True)]
    return {
        "items":         items,
        "total_price":   total,
        "prep_time_est": max_prep,
        "restaurant_id": restaurant_id,
        "user_id":       user_id,
        "unavailable":   unavail,
    }


def _preview_response(session_id: str) -> dict:
    """Build the standard preview dict from the current pending cart."""
    pending = _pending[session_id]
    items   = pending["items"]
    return {
        "success": True,
        "preview": pending,
        "pending": True,
        "message": (
            f"🛒 Cart updated! {len(items)} item(s) | "
            f"Total: ₹{pending['total_price']} | "
            f"Est. time: {pending['prep_time_est']} mins. "
            f"Say **Confirm** to place, **Edit** to change, or **Cancel** to discard."
        ),
    }


# ══════════════════════════════════════════════════════════════════════════════
#  ORDER PREVIEW / CART FLOW
# ══════════════════════════════════════════════════════════════════════════════

def preview_order(nlp_items: list, item_name: str, quantity: int,
                  session_id: str, user_id: str = "guest",
                  merge: bool = False) -> dict:
    """
    Build / merge into a pending cart without writing to DB.

    If merge=True (or existing cart for session), new items are added to the
    existing cart rather than replacing it.

    nlp_items: list of {\"dish_name\", \"qty\"} from multi-dish NLP.
    item_name / quantity: single-item fallback.
    """
    # Check timeout first
    expired = _check_timeout(session_id)
    if expired:
        pass  # Cart was cleared; continue as fresh create

    # Resolve menu items
    if nlp_items:
        resolved, not_found = resolve_items_from_text(nlp_items)
    elif item_name:
        resolved, not_found = resolve_items_from_text(
            [{"dish_name": item_name, "qty": quantity or 1}]
        )
    else:
        return {
            "success": False,
            "message": "I couldn't figure out what item you want. Please mention a dish name.",
        }

    if not resolved:
        nf = ", ".join(not_found) if not_found else "the requested item"
        return {
            "success": False,
            "message": f"Sorry, '{nf}' is not on the menu. Try 'Show menu' to see available dishes.",
        }

    # Merge into existing cart if one exists
    if session_id in _pending and (merge or _pending.get(session_id)):
        existing_items = _pending[session_id]["items"]
        for new_item in resolved:
            matched = False
            for ex in existing_items:
                if ex["dish_name"].lower() == new_item["dish_name"].lower():
                    ex["qty"] += new_item["qty"]
                    matched = True
                    break
            if not matched:
                existing_items.append(new_item)
        restaurant_id = _pending[session_id]["restaurant_id"]
        user_id_saved = _pending[session_id]["user_id"]
        _pending[session_id] = _build_preview(existing_items, restaurant_id, user_id_saved)
        touch_session(session_id)
        resp = _preview_response(session_id)
        if expired:
            resp["message"] = expired + " Starting a new cart.\n" + resp["message"]
        return resp

    # Fresh cart
    restaurant_id = resolved[0].get("restaurant_id", "r001")
    preview = _build_preview(resolved, restaurant_id, user_id)
    _pending[session_id] = preview
    touch_session(session_id)

    unavail_msg = ""
    if preview["unavailable"]:
        unavail_msg = f" ⚠️ Not available: {', '.join(preview['unavailable'])}."

    resp_msg = (
        f"📋 Order Preview ready! {len(resolved)} item(s) | "
        f"Total: ₹{preview['total_price']} | "
        f"Est. time: {preview['prep_time_est']} mins.{unavail_msg} "
        f"Say **Confirm** to place, **Edit** to change, or **Cancel** to discard."
    )
    if expired:
        resp_msg = expired + "\n" + resp_msg
    return {
        "success": True,
        "preview": preview,
        "pending": True,
        "message": resp_msg,
    }


def get_pending(session_id: str) -> dict | None:
    expired = _check_timeout(session_id)
    if expired:
        return None
    touch_session(session_id)
    return _pending.get(session_id)


def get_cart_summary(session_id: str) -> dict:
    """Return current cart state for VIEW_CART intent."""
    expired = _check_timeout(session_id)
    if expired:
        return {"success": False, "message": expired}
    cart = _pending.get(session_id)
    if not cart:
        return {
            "success": False,
            "message": "🛒 Your cart is empty. Try: 'Order 2 biryanis' or 'Show menu' to start.",
        }
    touch_session(session_id)
    items_str = "\n".join(
        f"  • {it['dish_name']} ×{it['qty']} — ₹{it['price'] * it['qty']}"
        for it in cart["items"]
    )
    return {
        "success": True,
        "preview": cart,
        "pending": True,
        "message": (
            f"🛒 **Your Cart:**\n{items_str}\n\n"
            f"**Total: ₹{cart['total_price']}** | {len(cart['items'])} item(s) | "
            f"Est. {cart['prep_time_est']} mins. "
            f"Say **Confirm** to place or **Edit** to change."
        ),
    }


def edit_pending_order(session_id: str, action: str, dish_name: str = None,
                       qty: int = None) -> dict:
    """
    Edit the stashed pending order.
    action: \"change_qty\" | \"add_dish\" | \"remove_dish\" | \"replace_all\"
    """
    expired = _check_timeout(session_id)
    if expired:
        return {"success": False, "message": expired}

    pending = _pending.get(session_id)
    if not pending:
        return {"success": False, "message": "No pending order to edit. Please place an order first."}

    items = pending["items"]

    if action == "change_qty" and dish_name and qty:
        for it in items:
            if dish_name.lower() in it["dish_name"].lower():
                it["qty"] = qty
                break
        else:
            return {"success": False, "message": f"'{dish_name}' not found in your pending order."}

    elif action == "add_dish" and dish_name:
        resolved, _ = resolve_items_from_text([{"dish_name": dish_name, "qty": qty or 1}])
        if resolved:
            found = False
            for it in items:
                if it["dish_name"].lower() == resolved[0]["dish_name"].lower():
                    it["qty"] += resolved[0]["qty"]
                    found = True
            if not found:
                items.append(resolved[0])
        else:
            return {"success": False, "message": f"'{dish_name}' not found on the menu."}

    elif action == "remove_dish" and dish_name:
        before = len(items)
        items = [it for it in items if dish_name.lower() not in it["dish_name"].lower()]
        if len(items) == before:
            return {"success": False, "message": f"'{dish_name}' is not in your pending order."}

    else:
        return {"success": False, "message": "Unknown edit action."}

    if not items:
        del _pending[session_id]
        _last_activity.pop(session_id, None)
        return {"success": True, "message": "All items removed. Your cart has been cleared.", "preview": None}

    pending["items"] = items
    total = sum(it["price"] * it["qty"] for it in items)
    pending["total_price"] = total
    pending["prep_time_est"] = max(it.get("prep_time", 15) for it in items)
    _pending[session_id] = pending
    touch_session(session_id)

    return {
        "success": True,
        "preview": pending,
        "pending": True,
        "message": f"✏️ Cart updated! {len(items)} item(s) | Total: ₹{total}. Say **Confirm** to place.",
    }


def confirm_order(session_id: str) -> dict:
    """Write the pending order to MongoDB and clear session."""
    expired = _check_timeout(session_id)
    if expired:
        return {"success": False, "message": expired}

    pending = _pending.get(session_id)
    if not pending:
        return {"success": False, "message": "No pending order to confirm. Please create an order first."}

    unavail = pending.get("unavailable", [])
    if unavail:
        return {
            "success": False,
            "message": f"Cannot confirm — these items are out of stock: {', '.join(unavail)}. Please edit your order.",
        }

    doc = insert_order(
        items         = pending["items"],
        restaurant_id = pending.get("restaurant_id", "r001"),
        user_id       = pending.get("user_id", "guest"),
    )
    _pending.pop(session_id, None)
    _last_activity.pop(session_id, None)

    return {
        "success": True,
        "message": f"✅ Order #{doc['order_id']} confirmed! Total: ₹{doc['total_price']}. Est. time: {pending['prep_time_est']} mins. Status: Pending 🕐",
        "order":   doc,
    }


def discard_pending(session_id: str) -> dict:
    """Cancel the pending (unconfirmed) order / cart."""
    if session_id in _pending:
        del _pending[session_id]
        _last_activity.pop(session_id, None)
        return {"success": True, "message": "🗑️ Your cart has been cleared."}
    return {"success": False, "message": "No pending order to discard."}


# ══════════════════════════════════════════════════════════════════════════════
#  CONFIRMED ORDER OPERATIONS
# ══════════════════════════════════════════════════════════════════════════════

def track_order(order_id: int) -> dict:
    """Retrieve details of a confirmed order."""
    if not order_id:
        return {"success": False, "message": "Please provide a valid Order ID."}
    doc = get_order(int(order_id))
    if not doc:
        return {"success": False, "message": f"No order found with ID {order_id}."}

    items_str = ", ".join(f"{it['qty']}× {it['dish_name']}" for it in doc.get("items", []))
    return {
        "success": True,
        "message": (
            f"🔍 Order #{doc['order_id']}: {items_str} | "
            f"Status: **{doc['status'].upper()}** | Total: ₹{doc.get('total_price', '—')}"
        ),
        "order": doc,
    }


def modify_order(order_id: int, quantity: int = None, item: str = None) -> dict:
    """Update quantity or item on a confirmed order."""
    if not order_id:
        return {"success": False, "message": "Please provide an Order ID."}
    order_id = int(order_id)
    existing = get_order(order_id)
    if not existing:
        return {"success": False, "message": f"No order found with ID {order_id}."}
    if existing.get("status") == "cancelled":
        return {"success": False, "message": f"Order #{order_id} is cancelled and cannot be modified."}

    updates = {"status": "modified"}
    changes = []

    if quantity and int(quantity) > 0:
        items = existing.get("items", [])
        if items:
            items[0]["qty"] = int(quantity)
            updates["items"] = items
            updates["total_price"] = sum(it["price"] * it["qty"] for it in items)
            changes.append(f"quantity → {quantity}")

    if item:
        resolved, _ = resolve_items_from_text([{"dish_name": item, "qty": quantity or 1}])
        if resolved:
            updates["items"] = resolved
            updates["total_price"] = sum(it["price"] * it["qty"] for it in resolved)
            updates["restaurant_id"] = resolved[0].get("restaurant_id", "r001")
            changes.append(f"item → {resolved[0]['dish_name']}")

    if not changes:
        return {"success": False, "message": "Please provide a new quantity or dish to update."}

    update_order(order_id, updates)
    updated = get_order(order_id)
    return {
        "success": True,
        "message": f"✏️ Order #{order_id} updated! Changes: {', '.join(changes)}.",
        "order":   updated,
    }


def cancel_order(order_id: int) -> dict:
    """Cancel (soft-delete) a confirmed order."""
    if not order_id:
        return {"success": False, "message": "Please provide an Order ID to cancel."}
    order_id = int(order_id)
    existing = get_order(order_id)
    if not existing:
        return {"success": False, "message": f"No order found with ID {order_id}."}
    if existing.get("status") == "cancelled":
        return {"success": False, "message": f"Order #{order_id} is already cancelled."}
    update_order(order_id, {"status": "cancelled"})
    return {
        "success": True,
        "message": f"❌ Order #{order_id} has been cancelled.",
        "order":   get_order(order_id),
    }


def get_order_history(user_id: str = "guest") -> dict:
    """Return past confirmed orders for a user."""
    orders = get_all_orders(user_id=user_id)
    if not orders:
        return {"success": True, "message": "📭 No previous orders found.", "orders": []}
    return {
        "success": True,
        "message": f"📋 You have {len(orders)} previous order(s).",
        "orders":  orders,
    }


def repeat_last_order(user_id: str, session_id: str) -> dict:
    """Repeat the most recent confirmed order as a new preview."""
    orders    = get_all_orders(user_id=user_id)
    confirmed = [o for o in orders if o.get("status") != "cancelled"]
    if not confirmed:
        return {"success": False, "message": "No previous order found to repeat."}
    last  = confirmed[0]
    items = last.get("items", [])
    if not items:
        return {"success": False, "message": "Previous order has no items."}
    return preview_order(
        nlp_items  = [{"dish_name": it["dish_name"], "qty": it["qty"]} for it in items],
        item_name  = None,
        quantity   = None,
        session_id = session_id,
        user_id    = user_id,
        merge      = False,
    )


def list_all_orders_manager() -> dict:
    all_orders = get_all_orders()
    return {"success": True, "orders": all_orders, "message": f"{len(all_orders)} order(s) total."}


# ══════════════════════════════════════════════════════════════════════════════
#  NAMED CART API  (clean public interface for cart operations)
#  All functions accept session_id and operate on the in-memory pending cart.
# ══════════════════════════════════════════════════════════════════════════════

def create_cart(session_id: str, user_id: str = "guest",
                nlp_items: list = None, item_name: str = "",
                quantity: int = 1) -> dict:
    """
    Create a fresh cart (or restart after expiry).
    Equivalent to placing a new order preview.
    """
    return preview_order(
        nlp_items  = nlp_items or [],
        item_name  = item_name,
        quantity   = quantity,
        session_id = session_id,
        user_id    = user_id,
        merge      = False,
    )


def add_item(session_id: str, dish_name: str, qty: int = 1) -> dict:
    """
    Add a dish to the active cart (merges if dish already in cart).
    If no cart exists, creates one.
    """
    if session_id in _pending:
        return edit_pending_order(session_id, "add_dish", dish_name=dish_name, qty=qty)
    return preview_order(
        nlp_items  = [{"dish_name": dish_name, "qty": qty}],
        item_name  = "",
        quantity   = qty,
        session_id = session_id,
        merge      = False,
    )


def remove_item(session_id: str, dish_name: str) -> dict:
    """Remove a dish from the active cart."""
    return edit_pending_order(session_id, "remove_dish", dish_name=dish_name)


def replace_item(session_id: str, from_dish: str, to_dish: str, qty: int = 1) -> dict:
    """
    Replace one dish with another in the active cart.
    Removes from_dish and adds to_dish with the given qty.
    """
    remove_result = edit_pending_order(session_id, "remove_dish", dish_name=from_dish)
    if not remove_result.get("success"):
        return remove_result
    return edit_pending_order(session_id, "add_dish", dish_name=to_dish, qty=qty)


def increase_quantity(session_id: str, dish_name: str, delta: int = 1) -> dict:
    """Increase quantity of a dish in the active cart by delta."""
    pending = _pending.get(session_id)
    if not pending:
        return {"success": False, "message": "No active cart. Please place an order first."}
    for it in pending["items"]:
        if dish_name.lower() in it["dish_name"].lower():
            new_qty = it["qty"] + delta
            return edit_pending_order(session_id, "change_qty", dish_name=dish_name, qty=new_qty)
    return {"success": False, "message": f"'{dish_name}' not found in your cart."}


def decrease_quantity(session_id: str, dish_name: str, delta: int = 1) -> dict:
    """
    Decrease quantity of a dish in the active cart by delta.
    If quantity reaches 0, the dish is removed.
    """
    pending = _pending.get(session_id)
    if not pending:
        return {"success": False, "message": "No active cart. Please place an order first."}
    for it in pending["items"]:
        if dish_name.lower() in it["dish_name"].lower():
            new_qty = max(0, it["qty"] - delta)
            if new_qty == 0:
                return edit_pending_order(session_id, "remove_dish", dish_name=dish_name)
            return edit_pending_order(session_id, "change_qty", dish_name=dish_name, qty=new_qty)
    return {"success": False, "message": f"'{dish_name}' not found in your cart."}


def view_cart(session_id: str) -> dict:
    """Return a human-readable summary of the current cart. Alias for get_cart_summary."""
    return get_cart_summary(session_id)

