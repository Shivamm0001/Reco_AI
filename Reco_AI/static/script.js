// ── State ──────────────────────────────────────────────────
let cart       = [];
let preferences = [];
let history_q  = [];
let sessionUid = '';
let recTimer=null;

const glow = document.querySelector('.cursor-glow');

document.addEventListener('mousemove', e => {
  glow.style.left = e.clientX + 'px';
  glow.style.top  = e.clientY + 'px';
});

// ── Utils ──────────────────────────────────────────────────
function showPage(name, btn) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
  document.getElementById('page-' + name).classList.add('active');
  if (btn) btn.classList.add('active');
  if (name === 'shop')    loadShop();
  if (name === 'for-you') loadRecs();
}

function stars(r) {
  return '★'.repeat(Math.round(r)) + '☆'.repeat(5 - Math.round(r));
}

function showToast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), 2400);
}

function likeProduct(pid) {

  fetch('/api/like', {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify({product_id: pid})
  });

  showToast("❤️ Added to preferences");

  refreshRecsLive();
}


// ── smart refresh handler ───────────────────────────────────────────────────
function triggerRecsRefresh() {
  if (recTimer) clearTimeout(recTimer);

  recTimer = setTimeout(() => {
    loadRecs();
  }, 1200); // 1.2 sec debounce
}


// ── Cart ───────────────────────────────────────────────────
function toggleCart() {
  document.getElementById('cart-overlay').classList.toggle('open');
  document.getElementById('cart-panel').classList.toggle('open');
}

function addToCart(p) {

  cart.push(p);

  renderCart();

  showToast(`"${p.name}" added to cart`);

  saveSession();

  triggerRecsRefresh();
}

function removeFromCart(i) {
  cart.splice(i, 1);
  renderCart();
  saveSession()
  triggerRecsRefresh();;
}

function renderCart() {
  const el   = document.getElementById('cart-items');
  const foot = document.getElementById('cart-footer');
  const badge = document.getElementById('cart-badge');
  badge.textContent = cart.length;
  badge.classList.toggle('show', cart.length > 0);
  if (!cart.length) {
    el.innerHTML = '<div class="empty"><div class="empty-icon">🛒</div>Cart is empty</div>';
    foot.style.display = 'none'; return;
  }
  el.innerHTML = cart.map((p,i) => `
    <div class="cart-item">
      <div class="cart-item-icon">${p.image}</div>
      <div class="cart-item-info">
        <div class="cart-item-name">${p.name}</div>
        <div class="cart-item-price">₹${p.price.toFixed(2)}</div>
      </div>
      <button class="cart-item-rm" onclick="removeFromCart(${i})">✕</button>
    </div>
  `).join('');
  const total = cart.reduce((s,p)=>s+p.price, 0);
  document.getElementById('cart-total').textContent = '₹' + total.toFixed(2);
  foot.style.display = 'block';
}

// ── Product card ───────────────────────────────────────────
function productCard(p, showMatch=false) {
  const match = showMatch && p.match_pct ? `<div class="match-ribbon">${p.match_pct}% match</div>` : '';
  const reason = p.reason ? `<div class="reason-tag">${p.reason}</div>` : '';
  return `
    <div class="product-card" onclick="">
      ${match}
      <span class="emoji">${p.image}</span>
      <div class="cat-pill">${p.category}</div>
      <div class="pname">${p.name}</div>
      <div class="rating">${stars(p.rating)} ${p.rating}</div>
      ${reason}
      <button class="like-btn" onclick="event.stopPropagation(); likeProduct('${p.id}')">❤️</button>
      <div class="price-row">
        <div class="price">₹${p.price.toFixed(2)}</div>
        <button class="add-btn" title="Add to cart" onclick="addToCart(${JSON.stringify(p).replace(/"/g,'&quot;')})">+</button>
      </div>
    </div>`;
}

// ── Home grid ──────────────────────────────────────────────
async function loadHome() {
  const res   = await fetch('/api/products?sort=rating');
  const data  = await res.json();
  const top   = data.products.slice(0,8);

  document.getElementById('home-grid').innerHTML = top.map(p => productCard(p)).join('');

  // hero visual
  const vis = document.getElementById('hero-visual');
  const mini = top.slice(0,4).map(p => `
    <div class="mini-card">
      <div class="mini-icon">${p.image}</div>
      <div class="mini-name">${p.name.split(' ').slice(0,3).join(' ')}</div>
      <div>
        <div class="mini-match" ></div>
        <div class="match-bar-bg"><div class="match-bar" style="width:${(Math.random()*15+80).toFixed(0)}%"></div></div>
      </div>
    </div>`).join('');
  vis.innerHTML = `<div class="eyebrow" style="margin-bottom:12px">Live recommendations</div>${mini}`;
}

// ── Shop ───────────────────────────────────────────────────
async function loadShop() {
  const q    = document.getElementById('search-q').value;
  const cat  = document.getElementById('cat-filter').value;
  const sort = document.getElementById('sort-filter').value;
  const url  = q ? `/api/search?q=${encodeURIComponent(q)}&category=${cat}&sort=${sort}`
                 : `/api/products?category=${cat}&sort=${sort}`;
  document.getElementById('shop-grid').innerHTML = '<div class="loader"><div class="dot"></div><div class="dot"></div><div class="dot"></div></div>';
  const res  = await fetch(url);
  const data = await res.json();
  const prods = data.products || [];
  if (q) await fetch('/api/log_search', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({query: q})});
  document.getElementById('shop-grid').innerHTML = prods.length
    ? prods.map(p => productCard(p)).join('')
    : '<div class="empty" style="grid-column:1/-1"><div class="empty-icon">🔍</div>No products found</div>';
  triggerRecsRefresh();
}

