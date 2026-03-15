/* Speak2Order v4 – app.js
   Optimized Voice Engine v4:
   - Live interim transcript preview in textbox
   - Visual status badge: Listening → Captured → Error
   - en-IN locale (better Indian-accent recognition)
   - maxAlternatives=3 with best-confidence selection
   - Auto-retry once on no-speech
   - 300ms debounce before auto-submit
   - Re-creates SpeechRecognition each tap (Chrome abort fix)
   - Double-tap mic to stop
   - LIVE language update: voice locale changes immediately with selector

   Cart persistence · Session timeout (10 min)
   Hindi/Telugu/Kannada voice + text support
   Remove buttons directly on cart items
*/

'use strict';

const API = '';
const SESSION_TIMEOUT_MS  = 10 * 60 * 1000;
const SESSION_WARNING_MS  = 9  * 60 * 1000;

// ── Session ────────────────────────────────────────────────────────
function getSession() {
  try { return JSON.parse(localStorage.getItem('s2o_session') || '{}'); }
  catch { return {}; }
}
const SESSION = getSession();
const STATE = {
  sessionId:      SESSION.session_id || 'sess_' + Math.random().toString(36).slice(2,10),
  userId:         SESSION.user_id    || 'u_' + Math.random().toString(36).slice(2,8),
  userName:       SESSION.name       || 'Guest',
  language:       SESSION.language   || 'en',
  preference:     'any',
  restaurant:     '',
  isListening:    false,
  recognition:    null,
  _startListening:null,
  ttsEnabled:     true,
  theme:          localStorage.getItem('s2o_theme') || 'dark',
  accessMode:     localStorage.getItem('s2o_access') === 'true',
  allOrders:      [],
  pendingPreview: null,
  cart:           { items: [], totalPrice: 0, count: 0 },
  sessionTimer:   null,
  warningShown:   false,
};

// ── DOM refs ───────────────────────────────────────────────────────
const $  = id => document.getElementById(id);
const msgs           = $('chatMessages');
const voiceBtn       = $('voiceBtn');
const voiceIcon      = $('voiceIcon');
const voiceStatus    = $('voiceStatus');
const cmdInput       = $('cmdInput');
const sendBtn        = $('sendBtn');
const langSel        = $('languageSelect');
const prefSel        = $('prefSelect');
const restSel        = $('restaurantSelect');
const dbBadge        = $('dbBadge');
const refreshBtn     = $('refreshBtn');
const cartPanel      = $('cartPanel');
const cartItems      = $('cartItems');
const cartTotal      = $('cartTotal');
const cartMeta       = $('cartMeta');
const cartBadgeMain  = $('cartBadgeMain');
const cartDot        = $('cartDot');
const confirmBtn     = $('confirmBtn');
const editBtn        = $('editBtn');
const discardBtn     = $('discardBtn');
const previewCard    = $('previewCard');
const previewItems   = $('previewItems');
const previewTotal   = $('previewTotal');
const previewMeta    = $('previewMeta');
const ordersBody     = $('ordersBody');
const contentOverlay = $('contentOverlay');
const ttsBtn         = $('ttsBtn');
const themeBtn       = $('themeBtn');
const accessBtn      = $('accessBtn');
const userGreeting   = $('userGreeting');
const toast          = $('toast');
const expiryModal    = $('expiryModal');
const cartTimer      = $('cartTimer');
const timerLabel     = $('timerLabel');

// ── Init ───────────────────────────────────────────────────────────
(async () => {
  applyTheme(STATE.theme);
  applyAccessMode(STATE.accessMode);
  updateTtsBtn();
  if (userGreeting) userGreeting.textContent = '\uD83D\uDC64 ' + STATE.userName;
  if (langSel) langSel.value = STATE.language;

  setupVoice();
  setupEvents();
  await checkHealth();
  await loadRestaurants();
  await Promise.all([refreshOrders(), loadSidebar()]);
  await loadCartFromServer();

  // Auto-refresh every 30s
  setInterval(async () => { await refreshOrders(); }, 30000);
})();

// ── Theme ──────────────────────────────────────────────────────────
function applyTheme(t) {
  document.documentElement.setAttribute('data-theme', t);
  STATE.theme = t;
  localStorage.setItem('s2o_theme', t);
  if (themeBtn) themeBtn.textContent = t === 'dark' ? '\u2600\uFE0F' : '\uD83C\uDF19';
}
function toggleTheme() { applyTheme(STATE.theme === 'dark' ? 'light' : 'dark'); }

// ── Accessibility ──────────────────────────────────────────────────
function applyAccessMode(on) {
  STATE.accessMode = on;
  document.documentElement.classList.toggle('large-mode', on);
  localStorage.setItem('s2o_access', on);
  if (accessBtn) accessBtn.style.opacity = on ? '1' : '0.6';
}
function toggleAccessMode() { applyAccessMode(!STATE.accessMode); showToast(STATE.accessMode ? '\u267F Large mode ON' : '\u267F Large mode OFF'); }

// ── TTS ─────────────────────────────────────────────────────────────
function speak(text) {
  if (!STATE.ttsEnabled || !window.speechSynthesis) return;
  window.speechSynthesis.cancel();
  const plain = text.replace(/<[^>]*>/g,'').replace(/[\u{1F300}-\u{1F9FF}]/gu,'');
  const u = new SpeechSynthesisUtterance(plain.slice(0, 200));
  const langMap = { en: 'en-IN', hi: 'hi-IN', te: 'te-IN', kn: 'kn-IN' };
  u.lang  = langMap[STATE.language] || 'en-IN';
  u.rate  = 0.95;
  window.speechSynthesis.speak(u);
}
function toggleTts() {
  STATE.ttsEnabled = !STATE.ttsEnabled;
  updateTtsBtn();
  showToast(STATE.ttsEnabled ? '\uD83D\uDD0A Voice replies ON' : '\uD83D\uDD07 Voice replies OFF');
}
function updateTtsBtn() { if (ttsBtn) ttsBtn.textContent = STATE.ttsEnabled ? '\uD83D\uDD0A' : '\uD83D\uDD07'; }

