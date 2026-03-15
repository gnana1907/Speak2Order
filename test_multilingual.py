# -*- coding: utf-8 -*-
"""
Speak2Order v3 — Multilingual NLP + Timestamp Flow Verification
Run: python test_multilingual.py
Uses live Flask server on localhost:5000.
"""
import json, urllib.request, sys

BASE = "http://localhost:5000"
PASS = []; FAIL = []

def post(path, body):
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req  = urllib.request.Request(
        BASE + path, data=data,
        headers={"Content-Type": "application/json; charset=utf-8"})
    r = urllib.request.urlopen(req, timeout=10)
    return json.loads(r.read().decode("utf-8"))

def check(name, cond, detail=""):
    if cond:
        print(f"  \u2705 {name}")
        PASS.append(name)
    else:
        print(f"  \u274c {name} {detail}")
        FAIL.append(name)

print("\n\u2550"*46)
print("  Speak2Order v3 \u2014 Multilingual & Timestamp Tests")
print("\u2550"*46 + "\n")

SID = "ml_test_session"

# Test 1: Hindi Devanagari — "दो बिरयानी ऑर्डर करो"
print("[1] Hindi native: \u092f\u094b \u092c\u093f\u0930\u092f\u093e\u0928\u0940 \u0911\u0930\u094d\u0921\u0930 \u0915\u0930\u094b")
r = post("/api/command", {"text": "\u0926\u094b \u092c\u093f\u0930\u092f\u093e\u0928\u0940 \u0911\u0930\u094d\u0921\u0930 \u0915\u0930\u094b",
                           "session_id": "hi_s1", "user_id": "tester", "language": "hi"})
check("Hindi CREATE_ORDER detected", r.get("intent") == "CREATE_ORDER", f"(got {r.get('intent')})")
check("Hindi cart active (biryani found)", r.get("cart_count", 0) >= 1 or r.get("pending") == True,
      f"cart_count={r.get('cart_count')} pending={r.get('pending')}")

# Test 2: Telugu native — "రెండు బిర్యానీలు ఆర్డర్ చేయండి"
print("\n[2] Telugu native: \u0c30\u0c46\u0c02\u0c21\u0c41 \u0c2c\u0c3f\u0c30\u0c4d\u0c2f\u0c3e\u0c28\u0c40\u0c32\u0c41 \u0c06\u0c30\u0c4d\u0c21\u0c30\u0c4d \u0c1a\u0c47\u0c2f\u0c02\u0c21\u0c3f")
r = post("/api/command", {"text": "\u0c30\u0c46\u0c02\u0c21\u0c41 \u0c2c\u0c3f\u0c30\u0c4d\u0c2f\u0c3e\u0c28\u0c40\u0c32\u0c41 \u0c06\u0c30\u0c4d\u0c21\u0c30\u0c4d \u0c1a\u0c47\u0c2f\u0c02\u0c21\u0c3f",
                           "session_id": "te_s1", "user_id": "tester", "language": "te"})
check("Telugu CREATE_ORDER detected", r.get("intent") == "CREATE_ORDER", f"(got {r.get('intent')})")
preview = r.get("preview") or {}
items = preview.get("items", [])
check("Telugu qty=2 resolved", any(it.get("qty") == 2 for it in items),
      f"items={items}")

# Test 3: Kannada native — "ಎರಡು ಬಿರಿಯಾನಿ ಆರ್ಡರ್ ಮಾಡಿ"
print("\n[3] Kannada native: \u0c86\u0cb0\u0ccd\u0ca1\u0cb0\u0ccd \u0cae\u0cbe\u0ca1\u0cbf")
r = post("/api/command", {"text": "\u0c86\u0cb0\u0ccd\u0ca1\u0cb0\u0ccd \u0cae\u0cbe\u0ca1\u0cbf \u0cac\u0cbf\u0cb0\u0cbf\u0caf\u0cbe\u0ca8\u0cbf",
                           "session_id": "kn_s1", "user_id": "tester", "language": "kn"})
check("Kannada CREATE_ORDER detected", r.get("intent") == "CREATE_ORDER", f"(got {r.get('intent')})")

# Test 4: Hindi romanised — menu dikhao
print("\n[4] Hindi romanised: menu dikhao")
r = post("/api/command", {"text": "menu dikhao", "session_id": "ro_hi", "user_id": "tester", "language": "hi"})
check("Hindi romanised VIEW_MENU", r.get("intent") == "VIEW_MENU", f"(got {r.get('intent')})")

# Test 5: UNKNOWN intent fix — Fix 5
print("\n[5] UNKNOWN intent fix: 'xyzabc qwerty'")
r = post("/api/command", {"text": "xyzabc qwerty", "session_id": "unk_s", "user_id": "tester", "language": "en"})
check("UNKNOWN intent detected", r.get("intent") == "UNKNOWN")
resp = r.get("response", "")
check("Response suggests menu", "menu" in resp.lower() or "couldn't understand" in resp.lower(),
      f"(response={resp[:60]})")

# Test 6: Confirm order creates timestamp in DB
print("\n[6] Timestamp flow: order → confirm → check timestamp in DB")
post("/api/command", {"text": "Order 2 chicken biryani", "session_id": "ts_check", "user_id": "tester", "language": "en"})
rc = post("/api/command", {"text": "confirm", "session_id": "ts_check", "user_id": "tester", "language": "en"})
check("Confirm success", rc.get("success") == True, f"(response={rc.get('response','')[:60]})")
order = rc.get("order") or {}
check("created_date stored", bool(order.get("created_date")), f"(order keys={list(order.keys())})")
check("created_time stored", bool(order.get("created_time")), f"(got {order.get('created_time')})")
check("timestamp stored",    bool(order.get("timestamp")), f"(got {order.get('timestamp')})")

# Test 7: Telugu ADD_TO_CART romanised (jodiyinchu)
print("\n[7] Telugu romanised ADD_TO_CART: 'jodiyinchu biryani'")
r = post("/api/command", {"text": "jodiyinchu biryani", "session_id": "te_add", "user_id": "tester", "language": "te"})
check("Telugu jodiyinchu → ADD_TO_CART", r.get("intent") == "ADD_TO_CART", f"(got {r.get('intent')})")

# Test 8: English "add X to my order"
print("\n[8] English ADD_TO_CART: 'add 1 paneer tikka to my order'")
# First create a cart
post("/api/command", {"text": "Order 2 chicken biryani", "session_id": "add_s", "user_id": "tester", "language": "en"})
r = post("/api/command", {"text": "add 1 paneer tikka to my order", "session_id": "add_s", "user_id": "tester", "language": "en"})
check("ADD_TO_CART or CREATE_ORDER intent", r.get("intent") in ("ADD_TO_CART", "CREATE_ORDER"), f"(got {r.get('intent')})")
check("Cart count increased", r.get("cart_count", 0) > 2, f"(cart_count={r.get('cart_count')})")

print(f"\n{'='*46}")
print(f"  Passed: {len(PASS)}  |  Failed: {len(FAIL)}")
if FAIL:
    print(f"  Failed: {', '.join(FAIL)}")
print("="*46 + "\n")
sys.exit(len(FAIL))