function doSearch() { loadShop(); }

// ── Recommendations ────────────────────────────────────────
async function loadRecs() {
  const grid = document.getElementById('rec-grid');
  
  grid.style.opacity = 0.5;
  const s = await getSession();
  document.getElementById('rec-grid').innerHTML =
  '<div class="loader"><div class="dot"></div><div class="dot"></div><div class="dot"></div></div>';
  const body = {
    user_id:     s.user_id,
    preferences: preferences,
    history:     history_q,
    liked:       s.liked || []
  };
  const res  = await fetch('/api/recommend', {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify(body)
  });
  const data = await res.json();
  const recs = data.recommendations || [];
  document.getElementById('rec-grid').innerHTML = recs.length
    ? recs.map(p => productCard(p, true)).join('')
    : '<div class="empty" style="grid-column:1/-1"><div class="empty-icon">✨</div>Add preferences or search history to get recommendations</div>';
    grid.style.opacity = 1;
}


// ── Preferences ────────────────────────────────────────────
function togglePref(btn) {

  btn.classList.toggle('on');

  preferences = [...document.querySelectorAll('.pref-toggle.on')]
    .map(b => b.dataset.cat);

  saveSession();

  triggerRecsRefresh();
}

// ── History ────────────────────────────────────────────────
function addHistory() {
  const inp = document.getElementById('hist-input');
  const q   = inp.value.trim();
  if (!q) return;
  if (!history_q.includes(q)) {

  history_q.unshift(q);

  renderHistory();

  saveSession();

  triggerRecsRefresh();

}
  inp.value = '';
}

function removeHistory(i) { history_q.splice(i,1); renderHistory(); saveSession(); }

function renderHistory() {
  document.getElementById('history-bar').innerHTML = history_q.map((q,i) =>
    `<div class="hist-chip">🔍 ${q}<span class="hist-rm" onclick="removeHistory(${i})">✕</span></div>`
  ).join('');
}

// ── User select ────────────────────────────────────────────
const USER_META = {
  '':    {label:'Guest visitor',       prefs:[], qs:[]},
  U001:  {label:'Electronics fan',     prefs:['Electronics'], qs:['noise cancelling headphones','wireless keyboard']},
  U002:  {label:'Fitness enthusiast',  prefs:['Fitness','Footwear'], qs:['running shoes','yoga mat']},
  U003:  {label:'Book lover',          prefs:['Books'], qs:['productivity habits','deep work']},
  U004:  {label:'Home chef',           prefs:['Kitchen'], qs:['coffee machine','pressure cooker']},
  U006:  {label:'Fashion focused',     prefs:['Clothing','Footwear'], qs:['slim jeans','winter jacket']},
};

function onUserChange() {
  const uid  = document.getElementById('user-select').value;
  const meta = USER_META[uid] || USER_META[''];
  preferences = [...meta.prefs];
  history_q   = [...meta.qs];
  document.querySelectorAll('.pref-toggle').forEach(b => {
    b.classList.toggle('on', preferences.includes(b.dataset.cat));
  });
  renderHistory();
  const initial = uid ? uid[0] : 'G';
  document.getElementById('user-initial').textContent = initial;
  document.getElementById('user-label').textContent   = meta.label;
  document.getElementById('user-id-display').textContent = uid || 'Anonymous session';
  triggerRecsRefresh();
}

// ── Session ────────────────────────────────────────────────
async function getSession() {
  const res  = await fetch('/api/session');
  const data = await res.json();
  sessionUid = data.user_id;
  document.getElementById('user-id-display').textContent = sessionUid;
  return data;
}

async function saveSession() {
  await fetch('/api/session', {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify({preferences, history: history_q, cart: cart.map(p=>p.id)})
  });
}


function refreshRecsLive() {

  // prevent too many rapid API calls
  clearTimeout(recTimer);

  recTimer = setTimeout(() => {

    // only refresh if user is on recommendation page
    const recPage = document.getElementById('page-for-you');

    if (recPage.classList.contains('active')) {
      loadRecs();
    }

  }, 350);
}


// ── Init ───────────────────────────────────────────────────
(async () => {
  await getSession();
  loadHome();
})();

function switchAuth(type){
  document.querySelectorAll('.auth-tab').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.auth-form').forEach(f => f.classList.remove('active'));

  if(type === 'login'){
    document.querySelectorAll('.auth-tab')[0].classList.add('active');
    document.getElementById('login-form').classList.add('active');
  } else {
    document.querySelectorAll('.auth-tab')[1].classList.add('active');
    document.getElementById('signup-form').classList.add('active');
  }
}

const ribbon = document.querySelector('.demo-ribbon');

window.addEventListener('scroll', () => {

  const scrollTop = window.scrollY;
  const windowHeight = window.innerHeight;
  const fullHeight = document.documentElement.scrollHeight;

  const atBottom = scrollTop + windowHeight >= fullHeight - 10;

  if (atBottom) {
    ribbon.style.opacity = '1';
  } else {
    ribbon.style.opacity = '0';
  }

});