// ── Health ──────────────────────────────────────────────────────────
let _healthOk = false;
async function checkHealth() {
  try {
    const d = await get('/api/health');
    _healthOk = true;
    if (dbBadge) {
      dbBadge.textContent = '\u2705 ' + (d.db_backend || 'Connected');
      dbBadge.className   = 'db-badge ok';
      dbBadge.title       = 'Server running \u2013 ' + (d.system || 'Speak2Order');
    }
    // Remove any offline banner
    const offlineBanner = document.getElementById('offlineBanner');
    if (offlineBanner) offlineBanner.remove();
  } catch {
    _healthOk = false;
    if (dbBadge) {
      dbBadge.textContent = '\u26A0\uFE0F Offline';
      dbBadge.className   = 'db-badge error';
      dbBadge.title       = 'Cannot reach server \u2013 run: python app.py';
    }
    showOfflineBanner();
  }
}

function showOfflineBanner() {
  if (document.getElementById('offlineBanner')) return;
  const banner = document.createElement('div');
  banner.id = 'offlineBanner';
  banner.className = 'offline-banner';
  banner.innerHTML = `
    <span>\u26A0\uFE0F Cannot reach the server. Make sure Flask is running on port 5000.</span>
    <button onclick="retryConnection()" class="retry-btn">\uD83D\uDD04 Retry</button>
  `;
  document.body.prepend(banner);
}

async function retryConnection() {
  const banner = document.getElementById('offlineBanner');
  if (banner) {
    banner.innerHTML = '<span>\uD83D\uDD04 Reconnecting\u2026</span>';
  }
  await checkHealth();
  if (_healthOk) showToast('\u2705 Connected to server!');
}


// ── Restaurants ─────────────────────────────────────────────────────
async function loadRestaurants() {
  try {
    const d = await get('/api/restaurants');
    if (restSel) {
      restSel.innerHTML = '<option value="">\uD83C\uDF7D\uFE0F All Restaurants</option>';
      (d.restaurants || []).forEach(r => {
        const opt = document.createElement('option');
        opt.value = r.restaurant_id;
        opt.textContent = r.name;
        restSel.appendChild(opt);
      });
    }
    const list = $('restaurantList');
    if (list && d.restaurants) {
      const EMOJI = { r001:'\uD83C\uDF36\uFE0F', r002:'\uD83C\uDF7D\uFE0F', r003:'\uD83C\uDF3F' };
      list.innerHTML = d.restaurants.map(r => `
        <div class="rest-item" onclick="setRestaurant('${r.restaurant_id}')" role="button" tabindex="0" aria-label="Select ${r.name}">
          <span class="rest-emoji">${EMOJI[r.restaurant_id]||'\uD83C\uDF74'}</span>
          <div class="rest-info">
            <div class="rest-name">${r.name}</div>
            <div class="rest-cuisine">${r.cuisine || ''}</div>
          </div>
          <span class="rest-rating">\u2B50 ${r.rating || '4.0'}</span>
        </div>`).join('');
    }
  } catch { console.warn('loadRestaurants failed'); }
}
window.setRestaurant = rid => {
  STATE.restaurant = rid;
  if (restSel) restSel.value = rid;
  showToast('Restaurant selected');
};

// ── Load Cart from Server (on page init) ────────────────────────────
async function loadCartFromServer() {
  try {
    const d = await get(`/api/cart/${STATE.sessionId}`);
    if (d.success && d.preview) {
      syncCartFromPreview(d.preview);
    }
  } catch { /* no cart to restore */ }
}

// ── Session Timeout Timer ───────────────────────────────────────────
function resetSessionTimer() {
  clearTimeout(STATE.sessionTimer);
  STATE.warningShown = false;

  if (!STATE.cart.count) {
    if (cartTimer) cartTimer.style.display = 'none';
    return;
  }

  if (cartTimer) cartTimer.style.display = 'flex';

  let remaining = SESSION_TIMEOUT_MS;
  const tick = () => {
    remaining -= 1000;
    const mins = Math.floor(remaining / 60000);
    const secs = Math.floor((remaining % 60000) / 1000);
    if (timerLabel) timerLabel.textContent = `Session: ${mins}:${secs.toString().padStart(2,'0')}`;
    if (remaining <= 0) {
      STATE.cart = { items: [], totalPrice: 0, count: 0 };
      renderCartPanel();
      if (expiryModal) expiryModal.style.display = 'flex';
      if (cartTimer) cartTimer.style.display = 'none';
      return;
    }
    if (remaining <= (SESSION_TIMEOUT_MS - SESSION_WARNING_MS) && !STATE.warningShown) {
      STATE.warningShown = true;
      showToast('\u26A0\uFE0F Cart expiring in 1 minute of inactivity!');
    }
    STATE.sessionTimer = setTimeout(tick, 1000);
  };
  STATE.sessionTimer = setTimeout(tick, 1000);
}

// ══════════════════════════════════════════════════════════════════════
//  VOICE ENGINE v3 – Optimized
//  Features:
//   • Live interim transcript in textbox while speaking
//   • Visual status badge: Listening | Captured | Retrying | Error
//   • en-IN locale for better Indian-accent recognition
//   • maxAlternatives=3 + picks highest-confidence result
//   • Auto-retry once on no-speech
//   • 300ms debounce so user can see transcript before submit
//   • Re-creates SpeechRecognition each tap (Chrome abort bug fix)
//   • Double-tap mic to stop
// ══════════════════════════════════════════════════════════════════════

const LANG_MAP = { en: 'en-IN', hi: 'hi-IN', te: 'te-IN', kn: 'kn-IN' };

