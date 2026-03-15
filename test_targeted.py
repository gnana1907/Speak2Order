# -*- coding: utf-8 -*-
"""
Targeted HTTP test: Hindi biryani cart + confirm timestamp.
"""
import json, urllib.request, sys
BASE = "http://localhost:5000"
PASS = []; FAIL = []

def post(path, body):
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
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

print("\n[A] Hindi: \u0926\u094b \u092c\u093f\u0930\u092f\u093e\u0928\u0940 \u0911\u0930\u094d\u0921\u0930 \u0915\u0930\u094b")
r = post("/api/command", {"text": "\u0926\u094b \u092c\u093f\u0930\u092f\u093e\u0928\u0940 \u0911\u0930\u094d\u0921\u0930 \u0915\u0930\u094b",
                          "session_id": "hi_new", "user_id": "t", "language": "hi"})
print("  Response:", json.dumps(r)[:200])
check("Hindi CREATE_ORDER", r.get("intent") == "CREATE_ORDER", f"(got {r.get('intent')})")
check("Hindi cart_count>=1", r.get("cart_count", 0) >= 1, f"(got {r.get('cart_count')} success={r.get('success')} response={r.get('response','')[:80]})")

print("\n[B] Confirm order + timestamp")
# Fresh session
post("/api/command", {"text": "Order 2 chicken biryani", "session_id": "ts2", "user_id": "t", "language": "en"})
rc = post("/api/command", {"text": "confirm", "session_id": "ts2", "user_id": "t", "language": "en"})
print("  Confirm response:", json.dumps(rc)[:300])
check("Confirm success", rc.get("success"))
order = rc.get("order") or {}
check("created_date in order", bool(order.get("created_date")))
check("created_time in order", bool(order.get("created_time")))
check("timestamp in order",    bool(order.get("timestamp")))

print(f"\nPassed: {len(PASS)}  Failed: {len(FAIL)}")
if FAIL: print("Failed:", ', '.join(FAIL))
sys.exit(len(FAIL))
