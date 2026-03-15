/* Speak2Order v3 – restaurant.js
   Restaurant Dashboard: live orders, kitchen queue, menu, offers, analytics
   Auto-refresh every 15s · Accept/Reject/Prepare/Ready · Audio alerts
   Browser notifications · Kitchen elapsed timer · Offer management
*/
'use strict';

const API = '';

// ── Session ────────────────────────────────────────────────────────
const SESSION = (() => { try { return JSON.parse(localStorage.getItem('s2o_session') || '{}'); } catch { return {}; } })();
let RESTAURANT_ID = SESSION.restaurant_id || 'r001';
const RESTAURANT_NAME = SESSION.name || 'Restaurant';

const $ = id => document.getElementById(id);

// ── State ──────────────────────────────────────────────────────────
let ALL_ORDERS = [];
let PREV_COUNT = 0;

// Init
(async () => {
  const rn = $('restName');
  if (rn) rn.textContent = RESTAURANT_NAME + ' Dashboard';

  const rFilter = $('restFilter');
  if (rFilter) { rFilter.value = RESTAURANT_ID; rFilter.addEventListener('change', () => { RESTAURANT_ID = rFilter.value; refreshAll(); }); }

  setupTabs();
  setupForms();
  setupHeader();
  await checkHealth();
  await refreshAll();
  setInterval(refreshAll, 15000);
  requestNotificationPermission();
})();

// ── Tabs ────────────────────────────────────────────────────────────
function setupTabs() {
  const tabs = document.querySelectorAll('.r-tab');
  tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      tabs.forEach(t => { t.classList.remove('active'); t.setAttribute('aria-selected', 'false'); });
      tab.classList.add('active'); tab.setAttribute('aria-selected', 'true');
      document.querySelectorAll('.r-tab-pane').forEach(p => p.classList.add('hidden'));
      const pane = $('tab-' + tab.dataset.tab);
      if (pane) pane.classList.remove('hidden');
      if (tab.dataset.tab === 'analytics') loadAnalytics();
      if (tab.dataset.tab === 'menu') loadMenu();
      if (tab.dataset.tab === 'offers') loadOffers();
      if (tab.dataset.tab === 'kitchen') renderKitchenQueue();
    });
  });
}

// ── Header buttons ─────────────────────────────────────────────────
function setupHeader() {
  const refresh = $('rRefreshBtn');
  if (refresh) {
    refresh.addEventListener('click', async () => {
      refresh.textContent = '⟳'; refresh.style.animation = 'spin .6s linear infinite';
      await refreshAll();
      refresh.style.animation = '';
    });
  }
  const logout = $('rLogoutBtn');
  if (logout) logout.addEventListener('click', () => {
    localStorage.removeItem('s2o_session');
    window.location.href = '/login';
  });
}

// ── Health ─────────────────────────────────────────────────────────
async function checkHealth() {
  try {
    const d = await get('/api/health');
    const badge = $('rDbBadge');
    if (badge) { badge.textContent = '🗄️ ' + d.db_backend; badge.classList.add('ok'); }
  } catch { }
}

// ── Refresh all ──────────────────────────────────────────────────────
async function refreshAll() {
  await loadOrders();
}

// ── ORDERS ──────────────────────────────────────────────────────────
async function loadOrders() {
  try {
    const url = RESTAURANT_ID ? `/api/restaurant/orders?restaurant_id=${RESTAURANT_ID}` : '/api/restaurant/orders';
    const d = await get(url);
    ALL_ORDERS = d.orders || [];
    renderOrderStats(ALL_ORDERS);
    renderOrdersTable(ALL_ORDERS);

    // Notification for new pending orders
    const pendingCount = ALL_ORDERS.filter(o => o.status === 'pending' || o.status === 'created').length;
    const badge = $('pendingBadge');
    if (badge) {
      if (pendingCount > 0) { badge.textContent = pendingCount; badge.style.display = 'inline'; }
      else badge.style.display = 'none';
    }
    if (pendingCount > PREV_COUNT) notifyNewOrder(pendingCount);
    PREV_COUNT = pendingCount;
  } catch { showToast('⚠️ Failed to load orders'); }
}