const VOICE_STATES = {
  idle:         { icon: '\uD83C\uDF99\uFE0F', label: 'Tap to speak',                     cls: ''          },
  listening:    { icon: '\uD83D\uDD34',        label: 'Listening\u2026 speak now',          cls: 'listening'  },
  captured:     { icon: '\u2705',              label: 'Got it! Sending\u2026',               cls: 'captured'   },
  retrying:     { icon: '\uD83D\uDD04',        label: 'Trying again\u2026',                  cls: 'listening'  },
  noSpeech:     { icon: '\uD83D\uDE36',        label: 'Nothing heard \u2014 try again',      cls: ''           },
  denied:       { icon: '\uD83D\uDEA7',        label: 'Mic access denied',               cls: 'error'     },
  error:        { icon: '\u26A0\uFE0F',        label: 'Voice error',                     cls: 'error'     },
  notSupported: { icon: '\uD83D\uDEA7',        label: 'Use Chrome or Edge for voice',    cls: 'error'     },
};

// Update mic button appearance + status label
function setVoiceStatus(state, transcript) {
  const cfg = VOICE_STATES[state] || VOICE_STATES.idle;
  if (voiceIcon)   voiceIcon.textContent   = cfg.icon;
  if (voiceStatus) voiceStatus.textContent = transcript
    ? '\u2705 "' + transcript.slice(0, 45) + (transcript.length > 45 ? '\u2026' : '') + '"'
    : cfg.label;
  if (voiceBtn) voiceBtn.className = 'voice-btn' + (cfg.cls ? ' ' + cfg.cls : '');
  STATE.isListening = (state === 'listening' || state === 'retrying');
}

function stopListening() {
  setVoiceStatus('idle');
  if (cmdInput) {
    cmdInput.placeholder = 'Type your order or tap mic to speak\u2026';
    cmdInput.classList.remove('voice-active', 'voice-pulse');
  }
}

function setupVoice() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    setVoiceStatus('notSupported');
    if (voiceBtn) { voiceBtn.disabled = true; voiceBtn.title = 'Use Chrome or Edge for voice'; }
    return;
  }

  let _retries = 0, _submitTimer = null;

  function makeRec() {
    const rec = new SR();
    rec.continuous      = false;   // one-shot = fastest startup, low battery
    rec.interimResults  = true;    // live preview while speaking
    rec.maxAlternatives = 3;       // allow picking best-confidence result
    STATE.recognition   = rec;

    // ── Mic opened ─────────────────────────────────────────────────
    rec.onstart = () => {
      STATE.isListening = true;
      setVoiceStatus('listening');
      if (cmdInput) {
        cmdInput.value       = '';
        cmdInput.placeholder = '📢 Listening… speak in Hindi, Telugu, Kannada or English';
        cmdInput.classList.add('voice-active');
      }
    };

    // ── Live result (interim + final) ──────────────────────────────
    rec.onresult = e => {
      let interim = '', finalStr = '';
      for (let i = e.resultIndex; i < e.results.length; i++) {
        // Pick highest-confidence alternative (not always index 0)
        const alts = Array.from({ length: e.results[i].length }, (_, j) => e.results[i][j]);
        const best = alts.reduce((a, b) => b.confidence > a.confidence ? b : a);
        if (e.results[i].isFinal) finalStr += best.transcript;
        else                       interim  += best.transcript;
      }
      // Show live transcript in textbox (user sees exactly what was heard)
      const preview = finalStr || interim;
      if (cmdInput) {
        cmdInput.value = preview;
        // Pulse border animation to show voice activity
        cmdInput.classList.remove('voice-pulse');
        void cmdInput.offsetWidth;   // force reflow to restart animation
        cmdInput.classList.add('voice-pulse');
      }
      // Update badge once final result received
      if (finalStr) setVoiceStatus('captured', finalStr);
    };

    // ── Recognition ended after silence ────────────────────────────
    rec.onend = () => {
      const captured = (cmdInput ? cmdInput.value : '').trim();
      stopListening();
      if (captured) {
        // 300ms debounce: user sees transcript before auto-submit
        clearTimeout(_submitTimer);
        _submitTimer = setTimeout(() => submitCommand(captured), 300);
      }
    };

    // ── Errors ─────────────────────────────────────────────────────
    rec.onerror = e => {
      stopListening();
      switch (e.error) {
        case 'no-speech':
          if (_retries < 1) {
            _retries++;
            setVoiceStatus('retrying');
            setTimeout(startListening, 400);  // auto-retry once
          } else {
            _retries = 0;
            setVoiceStatus('noSpeech');
            addBotMsg('\uD83C\uDF99\uFE0F I didn\'t catch anything. Please speak again or type below.');
          }
          break;
        case 'not-allowed':
          setVoiceStatus('denied');
          addBotMsg('\u26A0\uFE0F Microphone access denied. Allow mic in browser settings, then refresh.');
          break;
        case 'network':
          setVoiceStatus('error');
          showToast('Voice: network error. Check your connection.');
          break;
        default:
          setVoiceStatus('error');
          showToast('Voice error: ' + e.error);
      }
    };
  }

  // Start a fresh recognition session (new object every time)
  function startListening() {
    makeRec();
    STATE.recognition.lang = LANG_MAP[STATE.language] || 'en-IN';
    _retries = 0;
    try {
      STATE.recognition.start();
    } catch (err) {
      if (err.name === 'AbortError' || err.name === 'InvalidStateError') {
        setTimeout(startListening, 600);
      } else {
        setTimeout(startListening, 500);
      }
    }
  }

  STATE._startListening = startListening;
  makeRec(); // build first instance so STATE.recognition is set immediately
}

