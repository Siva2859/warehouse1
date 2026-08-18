/**
 * WarehouseIQ Central API Client, Auth Manager & UI Utilities
 */

const API_BASE = ""; // Same-origin static hosting
const TOKEN_KEY = "warehouseiq_token";
const USER_KEY = "warehouseiq_user";

// Immediate Auth Guard for Protected Pages
(function checkAuthGuard() {
  const currentPath = window.location.pathname;
  const isLoginPage = currentPath.endsWith("login.html") || currentPath.endsWith("index.html") || currentPath === "/";
  const token = localStorage.getItem(TOKEN_KEY);
  if (!isLoginPage && !token) {
    window.location.href = "login.html";
  }
})();

function extractErrorMessage(errData, status) {
  if (!errData) return `Request failed (Status ${status || 'unknown'})`;
  if (typeof errData === "string") return errData;
  if (typeof errData.detail === "string") return errData.detail;
  if (Array.isArray(errData.detail)) {
    return errData.detail.map(d => {
      const loc = Array.isArray(d.loc) ? d.loc.filter(l => l !== 'body').join(' -> ') : '';
      return loc ? `${loc}: ${d.msg}` : d.msg;
    }).join('; ');
  }
  if (errData.detail && typeof errData.detail === "object") {
    return errData.detail.msg || errData.detail.message || JSON.stringify(errData.detail);
  }
  if (errData.message && typeof errData.message === "string") return errData.message;
  if (errData.error && typeof errData.error === "string") return errData.error;
  return `Operation failed with HTTP status ${status}`;
}