function renderOrderStats(orders) {
  const cnt = s => orders.filter(o => o.status === s).length;
  const set = (id, n) => { const e = $(id); if (e) e.textContent = n; };
  set('rTotal', orders.length);
  set('rPending', cnt('pending') + cnt('created'));
  set('rAccepted', cnt('accepted'));
  set('rPreparing', cnt('preparing'));
  set('rReady', cnt('ready'));
  set('rDelivered', cnt('delivered'));
  // Revenue: total of all completed/accepted orders
  const revenue = orders
    .filter(o => !['cancelled', 'rejected'].includes(o.status))
    .reduce((sum, o) => sum + (parseFloat(o.total_price) || 0), 0);
  set('rRevenue', '₹' + revenue.toFixed(0));
}

function renderOrdersTable(orders) {
  const body = $('rOrdersBody');
  if (!body) return;
  if (!orders.length) { body.innerHTML = '<tr class="r-empty"><td colspan="6">No orders yet.</td></tr>'; return; }

  body.innerHTML = orders.map(o => {
    const items = (o.items || []).map(it => `${it.qty || 1}× ${cap(it.dish_name || it.dish || '')}`).join(', ');
    const dt = (o.created_date || (o.created_at || '').slice(0, 10)) + ' ' + (o.created_time || (o.created_at || '').slice(11, 16));
    const actions = buildActions(o);
    return `<tr>
      <td><span style="font-family:var(--mono);color:var(--accent2);font-weight:600">#${o.order_id}</span></td>
      <td style="font-size:.8rem;max-width:180px">${items}</td>
      <td>₹${o.total_price || '—'}</td>
      <td style="font-size:.74rem;color:var(--muted)">${dt}</td>
      <td><span class="r-status s-${o.status}">${o.status}</span></td>
      <td>${actions}</td>
    </tr>`;
  }).join('');
}

function buildActions(o) {
  const s = o.status;
  const btn = (cls, label, newStatus) =>
    `<button class="r-act ${cls}" onclick="updateStatus(${o.order_id},'${newStatus}')">${label}</button>`;

  if (s === 'created' || s === 'pending') {
    return `<div class="r-action-btns">${btn('ra-accept', '✓ Accept', 'accepted')}${btn('ra-reject', '✗ Reject', 'rejected')}</div>`;
  }
  if (s === 'accepted') {
    return `<div class="r-action-btns">${btn('ra-prep', '▶ Preparing', 'preparing')}${btn('ra-reject', '✗ Reject', 'rejected')}</div>`;
  }
  if (s === 'preparing') {
    return `<div class="r-action-btns">${btn('ra-ready', '✅ Ready', 'ready')}</div>`;
  }
  if (s === 'ready') {
    return `<div class="r-action-btns">${btn('ra-deliver', '🚀 Delivered', 'delivered')}</div>`;
  }
  return `<span style="color:var(--muted);font-size:.75rem">${s}</span>`;
}

window.updateStatus = async (orderId, status) => {
  try {
    await post(`/api/restaurant/orders/${orderId}/status`, { status });
    showToast(`✅ Order #${orderId} → ${status}`);
    await loadOrders();
    renderKitchenQueue();
  } catch { showToast('⚠ Failed to update status'); }
};