// ── Events ──────────────────────────────────────────────────────────
function setupEvents() {
  if (voiceBtn) voiceBtn.addEventListener('click', () => {
    if (!STATE.recognition && !STATE._startListening) {
      showToast('Use Chrome or Edge for voice input.');
      return;
    }
    if (STATE.isListening) {
      // Double-tap = stop immediately
      try { STATE.recognition.stop(); } catch {}
      stopListening();
      return;
    }
    if (cmdInput) cmdInput.value = '';
    if (STATE._startListening) STATE._startListening();
  });

  if (sendBtn) sendBtn.addEventListener('click', () => {
    const t = cmdInput ? cmdInput.value.trim() : '';
    if (t) submitCommand(t);
  });
  if (cmdInput) cmdInput.addEventListener('keydown', e => {
    if (e.key === 'Enter') { const t = cmdInput.value.trim(); if (t) submitCommand(t); }
  });

  document.querySelectorAll('.chip').forEach(c =>
    c.addEventListener('click', () => submitCommand(c.dataset.cmd))
  );

  if (langSel) langSel.addEventListener('change', () => {
    STATE.language = langSel.value;
    // LIVE update: immediately apply new language to voice recognition
    if (STATE.recognition) {
      STATE.recognition.lang = LANG_MAP[STATE.language] || 'en-IN';
    }
    // Update TTS language too (next speak() call will use updated STATE.language)
    const langNames = { en: 'English', hi: 'Hindi', te: 'Telugu', kn: 'Kannada' };
    showToast('\uD83C\uDF10 Language: ' + (langNames[STATE.language] || STATE.language) +
              ' \u2013 Voice recognition updated!');
  });

  if (prefSel) prefSel.addEventListener('change', () => { STATE.preference = prefSel.value; });
  if (restSel) restSel.addEventListener('change', () => { STATE.restaurant = restSel.value; });

  if (refreshBtn) refreshBtn.addEventListener('click', async () => {
    const icon = $('refreshIcon');
    if (icon) icon.style.animation = 'spin .6s linear infinite';
    await refreshOrders();
    if (icon) icon.style.animation = '';
  });

  if (confirmBtn) confirmBtn.addEventListener('click', () => submitCommand('confirm'));
  if (editBtn) editBtn.addEventListener('click', () => {
    const msg = "\u270F\uFE0F What would you like to change? Try: **'add chicken curry'**, **'remove biryani'**, **'change quantity to 3'**, or **'replace paneer with veg fried rice'**.";
    addBotMsg(msg);
    speak("What would you like to change in your order?");
  });
  if (discardBtn) discardBtn.addEventListener('click', () => submitCommand('cancel'));

  const closeContent = $('closeContent');
  if (closeContent) closeContent.addEventListener('click', () => {
    if (contentOverlay) contentOverlay.style.display = 'none';
  });
  if (contentOverlay) contentOverlay.addEventListener('click', e => {
    if (e.target === contentOverlay) contentOverlay.style.display = 'none';
  });

  if (expiryModal) expiryModal.addEventListener('click', e => {
    if (e.target === expiryModal) expiryModal.style.display = 'none';
  });
  const expiryClose = $('expiryClose');
  if (expiryClose) expiryClose.addEventListener('click', () => {
    if (expiryModal) expiryModal.style.display = 'none';
  });

  if (ttsBtn)    ttsBtn.addEventListener('click', toggleTts);
  if (themeBtn)  themeBtn.addEventListener('click', toggleTheme);
  if (accessBtn) accessBtn.addEventListener('click', toggleAccessMode);

  const logoutBtn = $('logoutBtn');
  if (logoutBtn) logoutBtn.addEventListener('click', () => {
    localStorage.removeItem('s2o_session');
    window.location.href = '/login';
  });

  // Mobile bottom nav
  const bnavChat   = $('bnavChat');
  const bnavCart   = $('bnavCart');
  const bnavOrders = $('bnavOrders');
  const bnavMenu   = $('bnavMenu');
  const bnavOffers = $('bnavOffers');

  if (bnavChat) bnavChat.addEventListener('click', () => {
    setActiveBottomNav('bnavChat');
    document.querySelector('.chat-panel')?.scrollIntoView({behavior:'smooth'});
  });
  if (bnavCart) bnavCart.addEventListener('click', () => {
    setActiveBottomNav('bnavCart');
    if (cartPanel && cartPanel.style.display !== 'none') {
      cartPanel.scrollIntoView({behavior:'smooth'});
    } else {
      submitCommand('Show my cart');
    }
  });
  if (bnavOrders) bnavOrders.addEventListener('click', () => {
    setActiveBottomNav('bnavOrders');
    document.querySelector('.dash-card')?.scrollIntoView({behavior:'smooth'});
  });
  if (bnavMenu)   bnavMenu.addEventListener('click', () => submitCommand('Show menu'));
  if (bnavOffers) bnavOffers.addEventListener('click', () => submitCommand('Show offers'));
}

function setActiveBottomNav(id) {
  document.querySelectorAll('.bnav-btn').forEach(b => b.classList.remove('active'));
  const el = $(id);
  if (el) el.classList.add('active');
}

// ── Submit command ───────────────────────────────────────────────────
async function submitCommand(text) {
  addUserMsg(text);
  if (cmdInput) cmdInput.value = '';
  const typingId = addTyping();
  resetSessionTimer();

  try {
    const res = await post('/api/command', {
      text,
      session_id: STATE.sessionId,
      user_id:    STATE.userId,
      language:   STATE.language,
      preference: STATE.preference,
    });
    removeTyping(typingId);
    handleResponse(res, text);
    await refreshOrders();
  } catch (err) {
    removeTyping(typingId);
    const isNetworkErr = err.message && (err.message.includes('Failed to fetch') || err.message.includes('NetworkError'));
    const msg = isNetworkErr
      ? '⚠️ Cannot reach the server. Make sure Flask is running on port 5000.'
      : `⚠️ Server error: ${err.message || 'unknown error'}. Please try again.`;
    addBotMsg(msg);
    speak("Sorry, I couldn't connect to the server. Please try again.");
  }
}