const API = {
  getToken() {
    return localStorage.getItem(TOKEN_KEY) || "";
  },

  getUser() {
    try {
      const raw = localStorage.getItem(USER_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch (e) {
      return null;
    }
  },

  setUser(user, token) {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    if (user) localStorage.setItem(USER_KEY, JSON.stringify(user));
  },

  clearUser() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    document.cookie = "warehouseiq_token=; Max-Age=0; path=/;";
  },

  async logout() {
    try {
      await fetch(`${API_BASE}/api/auth/logout`, { method: "POST" });
    } catch (e) {}
    API.clearUser();
    window.location.href = "login.html";
  },

  getHeaders(customHeaders = {}) {
    const headers = {
      "Content-Type": "application/json",
      ...customHeaders
    };
    const token = API.getToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
    return headers;
  },

  handleUnauthorized() {
    API.clearUser();
    const currentPath = window.location.pathname;
    if (!currentPath.endsWith("login.html") && !currentPath.endsWith("index.html")) {
      window.location.href = "login.html";
    }
  },

  async get(endpoint) {
    try {
      const res = await fetch(`${API_BASE}${endpoint}`, {
        headers: API.getHeaders()
      });
      if (res.status === 401) {
        API.handleUnauthorized();
        throw new Error("Authentication required. Please sign in.");
      }
      if (!res.ok) {
        const err = await res.json().catch(() => null);
        throw new Error(extractErrorMessage(err, res.status));
      }
      return await res.json();
    } catch (error) {
      console.error(`GET ${endpoint} Error:`, error);
      if (error.name === "TypeError" && (error.message.includes("fetch") || error.message.includes("Failed"))) {
        throw new Error("Unable to reach warehouse server. Please check connection.");
      }
      throw error;
    }
  },

  async post(endpoint, data = {}) {
    try {
      const res = await fetch(`${API_BASE}${endpoint}`, {
        method: "POST",
        headers: API.getHeaders(),
        body: JSON.stringify(data),
      });
      if (res.status === 401 && !endpoint.includes("/auth/login")) {
        API.handleUnauthorized();
        throw new Error("Authentication required. Please sign in.");
      }
      if (!res.ok) {
        const err = await res.json().catch(() => null);
        throw new Error(extractErrorMessage(err, res.status));
      }
      return await res.json();
    } catch (error) {
      console.error(`POST ${endpoint} Error:`, error);
      if (error.name === "TypeError" && (error.message.includes("fetch") || error.message.includes("Failed"))) {
        throw new Error("Unable to reach warehouse server. Please check connection.");
      }
      throw error;
    }
  },

  async put(endpoint, data = {}) {
    try {
      const res = await fetch(`${API_BASE}${endpoint}`, {
        method: "PUT",
        headers: API.getHeaders(),
        body: JSON.stringify(data),
      });
      if (res.status === 401) {
        API.handleUnauthorized();
        throw new Error("Authentication required. Please sign in.");
      }
      if (!res.ok) {
        const err = await res.json().catch(() => null);
        throw new Error(extractErrorMessage(err, res.status));
      }
      return await res.json();
    } catch (error) {
      console.error(`PUT ${endpoint} Error:`, error);
      if (error.name === "TypeError" && (error.message.includes("fetch") || error.message.includes("Failed"))) {
        throw new Error("Unable to reach warehouse server. Please check connection.");
      }
      throw error;
    }
  },

  async delete(endpoint) {
    try {
      const res = await fetch(`${API_BASE}${endpoint}`, {
        method: "DELETE",
        headers: API.getHeaders()
      });
      if (res.status === 401) {
        API.handleUnauthorized();
        throw new Error("Authentication required. Please sign in.");
      }
      if (!res.ok) {
        const err = await res.json().catch(() => null);
        throw new Error(extractErrorMessage(err, res.status));
      }
      return await res.json();
    } catch (error) {
      console.error(`DELETE ${endpoint} Error:`, error);
      throw error;
    }
  },

  applyCurrentRoleVisibility() {
    const user = API.getUser();
    applyRoleVisibility(user?.role);
  }
};

// --- Toast Notification System ---
function showToast(message, type = "info", duration = 4500) {
  let container = document.getElementById("toast-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "toast-container";
    document.body.appendChild(container);
  }

  let text = message;
  if (typeof text !== "string") {
    if (text instanceof Error) text = text.message;
    else if (typeof text?.detail === "string") text = text.detail;
    else if (typeof text?.message === "string") text = text.message;
    else text = String(text || "Notification");
  }

  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  
  const icons = {
    success: `<svg width="18" height="18" fill="none" viewBox="0 0 24 24" stroke="#10b981"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/></svg>`,
    error: `<svg width="18" height="18" fill="none" viewBox="0 0 24 24" stroke="#ef4444"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/></svg>`,
    warning: `<svg width="18" height="18" fill="none" viewBox="0 0 24 24" stroke="#f59e0b"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/></svg>`,
    info: `<svg width="18" height="18" fill="none" viewBox="0 0 24 24" stroke="#3b82f6"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>`
  };

  toast.innerHTML = `
    <div class="toast-icon">${icons[type] || icons.info}</div>
    <div class="toast-message">${text}</div>
  `;

  container.appendChild(toast);

  setTimeout(() => {
    toast.classList.add("fade-out");
    setTimeout(() => toast.remove(), 400);
  }, duration);
}

// --- Formatters ---
function formatCurrency(num) {
  if (num === null || num === undefined || isNaN(num)) return "$0.00";
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(num);
}

function formatDate(isoStr) {
  if (!isoStr) return "-";
  try {
    const d = new Date(isoStr);
    return d.toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      hour12: true
    });
  } catch (e) {
    return isoStr;
  }
}

function getPriorityBadge(priority) {
  const p = (priority || "NORMAL").toUpperCase();
  if (p === "URGENT") return `<span class="badge badge-urgent">⚡ URGENT</span>`;
  if (p === "HIGH") return `<span class="badge badge-high">▲ HIGH</span>`;
  if (p === "NORMAL") return `<span class="badge badge-normal">● NORMAL</span>`;
  return `<span class="badge badge-low">▼ LOW</span>`;
}

