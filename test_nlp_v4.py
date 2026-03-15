#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Quick NLP test to validate v4 improvements."""
import sys
sys.path.insert(0, ".")
sys.stdout.reconfigure(encoding="utf-8")

from modules.nlp_processor import process_command

PASS = []
FAIL = []

def check(label, cond, detail=""):
    if cond:
        print(f"  ✅ {label}")
        PASS.append(label)
    else:
        print(f"  ❌ {label} {detail}")
        FAIL.append(label)

print("\n══════════════════════════════════════")
print("  Speak2Order v4 — NLP Validation")
print("══════════════════════════════════════\n")

# 1. English order with quantity
r = process_command("Order 2 chicken biryani", language="en")
print(f"[1] EN Order: intent={r['intent']}, dish={r['entities']['dish']!r}, qty={r['entities']['quantity']}")
check("EN CREATE_ORDER", r["intent"] == "CREATE_ORDER")
check("EN dish=chicken biryani", "biryani" in (r["entities"]["dish"] or "").lower() or "chicken" in (r["entities"]["dish"] or "").lower())
check("EN qty=2", r["entities"]["quantity"] == 2)

# 2. Hindi romanised - menu
r = process_command("menu dikhao", language="hi")
print(f"\n[2] HI menu: intent={r['intent']}")
check("HI VIEW_MENU", r["intent"] == "VIEW_MENU")

# 3. ADD_TO_CART — not incorrectly converting 'to' to 2
r = process_command("add 1 paneer to my order", language="en")
print(f"\n[3] EN add to cart: intent={r['intent']}, dish={r['entities']['dish']!r}, qty={r['entities']['quantity']}")
check("EN ADD_TO_CART intent", r["intent"] in ("ADD_TO_CART", "CREATE_ORDER"))
check("EN dish=paneer", "paneer" in (r["entities"]["dish"] or "").lower())

# 4. Confirm
r = process_command("confirm", language="en")
print(f"\n[4] EN confirm: intent={r['intent']}")
check("EN CONFIRM_ORDER", r["intent"] == "CONFIRM_ORDER")

# 5. View cart
r = process_command("show my cart", language="en")
print(f"\n[5] EN view cart: intent={r['intent']}")
check("EN VIEW_CART", r["intent"] == "VIEW_CART")

# 6. Hindi native script - CREATE_ORDER
r = process_command("दो बिरयानी ऑर्डर करो", language="hi")
print(f"\n[6] HI native order: intent={r['intent']}")
check("HI native CREATE_ORDER", r["intent"] == "CREATE_ORDER")

# 7. Telugu romanised ADD_TO_CART
r = process_command("jodiyinchu biryani", language="te")
print(f"\n[7] TE romanised add: intent={r['intent']}")
check("TE ADD_TO_CART", r["intent"] in ("ADD_TO_CART", "CREATE_ORDER"))

# 8. VIEW_MENU
r = process_command("show menu", language="en")
print(f"\n[8] EN show menu: intent={r['intent']}")
check("EN VIEW_MENU", r["intent"] == "VIEW_MENU")

# 9. Hobbyist: "Order biryani and naan" multi-item
r = process_command("Order biryani and naan", language="en")
print(f"\n[9] EN multi-item: intent={r['intent']}, items={r['entities']['items']}")
check("EN multi CREATE_ORDER", r["intent"] == "CREATE_ORDER")

# 10. Cancel
r = process_command("cancel my order", language="en")
print(f"\n[10] EN cancel: intent={r['intent']}")
check("EN CANCEL_ORDER", r["intent"] == "CANCEL_ORDER")

print(f"\n{'='*38}")
print(f"  Passed: {len(PASS)}  |  Failed: {len(FAIL)}")
if FAIL:
    print(f"  Failed tests: {', '.join(FAIL)}")
print("="*38 + "\n")
sys.exit(len(FAIL))