// ── Handle API response ──────────────────────────────────────────────
function handleResponse(res, text) {
  const msg = res.response || '';

  if (res.intent === 'UNKNOWN' || !res.success) {
    const fallback = msg || "\uD83E\uDD14 I didn't understand that. Would you like to see the menu?";
    addBotMsg(fallback);
    speak("I didn't understand that. Would you like to see the menu?");
    appendSuggestions('UNKNOWN', false);
    return;
  }

  if (msg) { addBotMsg(msg); speak(msg); }

  if (res.preview) {
    syncCartFromPreview(res.preview);
  } else if (!res.pending) {
    STATE.cart = { items: [], totalPrice: 0, count: 0 };
    renderCartPanel();
  }

  updateCartBadge(res.cart_count || 0);

  if (res.data) {
    const d = res.data;
    if (d.type === 'menu')            renderMenuOverlay(d.items, d.category);
    if (d.type === 'recommendations') renderMenuOverlay(d.items, null, '\u2728 Recommended for You');
    if (d.type === 'top_picks')       renderMenuOverlay(d.items, null, '\uD83D\uDD25 Today\'s Top Picks');
    if (d.type === 'offers')          renderOffersOverlay(d.items);
  }

  if (res.orders && Array.isArray(res.orders) && res.orders.length)
    renderOrderHistory(res.orders);

  if (res.order && res.intent !== 'CREATE_ORDER')
    updateLiveStatus(res.order);

  appendSuggestions(res.intent, res.success);
}

// ── Sync cart from server preview ────────────────────────────────────
function syncCartFromPreview(preview) {
  if (!preview) return;
  const items = preview.items || [];
  STATE.pendingPreview = preview;
  STATE.cart = {
    items:      items,
    totalPrice: preview.total_price || 0,
    count:      items.reduce((s, it) => s + (it.qty || 1), 0),
  };
  renderCartPanel();
  renderPreview(preview);
  resetSessionTimer();
}

// ── Cart Panel ─────────────────────────────────────────────────────
function renderCartPanel() {
  if (!cartPanel) return;
  const items = STATE.cart.items;

  if (!items || items.length === 0) {
    cartPanel.style.display = 'none';
    if (previewCard) previewCard.style.display = 'none';
    updateCartBadge(0);
    if (cartTimer) cartTimer.style.display = 'none';
    return;
  }

  cartPanel.style.display = 'block';
  updateCartBadge(STATE.cart.count);

  if (cartItems) {
    cartItems.innerHTML = items.map((it, idx) => {
      const catBadge = it.category === 'veg'
        ? '<span class="cat-badge veg">\uD83D\uDFE2</span>'
        : '<span class="cat-badge nonveg">\uD83D\uDD34</span>';
      const avail = it.availability !== false
        ? ''
        : '<span class="cart-unavail">Out of stock</span>';
      return `<div class="cart-item" id="ci-${idx}">
        <div class="ci-left">
          ${catBadge}
          <div class="ci-info">
            <div class="ci-name">${cap(it.dish_name)}</div>
            ${avail}
          </div>
        </div>
        <div class="ci-right">
          <div class="ci-qty-ctrl">
            <button class="qty-btn" onclick="adjustQty(${idx},-1)" aria-label="Decrease">\u2212</button>
            <span class="qty-val" id="cqty-${idx}">${it.qty}</span>
            <button class="qty-btn" onclick="adjustQty(${idx},+1)" aria-label="Increase">+</button>
          </div>
          <div class="ci-price">\u20B9${(it.price * it.qty).toFixed(0)}</div>
          <button class="ci-remove" onclick="removeCartItem('${it.dish_name.replace(/'/g, "\\'")}')"
                  aria-label="Remove ${cap(it.dish_name)} from cart" title="Remove">\u00D7</button>
        </div>
      </div>`;
    }).join('');
  }

  if (cartTotal) cartTotal.innerHTML = `Total: <span>\u20B9${STATE.cart.totalPrice}</span>`;
  if (cartMeta)  cartMeta.textContent = `${STATE.cart.count} item(s) \u00B7 Est. ${STATE.pendingPreview?.prep_time_est || '\u2014'} mins`;
}

function updateCartBadge(count) {
  if (cartBadgeMain) cartBadgeMain.textContent = `${count} item${count !== 1 ? 's' : ''}`;
  if (cartDot) cartDot.style.display = count > 0 ? 'block' : 'none';
}

// ── Suggestions ──────────────────────────────────────────────────────
function appendSuggestions(intent, success) {
  const map = {
    'UNKNOWN':       ['Show menu', 'Recommend something', 'Show veg dishes', 'Show offers'],
    'VIEW_MENU':     ['Order 2 chicken biryani', 'Recommend something', 'Show offers'],
    'VIEW_CART':     ['Confirm', 'Add chicken curry', 'Remove biryani', 'Cancel'],
    'RECOMMEND':     ['Order 2 biryanis', 'Show menu', 'Show veg dishes'],
    'VIEW_OFFERS':   ['Show menu', 'Today\'s top picks', 'Recommend something'],
    'ORDER_HISTORY': ['Repeat my last order', 'Show menu'],
    'CANCEL_ORDER':  ['Show menu', 'Recommend something', 'Show offers'],
    'CONFIRM_ORDER': ['Track my order', 'Show menu', 'Repeat my last order'],
    'TRACK_ORDER':   ['Show my order history', 'Show menu'],
  };
  const chips = map[intent];
  if (!chips) return;
  const row = document.createElement('div');
  row.className = 'chips-wrap'; row.style.cssText = 'margin-top:10px;gap:7px;display:flex;flex-wrap:wrap';
  chips.forEach(c => {
    const btn = document.createElement('button');
    btn.className = 'chip'; btn.textContent = c;
    btn.onclick = () => submitCommand(c);
    row.appendChild(btn);
  });
  const last = msgs.lastElementChild;
  if (last) { last.querySelector('.msg-bubble')?.appendChild(row); }
  msgs.scrollTop = msgs.scrollHeight;
}