// ── KITCHEN QUEUE ────────────────────────────────────────────────────
function renderKitchenQueue() {
  const container = $('kitchenQueue');
  if (!container) return;
  const active = ALL_ORDERS.filter(o => ['accepted', 'preparing'].includes(o.status));

  if (!active.length) { container.innerHTML = '<p class="r-empty-msg">No active kitchen orders.</p>'; return; }

  // Sort by placement time ascending (oldest first)
  active.sort((a, b) => {
    const at = a.created_at || (a.created_date + 'T' + (a.created_time || '00:00'));
    const bt = b.created_at || (b.created_date + 'T' + (b.created_time || '00:00'));
    return new Date(at) - new Date(bt);
  });

  const now = Date.now();
  container.innerHTML = active.map(o => {
    const items = (o.items || []).map(it => `${it.qty || 1}× ${it.dish_name}`).join('<br/>');
    const prepTime = (o.items || []).reduce((s, it) => Math.max(s, it.prep_time || 15), 0);
    const cls = o.status === 'preparing' ? 'preparing' : '';

    // Calculate elapsed time
    let elapsedStr = '';
    try {
      const placed = new Date((o.created_at || (o.created_date + 'T' + (o.created_time || '00:00'))));
      const elapsed = Math.floor((now - placed.getTime()) / 60000);
      if (!isNaN(elapsed)) {
        const overdue = elapsed > prepTime;
        elapsedStr = `<span class="kc-elapsed ${overdue ? 'overdue' : ''}">${overdue ? '⚠️' : '⏱'} ${elapsed} min elapsed</span>`;
      }
    } catch { }

    return `<div class="kitchen-card ${cls}">
      <div class="kc-head">
        <span class="kc-id">#${o.order_id}</span>
        <span class="r-status s-${o.status}">${o.status}</span>
      </div>
      <div class="kc-items">${items}</div>
      <div class="kc-foot">
        <span class="kc-time">Placed: ${(o.created_time || (o.created_at || '').slice(11, 16))}</span>
        ${elapsedStr}
        <span class="kc-prep">Max: ~${prepTime} min</span>
        ${o.status === 'preparing' ?
        `<button class="r-act ra-ready" onclick="updateStatus(${o.order_id},'ready')">✅ Ready</button>` :
        `<button class="r-act ra-prep"  onclick="updateStatus(${o.order_id},'preparing')">▶ Start Prep</button>`}
      </div>
    </div>`;
  }).join('');
}

// ── MENU ─────────────────────────────────────────────────────────────
async function loadMenu() {
  const body = $('rMenuBody');
  if (!body) return;
  body.innerHTML = '<tr class="r-empty"><td colspan="7">Loading…</td></tr>';
  try {
    const url = RESTAURANT_ID ? `/api/menu?restaurant_id=${RESTAURANT_ID}` : '/api/menu';
    const d = await get(url);
    const items = d.items || d.menu || [];
    if (!items.length) { body.innerHTML = '<tr class="r-empty"><td colspan="7">No menu items found.</td></tr>'; return; }
    body.innerHTML = items.map(dish => {
      const catBadge = dish.category === 'veg'
        ? '<span style="color:var(--green);font-weight:700">🟢 Veg</span>'
        : '<span style="color:var(--red);font-weight:700">🔴 Non-Veg</span>';
      const avail = dish.availability !== false;
      return `<tr>
        <td style="font-weight:600">${dish.dish_name}</td>
        <td>${catBadge}</td>
        <td>₹${dish.price}</td>
        <td>${dish.prep_time || 15} min</td>
        <td>${dish.order_count || 0}</td>
        <td>
          <div class="avail-toggle" onclick="toggleAvail('${dish.dish_id}',${!avail})" role="switch" aria-checked="${avail}" tabindex="0">
            <div class="toggle-track ${avail ? 'on' : ''}">
              <div class="toggle-thumb"></div>
            </div>
            <span style="font-size:.75rem;color:var(--muted)">${avail ? 'Available' : 'Out of Stock'}</span>
          </div>
        </td>
        <td>
          <button class="r-act ra-reject" onclick="removeDish('${dish.dish_id}')">🗑️ Remove</button>
        </td>
      </tr>`;
    }).join('');
  } catch { if (body) body.innerHTML = '<tr class="r-empty"><td colspan="7">Failed to load menu.</td></tr>'; }
}

