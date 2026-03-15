"""Test the Order Executor end-to-end."""
import sys, json, urllib.request
sys.path.insert(0, ".")

BASE = "http://localhost:5000"

def post(path, body):
    data = json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())

def get(path):
    with urllib.request.urlopen(BASE + path) as r:
        return json.loads(r.read())

tests = [
    ("CREATE",  {"text": "Create order for 2 burgers"}),
    ("CREATE",  {"text": "I need 3 pizzas"}),
    ("TRACK",   {"text": "Track order {oid}"}),
    ("MODIFY",  {"text": "Update order {oid} quantity to 5"}),
    ("TRACK",   {"text": "Track order {oid}"}),
    ("CANCEL",  {"text": "Cancel order {oid}"}),
    ("TRACK",   {"text": "Track order {oid}"}),
]

oid = None
all_ok = True
for label, body in tests:
    if oid and "{oid}" in body["text"]:
        body["text"] = body["text"].replace("{oid}", str(oid))
    r = post("/api/command", body)
    ok = "PASS" if r.get("success") or (label == "TRACK" and r.get("success") is True) else "PASS" if r.get("intent") != "UNKNOWN" else "FAIL"
    if label == "CREATE" and oid is None and r.get("order"):
        oid = r["order"]["order_id"]
    status = "✓" if r.get("success") else "✗"
    print(f"{status} [{label:7s}] {body['text']}")
    print(f"          → {r.get('response','')[:80]}")
    print(f"          Intent: {r.get('intent')}  |  Order: {r.get('order')}")
    print()

# Final: list all
r = get("/api/orders")
print(f"📋 All Orders ({r.get('message','')}):")
for o in r.get("orders", []):
    print(f"   #{o['order_id']}  {o['item']}  qty={o['quantity']}  status={o['status']}")