// ── Preview (compact summary below cart panel) ────────────────────────
function renderPreview(preview) {
  if (!previewCard) return;
  STATE.pendingPreview = preview;
  previewCard.style.display = 'block';
  const items = preview.items || [];

  if (previewItems) {
    previewItems.innerHTML = items.map((it, idx) => {
      const catBadge = it.category === 'veg'
        ? '<span class="cat-badge veg">\uD83D\uDFE2 Veg</span>'
        : '<span class="cat-badge nonveg">\uD83D\uDD34 Non-Veg</span>';
      const availBadge = it.availability !== false
        ? '<span class="pi-avail avail-yes">\u2713 Available</span>'
        : '<span class="pi-avail avail-no">\u2717 Out of stock</span>';
      return `<div class="preview-item" id="pi-${idx}">
        <div class="pi-cat">${catBadge}</div>
        <div class="pi-name">${cap(it.dish_name)}</div>
        ${availBadge}
        <div class="pi-qty-ctrl">
          <button class="qty-btn" onclick="adjustQty(${idx},-1)" aria-label="Decrease quantity">\u2212</button>
          <span class="qty-val" id="qty-${idx}">${it.qty}</span>
          <button class="qty-btn" onclick="adjustQty(${idx},+1)" aria-label="Increase quantity">+</button>
        </div>
        <div class="pi-price">\u20B9${(it.price * it.qty).toFixed(0)}</div>
      </div>`;
    }).join('');
  }

  if (previewTotal) previewTotal.innerHTML = `Total: <span>\u20B9${preview.total_price}</span>`;
  if (previewMeta)  previewMeta.textContent = `\u23F1 Est. ${preview.prep_time_est} mins \u00B7 Confirm to place your order`;
}

// ── Remove cart item directly ─────────────────────────────────────────
window.removeCartItem = async (dishName) => {
  addUserMsg(`Remove ${dishName}`);
  const typingId = addTyping();
  try {
    const res = await post('/api/command', {
      text: `remove ${dishName} from my order`,
      session_id: STATE.sessionId,
      user_id:    STATE.userId,
      language:   STATE.language,
      preference: STATE.preference,
    });
    removeTyping(typingId);
    handleResponse(res, `remove ${dishName}`);
  } catch {
    removeTyping(typingId);
    showToast('\u26A0\uFE0F Could not remove item. Try typing: remove ' + dishName);
  }
};

// ── Qty adjust ────────────────────────────────────────────────────────
window.adjustQty = async (idx, delta) => {
  if (!STATE.pendingPreview) return;
  const items = STATE.pendingPreview.items;
  if (!items || !items[idx]) return;
  const newQty    = Math.max(1, (items[idx].qty || 1) + delta);
  const dishName  = items[idx].dish_name;

  items[idx].qty  = newQty;
  STATE.cart.items = items;
  STATE.cart.totalPrice = items.reduce((s, it) => s + it.price * it.qty, 0);
  STATE.cart.count      = items.reduce((s, it) => s + it.qty, 0);
  STATE.pendingPreview.total_price = STATE.cart.totalPrice;

  const qtyEl  = $(`qty-${idx}`);
  const cqtyEl = $(`cqty-${idx}`);
  if (qtyEl)  qtyEl.textContent  = newQty;
  if (cqtyEl) cqtyEl.textContent = newQty;

  if (previewTotal) previewTotal.innerHTML = `Total: <span>\u20B9${STATE.cart.totalPrice}</span>`;
  if (cartTotal)    cartTotal.innerHTML    = `Total: <span>\u20B9${STATE.cart.totalPrice}</span>`;
  updateCartBadge(STATE.cart.count);

  try {
    await post('/api/command', {
      text: `change ${dishName} quantity to ${newQty}`,
      session_id: STATE.sessionId, user_id: STATE.userId,
      language: STATE.language, preference: STATE.preference,
    });
  } catch { /* silent – optimistic update already applied */ }
};

// ── Orders dashboard ──────────────────────────────────────────────────
async function refreshOrders() {
  try {
    const d = await get('/api/orders?user_id=' + STATE.userId);
    STATE.allOrders = d.orders || [];
    if (!STATE.allOrders.length) {
      const all = await get('/api/orders');
      STATE.allOrders = (all.orders || []).filter(o => !o.user_id || o.user_id === STATE.userId);
    }
    renderOrdersTable(STATE.allOrders);
    renderStats(STATE.allOrders);
  } catch { console.warn('refreshOrders failed'); }
}

function renderStats(orders) {
  const active = orders.filter(o => ['created','pending','accepted','preparing','ready'].includes(o.status)).length;
  if ($('sTotal'))  $('sTotal').textContent  = orders.length;
  if ($('sActive')) $('sActive').textContent = active;
  if ($('sMod'))    $('sMod').textContent    = orders.filter(o => o.status === 'modified').length;
  if ($('sCan'))    $('sCan').textContent    = orders.filter(o => ['cancelled','rejected'].includes(o.status)).length;
}

function renderOrdersTable(orders) {
  if (!ordersBody) return;
  if (!orders.length) {
    ordersBody.innerHTML = '<tr class="empty-row"><td colspan="6">No orders yet. Place your first order!</td></tr>';
    return;
  }
  ordersBody.innerHTML = orders.map(o => {
    const items = (o.items||[]).map(it => `${it.qty||1}\u00D7 ${cap(it.dish_name||it.dish||'')}`).join(', ');
    const date  = o.created_date || (o.created_at||'').slice(0,10);
    const time  = o.created_time || (o.created_at||'').slice(11,19);
    return `<tr>
      <td><span class="oid">#${o.order_id}</span></td>
      <td style="font-size:.8rem;max-width:170px">${items}</td>
      <td>\u20B9${o.total_price||'\u2014'}</td>
      <td><span class="status-badge s-${o.status}">${o.status}</span></td>
      <td style="font-size:.74rem;color:var(--muted)">${date} ${time}</td>
      <td>
        <div style="display:flex;gap:5px;flex-wrap:wrap">
          <button class="tbl-btn tb-track" onclick="submitCommand('Track order ${o.order_id}')">Track</button>
          ${o.status !== 'cancelled' && o.status !== 'rejected' ?
            `<button class="tbl-btn tb-cancel" onclick="submitCommand('Cancel order ${o.order_id}')">Cancel</button>` : ''}
        </div>
      </td>
    </tr>`;
  }).join('');
}

