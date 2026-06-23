// Shared utilities

function toast(msg, type = 'info') {
  const c = document.getElementById('toast-container');
  const t = document.createElement('div');
  t.className = `toast ${type}`;
  const icon = type === 'success' ? '✓' : type === 'error' ? '✗' : 'ℹ';
  t.innerHTML = `<span>${icon}</span><span>${msg}</span>`;
  c.appendChild(t);
  setTimeout(() => t.remove(), 4000);
}

function otsBadge(status) {
  if (status === 'confirmed') return `<span class="badge badge-green"><span class="dot dot-green"></span>Confirmed</span>`;
  if (status === 'pending')   return `<span class="badge badge-yellow"><span class="dot dot-yellow"></span>Pending</span>`;
  return `<span class="badge badge-gray">—</span>`;
}

function shortHash(h) {
  return h ? h.slice(0, 14) + '…' : '—';
}

function relativeTime(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  const diff = (Date.now() - d) / 1000;
  if (diff < 60)    return 'just now';
  if (diff < 3600)  return `${Math.floor(diff/60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff/3600)}h ago`;
  return d.toLocaleDateString();
}

function simRing(pct, size = 56) {
  const r = 22, cx = size/2, cy = size/2;
  const circ = 2 * Math.PI * r;
  const dash = (pct / 100) * circ;
  const color = pct >= 90 ? '#dc2626' : pct >= 60 ? '#d97706' : '#059669';
  return `
    <div class="sim-ring" style="width:${size}px;height:${size}px">
      <svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}">
        <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="#e5e7eb" stroke-width="4"/>
        <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${color}" stroke-width="4"
          stroke-dasharray="${dash} ${circ}" stroke-dashoffset="${circ/4}"
          stroke-linecap="round" transform="rotate(-90 ${cx} ${cy})"/>
      </svg>
      <span class="pct" style="color:${color}">${pct}%</span>
    </div>`;
}

// Mark active nav item
document.addEventListener('DOMContentLoaded', () => {
  const path = location.pathname;
  document.querySelectorAll('.nav-item').forEach(a => {
    const href = a.getAttribute('href');
    if (href && (href === path || (href !== '/' && path.startsWith(href)))) {
      a.classList.add('active');
    }
  });

  // Load identity into sidebar footer
  fetch('/api/stats').then(r => r.json()).then(data => {
    const el = document.getElementById('sidebar-identity');
    if (el && data.identity) {
      el.innerHTML = `
        <div class="identity-chip">
          <div class="name">${data.identity.name}</div>
          <div class="email">${data.identity.email}</div>
        </div>`;
    }
  }).catch(() => {});
});