function getStatusBadge(status) {
  const s = (status || "CREATED").toUpperCase();
  const badges = {
    CREATED: `<span class="badge badge-stage">CREATED</span>`,
    ALLOCATED: `<span class="badge badge-healthy">✓ ALLOCATED</span>`,
    PICKING: `<span class="badge badge-high">PICKING</span>`,
    PACKING: `<span class="badge badge-warning">PACKING</span>`,
    QUALITY_CHECK: `<span class="badge badge-high">QUALITY CHECK</span>`,
    READY_FOR_DISPATCH: `<span class="badge badge-healthy">READY TO SHIP</span>`,
    DISPATCHED: `<span class="badge badge-dispatched">DISPATCHED</span>`,
    COMPLETED: `<span class="badge badge-dispatched">COMPLETED</span>`,
    AT_RISK: `<span class="badge badge-urgent">⚠ AT RISK</span>`,
    ON_HOLD: `<span class="badge badge-low-stock">⏸ ON HOLD</span>`
  };
  return badges[s] || `<span class="badge badge-stage">${s}</span>`;
}

function getStockStatusBadge(status) {
  const s = (status || "HEALTHY").toUpperCase();
  if (s === "HEALTHY") return `<span class="badge badge-healthy">✓ HEALTHY</span>`;
  if (s === "LOW_STOCK") return `<span class="badge badge-low-stock">⚠ LOW STOCK</span>`;
  return `<span class="badge badge-out-of-stock">✖ OUT OF STOCK</span>`;
}

// --- User Profile Header & Role Permissions ---
function setupUserProfileHeader() {
  const topbarActions = document.querySelector(".topbar-actions");
  if (!topbarActions) return;

  const user = API.getUser() || {
    first_name: "Warehouse",
    last_name: "Admin",
    username: "admin",
    role: "ADMIN"
  };

  const initials = `${(user.first_name || "W")[0]}${(user.last_name || "A")[0]}`.toUpperCase();
  const roleName = (user.role || "OPERATOR").toUpperCase();

  // Create user profile menu element if not present
  let menuWrap = document.getElementById("header-user-menu");
  if (!menuWrap) {
    menuWrap = document.createElement("div");
    menuWrap.id = "header-user-menu";
    menuWrap.className = "user-profile-menu-wrap";
    topbarActions.appendChild(menuWrap);
  }

  menuWrap.innerHTML = `
    <div class="user-profile-btn" onclick="toggleUserProfileDropdown(event)">
      <div class="user-avatar-circle">${initials}</div>
      <div class="user-header-details">
        <span class="user-header-name">${user.first_name ? `${user.first_name} ${user.last_name}`.trim() : user.username}</span>
        <span class="user-role-badge role-${roleName.toLowerCase()}">${roleName}</span>
      </div>
      <svg class="dropdown-chevron" width="14" height="14" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"/></svg>
    </div>

    <div class="user-dropdown-card" id="user-dropdown-card">
      <div class="user-dropdown-header">
        <div class="user-dropdown-avatar">${initials}</div>
        <div>
          <div class="user-dropdown-fullname">${user.first_name ? `${user.first_name} ${user.last_name}`.trim() : user.username}</div>
          <div class="user-dropdown-email">${user.email || user.username}</div>
        </div>
      </div>
      <div class="user-dropdown-divider"></div>
      <a href="profile.html" class="user-dropdown-item">
        <svg width="16" height="16" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"/></svg>
        <span>My Profile & Settings</span>
      </a>
      <a href="profile.html#security" class="user-dropdown-item">
        <svg width="16" height="16" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/></svg>
        <span>Change Password</span>
      </a>
      <div class="user-dropdown-divider"></div>
      <button class="user-dropdown-item signout-btn" onclick="API.logout()">
        <svg width="16" height="16" fill="none" viewBox="0 0 24 24" stroke="#ef4444"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"/></svg>
        <span style="color:#ef4444;">Sign Out</span>
      </button>
    </div>
  `;

  // Apply Role-based Frontend UI restrictions
  applyRoleVisibility(user.role);
}