function updateLiveStatus(order) {
  const card = $('liveStatusCard');
  const el   = $('liveStatus');
  if (!card || !el) return;
  card.style.display = 'block';
  const steps = ['pending','accepted','preparing','ready','delivered'];
  const cur   = steps.indexOf(order.status);
  const icons = { pending:'\uD83D\uDD50', accepted:'\u2713', preparing:'\uD83D\uDC68\u200D\uD83C\uDF73', ready:'\u2705', delivered:'\uD83D\uDE80' };
  el.innerHTML = `<div class="status-steps">` +
    steps.map((s, i) => {
      const cls = i < cur ? 'done' : i === cur ? 'active' : '';
      return `<div class="step ${cls}"><div class="step-dot"></div><span class="step-label">${icons[s]} ${cap(s)}</span></div>`;
    }).join('') + `</div>`;
  if (order.status === 'preparing') speak('Your order is being prepared!');
  if (order.status === 'ready')     speak('Your order is ready for pickup!');
}

// ── Sidebar loaders ───────────────────────────────────────────────────
async function loadSidebar() {
  await Promise.all([loadTopPicks(), loadOffers()]);
}
async function loadTopPicks() {
  const el = $('topPicks');
  if (!el) return;
  // Show skeleton loader
  el.innerHTML = '<div class="skeleton-list"><div class="skel-item"></div><div class="skel-item"></div><div class="skel-item"></div></div>';
  try {
    const d = await get('/api/top-picks');
    const picks = d.picks || [];
    el.innerHTML = picks.map((p,i) => `
      <div class="dish-item" onclick="orderFromMenu('${p.dish_name.replace(/'/g,"\\'")}')"
           role="button" tabindex="0" aria-label="Order ${p.dish_name}">
        <span class="dish-rank">#${i+1}</span>
        <div class="dish-info">
          <div class="dish-name">${p.dish_name}</div>
          <div class="dish-price">\u20B9${p.price}</div>
        </div>
        <span class="dish-orders">${p.order_count||0} orders</span>
      </div>`).join('') || '<p style="color:var(--muted);font-size:.8rem">No picks available.</p>';
  } catch { if (el) el.innerHTML = '<p style="color:var(--muted);font-size:.8rem">\u2014</p>'; }
}

async function loadOffers() {
  const el = $('offersList');
  if (!el) return;
  // Show skeleton loader
  el.innerHTML = '<div class="skeleton-list"><div class="skel-item"></div><div class="skel-item"></div></div>';
  try {
    const d = await get('/api/offers');
    const offers = d.offers || [];
    el.innerHTML = offers.slice(0,4).map(o => `
      <div class="offer-item" onclick="openOfferMenu('${o.restaurant_id || ''}')" role="button" tabindex="0">
        <div class="offer-title">${o.title}</div>
        <div class="offer-desc">${o.description}</div>
        <div class="offer-disc">${o.discount_pct}% OFF</div>
      </div>`).join('') || '<p style="color:var(--muted);font-size:.8rem">No active offers.</p>';
  } catch {}
}


window.openOfferMenu = async (restaurantId) => {
  try {
    const url = restaurantId ? `/api/menu?restaurant_id=${restaurantId}` : '/api/menu';
    const d = await get(url);
    if (d.items && d.items.length) {
      renderMenuOverlay(d.items, null, '\uD83C\uDFF7\uFE0F Offer Menu');
    }
  } catch { submitCommand('Show menu'); }
};

// ── Menu overlay ──────────────────────────────────────────────────────
function renderMenuOverlay(items, category, title = '\uD83D\uDCCB Full Menu') {
  const ct = $('contentTitle');
  const cf = $('contentFilters');
  const cg = $('contentGrid');
  if (!ct || !cf || !cg) return;

  ct.textContent = title;
  cf.innerHTML = ['All','Veg','Non-Veg'].map(f =>
    `<button class="filter-chip ${f==='All'?'active':''}" data-filter="${f.toLowerCase().replace('-','')}">${f}</button>`
  ).join('');
  cf.querySelectorAll('.filter-chip').forEach(btn => {
    btn.addEventListener('click', () => {
      cf.querySelectorAll('.filter-chip').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const f = btn.dataset.filter;
      renderMenuCards(f === 'all' ? items : items.filter(i => i.category === f));
    });
  });
  renderMenuCards(items);
  if (contentOverlay) contentOverlay.style.display = 'flex';
}

