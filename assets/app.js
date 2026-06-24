const STORE_NAME = 'VMITR CART';
const ADMIN_EMAIL = 'support@vmitrcart.com';
const API_BASE = 'http://localhost:8000';

const API = {
  async request(method, path, body) {
    const token = localStorage.getItem('vp_token');
    const opts = {
      method,
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    };
    if (token) opts.headers['Authorization'] = `Bearer ${token}`;
    if (body) opts.body = JSON.stringify(body);
    try {
      const res = await fetch(`${API_BASE}${path}`, opts);
      const data = await res.json().catch(() => null);
      if (!res.ok) throw new Error(data?.detail || `Request failed (${res.status})`);
      return data;
    } catch (e) {
      if (e.message.includes('Failed to fetch')) throw new Error('Cannot connect to server. Is the backend running?');
      throw e;
    }
  },
  get(path) { return this.request('GET', path); },
  post(path, body) { return this.request('POST', path, body); },
  put(path, body) { return this.request('PUT', path, body); },
  del(path) { return this.request('DELETE', path); },
};

function isLoggedIn() { return !!localStorage.getItem('vp_token'); }

function getTokenPayload() {
  const token = localStorage.getItem('vp_token');
  if (!token) return null;
  try {
    const parts = token.split('.');
    return JSON.parse(atob(parts[1]));
  } catch { return null; }
}

function getCurrentVendor() {
  const cached = localStorage.getItem('vp_vendor');
  return cached ? JSON.parse(cached) : null;
}

function setSession(token, vendor) {
  localStorage.setItem('vp_token', token);
  localStorage.setItem('vp_vendor', JSON.stringify(vendor));
}

function requireLogin() {
  if (!isLoggedIn()) { window.location.href = 'login.html'; return false; }
  return true;
}

async function vendorLogin(email, password) {
  try {
    const data = await API.post('/api/vendor/auth/login', { email, password });
    setSession(data.access_token, data.vendor);
    return data;
  } catch (e) {
    throw e;
  }
}

function logout() {
  localStorage.removeItem('vp_token');
  localStorage.removeItem('vp_vendor');
  window.location.href = 'login.html';
}

async function fetchVendor() {
  try {
    const vendor = await API.get('/api/vendor/profile/me');
    localStorage.setItem('vp_vendor', JSON.stringify(vendor));
    return vendor;
  } catch { return null; }
}

function fmtCurrency(v) {
  return 'Rs.\u00a0' + Number(v || 0).toLocaleString('en-IN', { minimumFractionDigits: 0, maximumFractionDigits: 2 });
}

function fmtDate(s) {
  if (!s) return '-';
  return new Date(s).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' });
}

function fmtDateTime(s) {
  if (!s) return '-';
  const d = new Date(s);
  return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) + ', ' +
    d.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', hour12: true });
}

function esc(s) {
  return String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function statusBadge(status) {
  const s = String(status || 'pending');
  const cls = {
    active: 'success', approved: 'success', paid: 'success', delivered: 'success', completed: 'success',
    refunded: 'success', fulfilled: 'success', draft: 'warning', pending: 'warning', processing: 'warning',
    in_progress: 'warning', requested: 'warning', open: 'info', rejected: 'danger', cancelled: 'danger',
    failed: 'danger', inactive: 'danger', shipped: 'info',
  };
  const c = cls[s] || 'warning';
  return `<span class="badge badge-${c}">${esc(s.charAt(0).toUpperCase() + s.slice(1).replace(/_/g, ' '))}</span>`;
}

function showAlert(type, msg, containerId) {
  const c = document.getElementById(containerId || 'alert-area');
  if (!c) return;
  c.innerHTML = `<div class="alert alert-${type}">${esc(msg)}</div>`;
  setTimeout(() => {
    const a = c.querySelector('.alert');
    if (a) { a.style.transition = 'opacity .5s'; a.style.opacity = '0'; setTimeout(() => a.remove(), 500); }
  }, 5000);
}

function renderPagination(total, page, perPage) {
  const pages = Math.ceil(total / perPage);
  if (pages <= 1) return '';
  let h = '<div class="pagination">';
  if (page > 1) h += `<button class="btn btn-sm btn-outline" onclick="changePage(${page - 1})">&laquo; Prev</button>`;
  for (let i = 1; i <= pages; i++) {
    h += `<button class="btn btn-sm ${i === page ? 'btn-primary' : 'btn-outline'}" onclick="changePage(${i})">${i}</button>`;
  }
  if (page < pages) h += `<button class="btn btn-sm btn-outline" onclick="changePage(${page + 1})">Next &raquo;</button>`;
  h += '</div>';
  return h;
}

async function renderNav(activePage) {
  const vendor = getCurrentVendor();
  if (!vendor) return;

  let nb = '';
  try {
    const stats = await API.get('/api/vendor/dashboard/stats');
    const unread = stats.unread_notifications || 0;
    if (unread > 0) nb = ` <span class="badge badge-danger" style="font-size:10px;padding:2px 5px;">${unread}</span>`;
  } catch {}

  const pages = [
    ['dashboard.html', 'Dashboard'], ['products.html', 'Products'], ['vendor-orders.html', 'Orders'],
    ['vendor-coupons.html', 'Coupons'], ['vendor-returns.html', 'Returns'], ['vendor-payouts.html', 'Payouts'],
    ['vendor-withdrawals.html', 'Withdrawals'], ['vendor-support.html', `Support${nb}`],
    ['account.html', 'Account'], ['vendor-store.html', 'Store'],
  ];

  const links = pages.map(([href, label]) =>
    `<a href="${href}"${href === activePage ? ' class="active"' : ''}>${label}</a>`
  ).join('');

  const el = document.getElementById('navbar');
  if (el) el.innerHTML = `
    <nav class="navbar">
      <div class="nav-brand"><a href="dashboard.html">${STORE_NAME} <span style="font-weight:400;font-size:14px;">Vendor Portal</span></a></div>
      <div class="nav-links">
        <span class="nav-user">${esc(vendor.shop_name)}</span>
        ${links}
        <a href="#" onclick="logout();return false;" class="btn btn-sm btn-outline">Logout</a>
      </div>
    </nav>`;
}

document.addEventListener('DOMContentLoaded', () => {
  setTimeout(() => {
    document.querySelectorAll('.alert').forEach(a => {
      a.style.transition = 'opacity .5s';
      a.style.opacity = '0';
      setTimeout(() => a.remove(), 500);
    });
  }, 8000);

  document.querySelectorAll('form').forEach(form => {
    form.addEventListener('submit', function (e) {
      const btn = form.querySelector('button[type="submit"]');
      if (btn) { btn.disabled = true; btn.textContent = 'Processing...'; }
    });
  });
});

// Force reload on back-forward navigation to prevent caching of authenticated pages
window.addEventListener('pageshow', function (event) {
  if (event.persisted || (window.performance && window.performance.navigation.type === 2)) {
    window.location.reload();
  }
});
