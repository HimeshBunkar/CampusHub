/**
 * CampusHub Client-side Controller
 * Dynamic interactions, notifications, modals, table filters, and alerts.
 */

document.addEventListener('DOMContentLoaded', () => {
  initSidebar();
  initModals();
  initNotifications();
  initTableSearch();
  initToastDismiss();
});

/* Sidebar Mobile Navigation */
function initSidebar() {
  const toggleBtn = document.getElementById('mobileMenuToggle');
  const sidebar = document.querySelector('.sidebar');
  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      sidebar.classList.toggle('open');
    });

    document.addEventListener('click', (e) => {
      if (window.innerWidth <= 1024 && !sidebar.contains(e.target) && !toggleBtn.contains(e.target)) {
        sidebar.classList.remove('open');
      }
    });
  }
}

/* Modals Management */
function initModals() {
  // Close modals on backdrop click or close button
  document.querySelectorAll('.modal-backdrop').forEach(backdrop => {
    backdrop.addEventListener('click', (e) => {
      if (e.target === backdrop) {
        backdrop.classList.remove('active');
      }
    });
  });

  document.querySelectorAll('[data-modal-close]').forEach(btn => {
    btn.addEventListener('click', () => {
      const modal = btn.closest('.modal-backdrop');
      if (modal) modal.classList.remove('active');
    });
  });
}

function openModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) {
    modal.classList.add('active');
  }
}

function closeModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) {
    modal.classList.remove('active');
  }
}

/* Notification Dropdown & API */
function initNotifications() {
  const notifBtn = document.getElementById('notifDropdownBtn');
  const dropdown = document.getElementById('notifDropdown');
  const markAllBtn = document.getElementById('markAllReadBtn');

  if (notifBtn && dropdown) {
    notifBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      dropdown.classList.toggle('active');
      if (dropdown.classList.contains('active')) {
        loadNotifications();
      }
    });

    document.addEventListener('click', (e) => {
      if (!dropdown.contains(e.target) && !notifBtn.contains(e.target)) {
        dropdown.classList.remove('active');
      }
    });
  }

  if (markAllBtn) {
    markAllBtn.addEventListener('click', async () => {
      try {
        const res = await fetch('/api/notifications/mark-all-read', { method: 'POST' });
        if (res.ok) {
          const badge = document.getElementById('notifBadge');
          if (badge) badge.style.display = 'none';
          loadNotifications();
        }
      } catch (err) {
        console.error('Error marking all read:', err);
      }
    });
  }
}

async function loadNotifications() {
  const listContainer = document.getElementById('notifList');
  if (!listContainer) return;

  try {
    const res = await fetch('/api/notifications');
    const data = await res.json();
    if (data.status === 'success') {
      const badge = document.getElementById('notifBadge');
      if (badge) {
        if (data.unread_count > 0) {
          badge.textContent = data.unread_count;
          badge.style.display = 'flex';
        } else {
          badge.style.display = 'none';
        }
      }

      if (data.notifications.length === 0) {
        listContainer.innerHTML = '<div class="p-3 text-center text-muted" style="font-size: 0.85rem;">No notifications found.</div>';
        return;
      }

      listContainer.innerHTML = data.notifications.map(n => `
        <div class="notif-item ${!n.is_read ? 'unread' : ''}" onclick="handleNotifClick(${n.id}, '${n.link_url || ''}')">
          <div class="notif-item-icon ${n.type}">
            ${getNotifIcon(n.type)}
          </div>
          <div class="notif-item-content">
            <div class="notif-item-title">${escapeHtml(n.title)}</div>
            <div class="notif-item-text">${escapeHtml(n.message)}</div>
            <div class="notif-item-time">${formatDate(n.created_at)}</div>
          </div>
        </div>
      `).join('');
    }
  } catch (err) {
    console.error('Failed to load notifications:', err);
  }
}

async function handleNotifClick(notifId, linkUrl) {
  try {
    await fetch(`/api/notifications/${notifId}/read`, { method: 'POST' });
  } catch (e) {
    console.error(e);
  }
  if (linkUrl && linkUrl !== 'None' && linkUrl !== 'null' && linkUrl.trim() !== '') {
    window.location.href = linkUrl;
  } else {
    loadNotifications();
  }
}

function getNotifIcon(type) {
  switch (type) {
    case 'grade': return '★';
    case 'enrollment': return '📖';
    case 'announcement': return '📢';
    case 'warning': return '⚠️';
    default: return 'ℹ️';
  }
}

/* Toast Dismiss */
function initToastDismiss() {
  document.querySelectorAll('.alert-toast').forEach(toast => {
    setTimeout(() => {
      toast.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(100%)';
      setTimeout(() => toast.remove(), 500);
    }, 4500);
  });
}

function closeToast(btn) {
  const toast = btn.closest('.alert-toast');
  if (toast) toast.remove();
}

/* Live Client Table Search Filter */
function initTableSearch() {
  const liveSearchInputs = document.querySelectorAll('[data-table-search]');
  liveSearchInputs.forEach(input => {
    const tableId = input.getAttribute('data-table-search');
    const table = document.getElementById(tableId);
    if (!table) return;

    input.addEventListener('input', () => {
      const term = input.value.toLowerCase().trim();
      const rows = table.querySelectorAll('tbody tr');
      rows.forEach(row => {
        const text = row.textContent.toLowerCase();
        row.style.display = text.includes(term) ? '' : 'none';
      });
    });
  });
}

/* Demo Login Auto-fill Helper */
function setDemoLogin(role) {
  const emailInput = document.getElementById('email');
  const passwordInput = document.getElementById('password');
  if (!emailInput || !passwordInput) return;

  if (role === 'admin') {
    emailInput.value = 'admin@campushub.com';
    passwordInput.value = 'Admin@123';
  } else if (role === 'faculty') {
    emailInput.value = 'faculty@campushub.com';
    passwordInput.value = 'Faculty@123';
  } else if (role === 'student') {
    emailInput.value = 'student@campushub.com';
    passwordInput.value = 'Student@123';
  }
}

/* Utility Helpers */
function escapeHtml(text) {
  if (!text) return '';
  const map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' };
  return text.replace(/[&<>"']/g, m => map[m]);
}

function formatDate(dateStr) {
  if (!dateStr) return '';
  try {
    const d = new Date(dateStr);
    return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
  } catch (e) {
    return dateStr;
  }
}