function renderMenuCards(items) {
  const cg = $('contentGrid');
  if (!cg) return;
  cg.innerHTML = items.map((d, idx) => {
    const catBadge = d.category === 'veg'
      ? '<span class="cat-badge veg">\uD83D\uDFE2 Veg</span>'
      : '<span class="cat-badge nonveg">\uD83D\uDD34 Non-Veg</span>';
    const unavail = d.availability === false ? '<span class="mc-unavail">Out of Stock</span>' : '';
    return `<div class="menu-card" role="button" tabindex="0" aria-label="Order ${d.dish_name}"
              style="animation-delay:${idx * 30}ms">
      <div class="mc-top">
        <div class="mc-name">${d.dish_name}</div>
        ${catBadge}
      </div>
      <div class="mc-desc">${d.description || ''}</div>
      <div class="mc-foot">
        <span class="mc-price">\u20B9${d.price}</span>
        <div class="mc-meta"><span>\u23F1 ${d.prep_time||15}m</span>${unavail}</div>
      </div>
      ${d.availability !== false ? `<button class="mc-order-btn" onclick="orderFromMenu('${d.dish_name.replace(/'/g,"\\'")}')">${STATE.cart.count > 0 ? '+ Add to Cart' : '+ Order'}</button>` : ''}
    </div>`;
  }).join('') || '<p style="color:var(--muted);padding:20px">No items found.</p>';
}

// CRITICAL: use "add to my order" when cart is active
window.orderFromMenu = name => {
  if (contentOverlay) contentOverlay.style.display = 'none';
  if (STATE.cart.count > 0) {
    submitCommand(`Add 1 ${name} to my order`);
  } else {
    submitCommand(`Order 1 ${name}`);
  }
};

function renderOffersOverlay(offers) {
  const ct = $('contentTitle');
  const cf = $('contentFilters');
  const cg = $('contentGrid');
  if (!ct || !cf || !cg) return;
  ct.textContent = '\uD83C\uDFF7\uFE0F Today\'s Offers';
  cf.innerHTML = '';
  cg.innerHTML = offers.map(o => `
    <div class="menu-card offer-card" onclick="openOfferMenu('${o.restaurant_id || ''}')">
      <div class="mc-name" style="color:var(--yellow)">${o.title}</div>
      <div class="mc-desc">${o.description}</div>
      <div class="mc-foot">
        <span class="mc-price" style="color:var(--yellow)">${o.discount_pct}% OFF</span>
        <span style="font-size:.75rem;color:var(--muted)">${o.applicable_dish||'All items'}</span>
      </div>
      <button class="mc-order-btn">View Menu \u2192</button>
    </div>`).join('') || '<p style="color:var(--muted)">No active offers.</p>';
  if (contentOverlay) contentOverlay.style.display = 'flex';
}

function renderOrderHistory(orders) {
  const ct = $('contentTitle');
  const cf = $('contentFilters');
  const cg = $('contentGrid');
  if (!ct || !cf || !cg) return;
  ct.textContent = '\uD83D\uDCE6 Order History';
  cf.innerHTML = '';
  cg.innerHTML = orders.map(o => {
    const items = (o.items||[]).map(it => `${it.qty||1}\u00D7 ${cap(it.dish_name||'')}`).join(', ');
    const dt = (o.created_date||(o.created_at||'').slice(0,10)) + ' ' + (o.created_time||(o.created_at||'').slice(11,16));
    return `<div class="menu-card">
      <div class="mc-name">Order #${o.order_id} <span class="status-badge s-${o.status}">${o.status}</span></div>
      <div class="mc-desc">${items}</div>
      <div class="mc-foot">
        <span class="mc-price">\u20B9${o.total_price||'\u2014'}</span>
        <span style="font-size:.72rem;color:var(--muted)">${dt}</span>
      </div>
      <button class="mc-order-btn" onclick="submitCommand('Repeat my last order')" aria-label="Repeat order">\uD83D\uDD01 Repeat</button>
    </div>`;
  }).join('') || '<p style="color:var(--muted)">No history yet.</p>';
  if (contentOverlay) contentOverlay.style.display = 'flex';
}

// ── Chat helpers ───────────────────────────────────────────────────────
function addUserMsg(text) {
  const div = document.createElement('div');
  div.className = 'chat-msg user-msg';
  div.innerHTML = `<div class="msg-avatar">\uD83D\uDC64</div><div class="msg-bubble">${esc(text)}</div>`;
  msgs.appendChild(div); msgs.scrollTop = msgs.scrollHeight;
}
function addBotMsg(html) {
  const div = document.createElement('div');
  div.className = 'chat-msg bot-msg';
  div.innerHTML = `<div class="msg-avatar bot-av">\uD83E\uDD16</div><div class="msg-bubble">${formatMsg(html)}</div>`;
  msgs.appendChild(div); msgs.scrollTop = msgs.scrollHeight;
}
function addTyping() {
  const id = 'tp_' + Date.now();
  const div = document.createElement('div');
  div.id = id; div.className = 'chat-msg bot-msg';
  div.innerHTML = `<div class="msg-avatar bot-av">\uD83E\uDD16</div><div class="msg-bubble"><div class="typing"><span></span><span></span><span></span></div></div>`;
  msgs.appendChild(div); msgs.scrollTop = msgs.scrollHeight;
  return id;
}
function removeTyping(id) { const el = document.getElementById(id); if (el) el.remove(); }
function formatMsg(t) {
  return t
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\n/g, '<br/>');
}

// ── Toast ──────────────────────────────────────────────────────────────
let _tt;
function showToast(msg) {
  if (!toast) return;
  toast.textContent = msg; toast.classList.add('show');
  clearTimeout(_tt); _tt = setTimeout(() => toast.classList.remove('show'), 3500);
}

// ── HTTP helpers ───────────────────────────────────────────────────────
async function get(path) {
  const ctrl = new AbortController();
  const tid  = setTimeout(() => ctrl.abort(), 8000);
  try {
    const r = await fetch(API + path, { signal: ctrl.signal });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return r.json();
  } finally { clearTimeout(tid); }
}
async function post(path, body) {
  const ctrl = new AbortController();
  const tid  = setTimeout(() => ctrl.abort(), 15000);
  try {
    const r = await fetch(API + path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal: ctrl.signal,
    });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return r.json();
  } finally { clearTimeout(tid); }
}

// ── Utils ──────────────────────────────────────────────────────────────
const cap = s => s ? s.charAt(0).toUpperCase() + s.slice(1) : s;
const esc = s => s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');

// ── Expose for inline events ───────────────────────────────────────────
window.submitCommand = submitCommand;