window.toggleAvail = async (dishId, newAvail) => {
  try {
    await post('/api/restaurant/menu/' + dishId + '/availability', { available: newAvail });
    showToast(newAvail ? '✅ Dish now available' : '⛔ Marked out of stock');
    loadMenu();
  } catch { showToast('⚠ Failed to update availability'); }
};
window.removeDish = async dishId => {
  if (!confirm('Remove this dish?')) return;
  try {
    await del('/api/restaurant/menu/' + dishId);
    showToast('🗑 Dish removed');
    loadMenu();
  } catch { showToast('⚠ Could not remove dish'); }
};

// ── OFFERS ────────────────────────────────────────────────────────────
async function loadOffers() {
  const grid = $('offersGrid');
  if (!grid) return;
  grid.innerHTML = 'Loading…';
  try {
    const d = await get('/api/offers');
    const offers = d.offers || [];
    grid.innerHTML = offers.map(o => `
      <div class="offer-card">
        <div class="offer-card-title">${o.title}</div>
        <div class="offer-card-disc">${o.discount_pct}% OFF</div>
        <div class="offer-card-desc">${o.description}</div>
        ${o.applicable_dish ? `<div style="font-size:.72rem;color:var(--accent2);margin-top:5px">📎 ${o.applicable_dish}</div>` : ''}
      </div>`).join('') || '<p style="color:var(--muted)">No active offers.</p>';
  } catch { grid.innerHTML = '<p style="color:var(--muted)">Failed to load offers.</p>'; }
}

// ── FORMS ─────────────────────────────────────────────────────────────
function setupForms() {
  // Dish form
  const addDishBtn = $('addDishBtn');
  const addDishForm = $('addDishForm');
  const saveDishBtn = $('saveDishBtn');
  const cancelDishBtn = $('cancelDishBtn');
  if (addDishBtn) addDishBtn.addEventListener('click', () => addDishForm?.classList.toggle('hidden'));
  if (cancelDishBtn) cancelDishBtn.addEventListener('click', () => addDishForm?.classList.add('hidden'));
  if (saveDishBtn) saveDishBtn.addEventListener('click', async () => {
    const name = $('fDishName')?.value.trim();
    const price = parseFloat($('fPrice')?.value);
    if (!name || !price) { showToast('Name and price are required'); return; }
    try {
      await post('/api/restaurant/menu', {
        dish_id: 'dish_' + Date.now(),
        dish_name: name,
        price: price,
        category: $('fCategory')?.value || 'veg',
        prep_time: parseInt($('fPrepTime')?.value) || 15,
        restaurant_id: $('fRestaurant')?.value || RESTAURANT_ID,
        description: $('fDesc')?.value || '',
        availability: true,
      });
      showToast('✅ Dish added successfully');
      addDishForm?.classList.add('hidden');
      ['fDishName', 'fPrice', 'fPrepTime', 'fDesc'].forEach(id => { const e = $(id); if (e) e.value = ''; });
      loadMenu();
    } catch { showToast('⚠ Failed to add dish'); }
  });

  // Offer form
  const addOfferBtn = $('addOfferBtn');
  const addOfferForm = $('addOfferForm');
  const saveOfferBtn = $('saveOfferBtn');
  const cancelOfferBtn = $('cancelOfferBtn');
  if (addOfferBtn) addOfferBtn.addEventListener('click', () => addOfferForm?.classList.toggle('hidden'));
  if (cancelOfferBtn) cancelOfferBtn.addEventListener('click', () => addOfferForm?.classList.add('hidden'));
  if (saveOfferBtn) saveOfferBtn.addEventListener('click', async () => {
    const title = $('oTitle')?.value.trim();
    if (!title) { showToast('Offer title is required'); return; }
    try {
      await post('/api/restaurant/offers', {
        offer_id: 'off_' + Date.now(),
        title: title,
        discount_pct: parseInt($('oDiscount')?.value) || 0,
        applicable_dish: $('oDish')?.value || '',
        description: $('oDesc')?.value || '',
        restaurant_id: $('oRest')?.value || RESTAURANT_ID,
      });
      showToast('✅ Offer saved');
      addOfferForm?.classList.add('hidden');
      loadOffers();
    } catch { showToast('⚠ Failed to save offer'); }
  });
}