function toggleUserProfileDropdown(e) {
  e.stopPropagation();
  const card = document.getElementById("user-dropdown-card");
  if (card) {
    card.classList.toggle("active");
  }
}

document.addEventListener("click", () => {
  const card = document.getElementById("user-dropdown-card");
  if (card) card.classList.remove("active");
});

function applyRoleVisibility(role) {
  const r = (role || "VIEWER").toUpperCase();
  
  const resetButtons = document.querySelectorAll("#btn-reset-demo, .btn-sim.reset");
  const simulationBars = document.querySelectorAll(".simulation-bar, .btn-sim");
  const userAdminElements = document.querySelectorAll(".user-admin-section, #admin-user-mgmt");

  if (r === "ADMIN") {
    return;
  }

  if (r === "MANAGER") {
    resetButtons.forEach(el => el.style.display = "none");
    userAdminElements.forEach(el => el.style.display = "none");
    document.querySelectorAll(".simulation-buttons .btn-sim:not(.reset)").forEach(el => el.style.display = "none");
  } else if (r === "OPERATOR") {
    resetButtons.forEach(el => el.style.display = "none");
    simulationBars.forEach(el => el.style.display = "none");
    userAdminElements.forEach(el => el.style.display = "none");
  } else if (r === "VIEWER") {
    resetButtons.forEach(el => el.style.display = "none");
    simulationBars.forEach(el => el.style.display = "none");
    userAdminElements.forEach(el => el.style.display = "none");

    document.querySelectorAll(
      "button[onclick*='openAddSkuModal'], " +
      "button[onclick*='openCreateOrderModal'], " +
      "button[onclick*='openReplenishModal'], " +
      "button[onclick*='quickAllocateOrder'], " +
      "button[onclick*='quickAdvanceOrder'], " +
      "button[onclick*='advanceKanbanOrder'], " +
      "button[onclick*='openRaiseModal'], " +
      "button[onclick*='openReportExceptionModal'], " +
      "button[onclick*='openResolveModal'], " +
      "button[onclick*='executeSmartAction'], " +
      "button[onclick*='executeNbaAction'], " +
      "button[onclick*='advanceOrderStage']"
    ).forEach(el => {
      el.style.display = "none";
    });
  }
}

// --- Live Clock & Topbar Setup ---
async function initTopbar() {
  const clockEl = document.getElementById("live-clock");
  if (clockEl) {
    const updateClock = () => {
      const now = new Date();
      clockEl.textContent = now.toLocaleTimeString('en-US', { hour12: false }) + " UTC";
    };
    updateClock();
    setInterval(updateClock, 1000);
  }

  // Setup user profile menu
  setupUserProfileHeader();

  // Handle Demo badge visibility
  try {
    const stats = await API.get("/api/dashboard/stats");
    const demoBadges = document.querySelectorAll(".badge-demo-env");
    demoBadges.forEach(b => {
      if (stats.is_demo_active) {
        b.style.display = "inline-flex";
        b.textContent = "DEMO ENVIRONMENT";
      } else {
        b.style.display = "none";
      }
    });
  } catch (e) {}

  const resetBtn = document.getElementById("btn-reset-demo");
  if (resetBtn) {
    resetBtn.addEventListener("click", async () => {
      if (confirm("Clear all data and return to a clean empty warehouse?")) {
        try {
          resetBtn.disabled = true;
          resetBtn.innerHTML = `<span>Clearing...</span>`;
          await API.post("/api/system/reset-demo");
          showToast("Workspace cleared to clean initial state!", "success");
          setTimeout(() => window.location.reload(), 600);
        } catch (e) {
          showToast("Failed to clear workspace: " + (e?.message || e), "error");
          resetBtn.disabled = false;
          resetBtn.innerHTML = `<svg width="14" height="14" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/></svg> Clear Workspace`;
        }
      }
    });
  }

  // Periodically ensure role visibility on dynamic content
  setInterval(() => {
    API.applyCurrentRoleVisibility();
  }, 1000);
}

document.addEventListener("DOMContentLoaded", initTopbar);
