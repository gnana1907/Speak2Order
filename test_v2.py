"""End-to-end verification for Speak2Order v2"""
import json, urllib.request

BASE = 'http://localhost:5000'
ok = err = 0

def post(path, body):
    d = json.dumps(body).encode()
    r = urllib.request.Request(BASE+path, d, {'Content-Type':'application/json'})
    return json.loads(urllib.request.urlopen(r).read())

def get(path):
    return json.loads(urllib.request.urlopen(BASE+path).read())

def p(label, res):
    global ok, err
    success = res.get('success') or res.get('status') == 'ok'
    sym = 'PASS' if success else 'FAIL'
    msg = (res.get('response') or res.get('message') or '')[:70]
    print(f'  {sym} [{label}] {msg}')
    if success: ok += 1
    else: err += 1
    return success

sess = 'test_sess_001'
uid  = 'test_user_001'
def cmd(t):
    return post('/api/command', {'text':t,'session_id':sess,'user_id':uid,'language':'en','preference':'any'})

print("=== PHASE 1: Health + Data ===")
h = get('/api/health'); p('HEALTH', h)
m = get('/api/menu');   print('  INFO  Menu items:', m['count'])
o = get('/api/offers'); print('  INFO  Offers:', len(o['offers']))
tp = get('/api/top-picks'); print('  INFO  Top picks:', len(tp['picks']))
r = get('/api/restaurants'); print('  INFO  Restaurants:', len(r['restaurants']))

print("\n=== PHASE 2: Discovery Intents ===")
for text, lbl in [
    ('Show me the full menu', 'VIEW_MENU'),
    ('Show todays top picks', 'TOP_PICKS'),
    ('Show offers', 'VIEW_OFFERS'),
    ('Recommend something', 'RECOMMEND'),
    ('Is Chicken Biryani available', 'CHECK_AVAIL'),
]:
    r = cmd(text); p(lbl, r)

print("\n=== PHASE 3: Word Confusion + Multi-Dish Preview ===")
r = cmd('Create order for too chicken biryanis and 1 butter naan')
p('MULTI_DISH_PREVIEW', r)
print('  intent =', r.get('intent'), '| pending =', r.get('pending'))
if r.get('preview'):
    pv = r['preview']
    names = [i['dish_name']+'x'+str(i['qty']) for i in pv['items']]
    print('  Preview:', names, '| Total: Rs' + str(pv['total_price']) + ' | ' + str(pv['prep_time_est']) + 'min')

print("\n=== PHASE 4: Confirm Flow ===")
r = cmd('yes confirm')
p('CONFIRM', r)
oid = (r.get('order') or {}).get('order_id')
print('  Order ID:', oid)

print("\n=== PHASE 5: Track ===")
if oid:
    r = cmd('Track order ' + str(oid)); p('TRACK', r)

print("\n=== PHASE 6: Single order + homophone ===")
r = cmd('Give me two biryanis'); p('TWO=2', r)
if r.get('pending'): cmd('cancel')

print("\n=== PHASE 7: Order History + Repeat ===")
r = cmd('Show my previous orders'); p('HISTORY', r)
r = cmd('Repeat my last order');    p('REPEAT', r)
if r.get('pending'): cmd('cancel')

print("\n=== PHASE 8: Restaurant API ===")
r = get('/api/restaurant/orders'); print('  INFO  Restaurant orders:', len(r.get('orders', [])))
r = get('/api/restaurant/analytics?restaurant_id=r001')
print('  INFO  Analytics:', 'today=' + str(r.get('orders_today')), 'total=' + str(r.get('orders_total')))
if r.get('top_dish'): print('  INFO  Top dish:', r['top_dish'].get('name'))

print("\n=== RESULT:", ok, "passed,", err, "failed ===")
