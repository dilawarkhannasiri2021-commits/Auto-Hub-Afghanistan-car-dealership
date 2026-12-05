/* AutoHub Afghanistan — main.js
   Handles: sidebar collapse, dark mode, mobile overlay, table sort, currency format */
'use strict';

// ── Theme ────────────────────────────────────────────────────
const THEME_KEY = 'ah-theme';
const root = document.documentElement;

function applyTheme(theme) {
  root.setAttribute('data-theme', theme);
  localStorage.setItem(THEME_KEY, theme);
  const icon = document.getElementById('themeIcon');
  if (icon) icon.className = theme === 'dark' ? 'bi bi-sun' : 'bi bi-moon';
}

const storedTheme = localStorage.getItem(THEME_KEY);
if (storedTheme) applyTheme(storedTheme);

document.getElementById('themeToggle')?.addEventListener('click', () => {
  applyTheme(root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
});

// ── Sidebar collapse ─────────────────────────────────────────
const sidebar = document.getElementById('sidebar');
const COLLAPSED_KEY = 'ah-sidebar-collapsed';

function setSidebarCollapsed(collapsed) {
  sidebar?.classList.toggle('collapsed', collapsed);
  localStorage.setItem(COLLAPSED_KEY, collapsed ? '1' : '0');
  const icon = document.getElementById('collapseIcon');
  if (icon) {
    icon.className = collapsed ? 'bi bi-layout-sidebar-inset-reverse' : 'bi bi-layout-sidebar-inset';
  }
}

// Restore state
if (localStorage.getItem(COLLAPSED_KEY) === '1') setSidebarCollapsed(true);

document.getElementById('sidebarToggle')?.addEventListener('click', () => {
  const isCollapsed = sidebar?.classList.contains('collapsed');
  setSidebarCollapsed(!isCollapsed);
});

// ── Mobile sidebar overlay ───────────────────────────────────
const mobileToggle = document.getElementById('mobileSidebarToggle');
const overlay = document.getElementById('sidebarOverlay');

function openMobileSidebar() {
  sidebar?.classList.add('mobile-open');
  overlay?.classList.add('active');
  document.body.style.overflow = 'hidden';
}
function closeMobileSidebar() {
  sidebar?.classList.remove('mobile-open');
  overlay?.classList.remove('active');
  document.body.style.overflow = '';
}

mobileToggle?.addEventListener('click', openMobileSidebar);
overlay?.addEventListener('click', closeMobileSidebar);

// ── Currency formatter ───────────────────────────────────────
window.fmtAFN = (n) => {
  const v = parseFloat(n) || 0;
  return 'AFN ' + new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 }).format(Math.round(v));
};

// ── Simple table sort ────────────────────────────────────────
document.querySelectorAll('.data-table th[data-sort]').forEach(th => {
  th.addEventListener('click', () => {
    const table = th.closest('table');
    const idx = Array.from(th.parentElement.children).indexOf(th);
    const asc = th.dataset.dir !== 'asc';
    th.dataset.dir = asc ? 'asc' : 'desc';

    const icon = th.querySelector('.sort-icon');
    table.querySelectorAll('th .sort-icon').forEach(i => i.textContent = '⇅');
    if (icon) icon.textContent = asc ? '↑' : '↓';

    const tbody = table.querySelector('tbody');
    const rows = Array.from(tbody.querySelectorAll('tr'));
    rows.sort((a, b) => {
      const av = a.cells[idx]?.textContent.trim() || '';
      const bv = b.cells[idx]?.textContent.trim() || '';
      const an = parseFloat(av.replace(/[^0-9.-]/g, ''));
      const bn = parseFloat(bv.replace(/[^0-9.-]/g, ''));
      if (!isNaN(an) && !isNaN(bn)) return asc ? an - bn : bn - an;
      return asc ? av.localeCompare(bv) : bv.localeCompare(av);
    });
    rows.forEach(r => tbody.appendChild(r));
  });
});

// ── Auto-dismiss alerts ──────────────────────────────────────
document.querySelectorAll('.alert[data-autohide]').forEach(el => {
  setTimeout(() => el.remove(), parseInt(el.dataset.autohide) || 4000);
});

// ── Confirm delete forms ─────────────────────────────────────
document.querySelectorAll('[data-confirm]').forEach(el => {
  el.addEventListener('click', e => {
    if (!confirm(el.dataset.confirm || 'Are you sure?')) e.preventDefault();
  });
});