// ── ANALYTICS ─────────────────────────────────────────────────────────
async function loadAnalytics() {
  try {
    const url = RESTAURANT_ID ? `/api/restaurant/analytics?restaurant_id=${RESTAURANT_ID}` : '/api/restaurant/analytics';
    const d = await get(url);

    // Stats
    const set = (id, v) => { const e = $(id); if (e) e.textContent = v; };
    set('aToday', d.orders_today || 0);
    set('aTotal', d.orders_total || 0);
    set('aPeak', d.peak_hour ? d.peak_hour + ':00' : '—');
    set('aTopDish', d.top_dish?.name || '—');

    // Donut chart (Veg vs Non-Veg)
    const vegPct = d.veg_pct || 50;
    const nonvegPct = d.nonveg_pct || 50;
    const donut = $('donutChart');
    if (donut) donut.style.background = `conic-gradient(var(--green) 0% ${vegPct}%, var(--red) ${vegPct}% 100%)`;
    const donutLegend = $('donutLegend');
    if (donutLegend) donutLegend.innerHTML = `
      <div class="dl-item"><div class="dl-dot" style="background:var(--green)"></div>🟢 Veg ${vegPct}%</div>
      <div class="dl-item"><div class="dl-dot" style="background:var(--red)"></div>🔴 Non-Veg ${nonvegPct}%</div>`;

    // Bar chart
    const topDishes = d.top_dishes || [];
    const maxCnt = Math.max(...topDishes.map(td => td.count), 1);
    const bar = $('topDishesBar');
    if (bar) {
      bar.innerHTML = topDishes.slice(0, 8).map(td => `
        <div class="bar-item">
          <span class="bar-name">${td.name || td.dish_name}</span>
          <div class="bar-track"><div class="bar-fill" style="width:${Math.round(td.count / maxCnt * 100)}%"></div></div>
          <span class="bar-cnt">${td.count}</span>
        </div>`).join('') || '<p style="color:var(--muted)">No data yet.</p>';
    }
  } catch { showToast('⚠ Analytics load failed'); }
}

// ── Notifications ────────────────────────────────────────────────────
function requestNotificationPermission() {
  if (typeof Notification !== 'undefined' && Notification.permission === 'default') {
    Notification.requestPermission().catch(() => { });
  }
}
function notifyNewOrder(count) {
  // Web Audio beep — no external file needed
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.connect(gain); gain.connect(ctx.destination);
    osc.type = 'sine'; osc.frequency.setValueAtTime(880, ctx.currentTime);
    gain.gain.setValueAtTime(0.35, ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.6);
    osc.start(ctx.currentTime); osc.stop(ctx.currentTime + 0.6);
    setTimeout(() => ctx.close(), 700);
  } catch { }

  if (typeof Notification !== 'undefined' && Notification.permission === 'granted') {
    new Notification('🔔 Speak2Order – New Order!', {
      body: `${count} pending order(s) need attention.`,
      icon: '/favicon.ico',
    });
  }
  showToast(`🔔 ${count} new pending order(s)!`);
}

// ── Toast ─────────────────────────────────────────────────────────────
let _tt;
function showToast(msg) {
  const el = $('rToast');
  if (!el) return;
  el.textContent = msg; el.classList.add('show');
  clearTimeout(_tt); _tt = setTimeout(() => el.classList.remove('show'), 3500);
}

// ── HTTP helpers ───────────────────────────────────────────────────────
async function get(path) {
  const r = await fetch(API + path);
  if (!r.ok) throw new Error('HTTP ' + r.status);
  return r.json();
}
async function post(path, body) {
  const r = await fetch(API + path, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error('HTTP ' + r.status);
  return r.json();
}
async function del(path) {
  const r = await fetch(API + path, { method: 'DELETE' });
  if (!r.ok) throw new Error('HTTP ' + r.status);
  return r.json();
}

const cap = s => s ? s.charAt(0).toUpperCase() + s.slice(1) : s;
