/* Speak2Order – Login JS
   Handles role selection, language, restaurant loading & session creation
*/
'use strict';

// ── Float food particles ───────────────────────────────────────────
const FOODS = ['🍕','🍗','🥘','🍜','🍛','🍱','🥗','🫕','🍔','🍩','🍦','🥞','🌮','🎂'];
function spawnParticles() {
  const wrap = document.getElementById('particles');
  if (!wrap) return;
  for (let i = 0; i < 18; i++) {
    const el = document.createElement('span');
    el.className = 'particle';
    el.textContent = FOODS[Math.floor(Math.random() * FOODS.length)];
    el.style.cssText = `
      left: ${Math.random() * 100}%;
      bottom: -60px;
      animation-duration: ${12 + Math.random() * 14}s;
      animation-delay: ${Math.random() * 12}s;
      font-size: ${0.9 + Math.random() * 1.2}rem;
    `;
    wrap.appendChild(el);
  }
}
spawnParticles();

// ── Brand icon animation ───────────────────────────────────────────
const brandIcons = ['🎙️','🤖','🍴','🎤','✨'];
let iconIdx = 0;
function cycleBrandIcon() {
  const el = document.getElementById('brandIcon');
  if (!el) return;
  iconIdx = (iconIdx + 1) % brandIcons.length;
  el.style.transform = 'scale(0.8)';
  setTimeout(() => {
    el.textContent = brandIcons[iconIdx];
    el.style.transform = 'scale(1)';
  }, 150);
}
setInterval(cycleBrandIcon, 3500);
document.getElementById('brandIcon').style.transition = 'transform 0.15s ease';

// ── State ──────────────────────────────────────────────────────────
const STATE = { role: 'user', lang: 'en', restaurantId: 'r001' };

// ── Role cards ────────────────────────────────────────────────────
const roleCards = document.querySelectorAll('.role-card');
const restGroup = document.getElementById('restGroup');

roleCards.forEach(card => {
  function selectRole() {
    roleCards.forEach(c => {
      c.classList.remove('active');
      c.setAttribute('aria-checked', 'false');
    });
    card.classList.add('active');
    card.setAttribute('aria-checked', 'true');
    STATE.role = card.dataset.role;
    restGroup.style.display = STATE.role === 'restaurant' ? 'block' : 'none';
  }
  card.addEventListener('click', selectRole);
  card.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); selectRole(); } });
});

// ── Language pills ────────────────────────────────────────────────
const langPills = document.querySelectorAll('.lang-pill');
langPills.forEach(btn => {
  btn.addEventListener('click', () => {
    langPills.forEach(b => { b.classList.remove('active'); b.setAttribute('aria-pressed','false'); });
    btn.classList.add('active');
    btn.setAttribute('aria-pressed', 'true');
    STATE.lang = btn.dataset.lang;
  });
});

// ── Load restaurants dynamically ──────────────────────────────────
async function loadRestaurants() {
  try {
    const res = await fetch('/api/restaurants');
    const data = await res.json();
    const sel = document.getElementById('restSelect');
    if (!sel) return;
    sel.innerHTML = '';
    const EMOJI = { r001: '🌶️', r002: '🍽️', r003: '🌿' };
    (data.restaurants || []).forEach(r => {
      const opt = document.createElement('option');
      opt.value = r.restaurant_id;
      opt.textContent = `${EMOJI[r.restaurant_id] || '🍴'} ${r.name}`;
      sel.appendChild(opt);
    });
    sel.addEventListener('change', () => { STATE.restaurantId = sel.value; });
    STATE.restaurantId = sel.value;
  } catch {
    // fallback options already in HTML
    const sel = document.getElementById('restSelect');
    if (sel) {
      sel.innerHTML = `
        <option value="r001">🌶️ Spice Garden</option>
        <option value="r002">🍽️ Royal Biryani House</option>
        <option value="r003">🌿 Green Leaf Veg Restaurant</option>
      `;
    }
  }
}
loadRestaurants();

// ── Login ─────────────────────────────────────────────────────────
const loginBtn  = document.getElementById('loginBtn');
const loginText = document.getElementById('loginBtnText');
const nameInput = document.getElementById('nameInput');

loginBtn.addEventListener('click', doLogin);
nameInput.addEventListener('keydown', e => { if (e.key === 'Enter') doLogin(); });

async function doLogin() {
  const name = nameInput.value.trim();
  if (!name) {
    nameInput.focus();
    nameInput.style.borderColor = '#f87171';
    nameInput.closest('.field-wrap').style.boxShadow = '0 0 0 3px rgba(248,113,113,0.2)';
    setTimeout(() => {
      nameInput.closest('.field-wrap').style.boxShadow = '';
    }, 1800);
    return;
  }

  loginBtn.disabled = true;
  loginText.textContent = 'Signing in…';
  loginBtn.style.opacity = '.7';

  try {
    const res = await fetch('/api/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, role: STATE.role, restaurant_id: STATE.restaurantId }),
    });
    const data = await res.json();

    if (!data.success) throw new Error(data.message || 'Login failed');

    // Build session
    const session = {
      logged_in:     true,
      name:          data.name,
      role:          data.role,
      user_id:       'u_' + Math.random().toString(36).slice(2, 10),
      session_id:    'sess_' + Math.random().toString(36).slice(2, 10),
      language:      STATE.lang,
      restaurant_id: data.restaurant_id || STATE.restaurantId,
    };
    localStorage.setItem('s2o_session', JSON.stringify(session));

    loginText.textContent = '✓ Welcome, ' + data.name + '!';
    loginBtn.style.background = 'linear-gradient(135deg,#34d399,#059669)';

    setTimeout(() => {
      window.location.href = data.role === 'restaurant' ? '/restaurant' : '/';
    }, 600);
  } catch (err) {
    loginBtn.disabled = false;
    loginText.textContent = '⚠ ' + (err.message || 'Login failed. Try again.');
    loginBtn.style.background = 'linear-gradient(135deg,#f87171,#dc2626)';
    loginBtn.style.opacity = '1';
    setTimeout(() => {
      loginText.textContent = 'Get Started →';
      loginBtn.style.background = '';
    }, 2500);
  }
}
