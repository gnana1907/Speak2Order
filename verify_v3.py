"""
Speak2Order v3 – Quick verification script
Run: python verify_v3.py
"""
import json, urllib.request, sys

BASE = "http://localhost:5000"
PASS = []; FAIL = []

def post(path, body):
    data = json.dumps(body).encode()
    req  = urllib.request.Request(
        BASE + path, data=data, headers={'Content-Type': 'application/json'})
    r = urllib.request.urlopen(req, timeout=10)
    return json.loads(r.read())

def get(path):
    r = urllib.request.urlopen(BASE + path, timeout=10)
    return json.loads(r.read())

def check(name, cond, detail=""):
    if cond:
        print(f"  ✅ {name}")
        PASS.append(name)
    else:
        print(f"  ❌ {name} {detail}")
        FAIL.append(name)

SID = "verify_session_001"

print("\n══════════════════════════════════════════")
print("  Speak2Order v3 – Verification Suite")
print("══════════════════════════════════════════\n")

# 1. Health
print("[1] Health Check")
try:
    h = get('/api/health')
    check("Server reachable", h.get("status") == "healthy")
    check("DB connected", bool(h.get("db_backend")))
except Exception as e:
    print(f"  ❌ Server not reachable: {e}"); sys.exit(1)

# 2. View Menu
print("\n[2] VIEW_MENU intent")
r = post('/api/command', {'text':'Show menu','session_id':SID,'user_id':'tester','language':'en'})
check("VIEW_MENU detected", r.get('intent') == 'VIEW_MENU')
check("Menu data returned", bool(r.get('data')))

# 3. Create order (fresh cart)
print("\n[3] CREATE_ORDER – fresh cart (2 chicken biryani)")
r = post('/api/command', {'text':'Order 2 chicken biryani','session_id':SID,'user_id':'tester','language':'en'})
check("CREATE_ORDER intent", r.get('intent') == 'CREATE_ORDER')
check("Cart pending", r.get('pending') == True)
check("cart_count >= 2", (r.get('cart_count') or 0) >= 2)

# 4. ADD_TO_CART / CREATE_ORDER merge (critical fix test)
print("\n[4] Cart merge – add paneer butter masala to existing cart")
r2 = post('/api/command', {'text':'Add paneer butter masala to my order','session_id':SID,'user_id':'tester','language':'en'})
# cart_count should be > the previous count
prev_count = 2
check("Still pending", r2.get('pending') == True)
check("Cart count increased", (r2.get('cart_count') or 0) > prev_count,
      f"(cart_count={r2.get('cart_count')}, expected > {prev_count})")

# 5. VIEW_CART intent
print("\n[5] VIEW_CART intent")
r3 = post('/api/command', {'text':'Show my cart','session_id':SID,'user_id':'tester','language':'en'})
check("VIEW_CART intent", r3.get('intent') == 'VIEW_CART')
check("Preview in cart response", bool(r3.get('preview')))

# 6. Hindi intent
print("\n[6] Hindi intent – 'menu dikhao'")
rh = post('/api/command', {'text':'menu dikhao','session_id':'hindi_test','user_id':'tester','language':'hi'})
check("Hindi → VIEW_MENU", rh.get('intent') == 'VIEW_MENU', f"(got {rh.get('intent')})")

# 7. Confirm order
print("\n[7] CONFIRM_ORDER")
rc = post('/api/command', {'text':'confirm','session_id':SID,'user_id':'tester','language':'en'})
check("CONFIRM_ORDER intent", rc.get('intent') == 'CONFIRM_ORDER')
check("Order placed (success)", rc.get('success') == True)

# 8. Cart cleared after confirm
r4 = get(f'/api/cart/{SID}')
check("Cart empty after confirm", r4.get('success') == False)

# 9. Offers
print("\n[8] VIEW_OFFERS intent")
ro = post('/api/command', {'text':'Show offers','session_id':'s2','user_id':'tester','language':'en'})
check("VIEW_OFFERS intent", ro.get('intent') == 'VIEW_OFFERS')

# 10. Homophone "a couple of biryanis"
print("\n[9] Homophone fix – 'a couple of biryanis'")
rh2 = post('/api/command', {'text':'Order a couple of biryanis','session_id':'couple_test','user_id':'tester','language':'en'})
check("CREATE_ORDER detected", rh2.get('intent') == 'CREATE_ORDER')
preview = rh2.get('preview') or {}
items = preview.get('items', [])
qty = items[0]['qty'] if items else 0
check("Qty = 2 (couple resolved)", qty == 2, f"(got qty={qty})")

# Summary
print("\n══════════════════════════════════════════")
print(f"  Passed: {len(PASS)}  |  Failed: {len(FAIL)}")
if FAIL:
    print("  Failed tests:", ', '.join(FAIL))
print("══════════════════════════════════════════\n")
sys.exit(len(FAIL))
