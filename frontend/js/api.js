/**
 * WarehouseIQ PRO — API Client & Mock Service Adapter (Standalone Review Demo Mode)
 * Completely eliminates backend network dependencies and serves all data from local memory/localStorage.
 */

const TOKEN_KEY = "warehouseiq_token";
const USER_KEY = "warehouseiq_user";

// Auto-seed demo session if missing so reviewer can navigate directly to any page
(function ensureDemoAuth() {
  const currentPath = (typeof window !== "undefined" && window.location) ? (window.location.pathname || "") : "";
  const isLoginPage = currentPath.endsWith("login.html") || currentPath.endsWith("index.html");
  let user = null;
  try {
    user = JSON.parse(localStorage.getItem(USER_KEY));
  } catch (e) {}

  if (!user) {
    const defaultUser = {
      id: 1,
      username: "admin",
      email: "admin@warehouseiq.internal",
      first_name: "Warehouse",
      last_name: "Administrator",
      role: "ADMIN",
      is_active: true
    };
    localStorage.setItem(USER_KEY, JSON.stringify(defaultUser));
    localStorage.setItem(TOKEN_KEY, "demo-mock-jwt-token-2026");
  }
})();

const API = {
  getToken() {
    return localStorage.getItem(TOKEN_KEY) || "demo-mock-token";
  },

  getUser() {
    try {
      const raw = localStorage.getItem(USER_KEY);
      return raw ? JSON.parse(raw) : {
        id: 1,
        username: "admin",
        email: "admin@warehouseiq.internal",
        first_name: "Warehouse",
        last_name: "Administrator",
        role: "ADMIN"
      };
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
    API.clearUser();
    window.location.href = "login.html";
  },

  getHeaders(customHeaders = {}) {
    return { "Content-Type": "application/json", ...customHeaders };
  },

  handleUnauthorized() {
    API.clearUser();
    window.location.href = "login.html";
  },

  // --- Core Mock Router (Intercepts all GET requests) ---
  async get(endpoint) {
    const s = window.WarehouseMockService;
    if (!s) throw new Error("Mock Data Service not initialized.");

    const url = endpoint.split("?")[0];
    const queryParams = new URLSearchParams(endpoint.split("?")[1] || "");

    // 1. Dashboard Routes
    if (url === "/api/dashboard/stats") {
      return Promise.resolve(s.getDashboardStats());
    }
    if (url === "/api/dashboard/bottleneck") {
      return Promise.resolve(s.getBottleneck());
    }
    if (url === "/api/dashboard/smart-actions") {
      return Promise.resolve(s.getSmartActions());
    }
    if (url === "/api/dashboard/activity") {
      const limit = parseInt(queryParams.get("limit") || "8");
      return Promise.resolve(s.getActivity(limit));
    }

    // 2. Inventory Routes
    if (url === "/api/inventory/layout") {
      return Promise.resolve(s.getInventoryLayout());
    }
    if (url === "/api/inventory/reorder-recommendations") {
      return Promise.resolve(s.getReorderRecommendations());
    }
    if (url === "/api/inventory/transactions") {
      const limit = parseInt(queryParams.get("limit") || "50");
      return Promise.resolve(s.getTransactions(limit));
    }
    if (url === "/api/inventory") {
      const search = queryParams.get("search") || "";
      const category = queryParams.get("category") || "";
      const status = queryParams.get("status") || "";
      return Promise.resolve(s.getInventory(search, category, status));
    }

    // 3. Orders Routes
    if (url.startsWith("/api/orders/") && !url.includes("allocate")) {
      const id = url.split("/")[3];
      return Promise.resolve(s.getOrder(id));
    }
    if (url === "/api/orders") {
      const search = queryParams.get("search") || "";
      const priority = queryParams.get("priority") || "";
      const status = queryParams.get("status") || "";
      return Promise.resolve(s.getOrders(search, priority, status));
    }

    // 4. Operations Routes
    if (url === "/api/operations/kanban") {
      return Promise.resolve(s.getOperationsKanban());
    }
    if (url === "/api/operations/bottleneck-diagnostics") {
      return Promise.resolve(s.getOperationsBottleneckDiagnostics());
    }
    if (url === "/api/operations/picking-queue") {
      return Promise.resolve(s.getPickingQueue());
    }

    // 5. Exceptions Routes
    if (url === "/api/exceptions") {
      const status = queryParams.get("status") || "";
      return Promise.resolve(s.getExceptions(status));
    }

    // 6. Analytics Routes
    if (url === "/api/analytics/summary") {
      return Promise.resolve(s.getAnalyticsSummary());
    }

    // 7. Auth / Profile Routes
    if (url === "/api/auth/me") {
      return Promise.resolve(API.getUser());
    }
    if (url === "/api/auth/users") {
      return Promise.resolve([API.getUser()]);
    }

    console.warn(`[Mock API] Unhandled GET: ${endpoint}`);
    return Promise.resolve({ success: true });
  },

  // --- Core Mock Router (Intercepts all POST requests) ---
  async post(endpoint, data = {}) {
    const s = window.WarehouseMockService;
    if (!s) throw new Error("Mock Data Service not initialized.");

    const url = endpoint.split("?")[0];

    // Auth Login
    if (url === "/api/auth/login") {
      const username = (data.username_or_email || "admin").toLowerCase();
      const user = {
        id: 1,
        username: username,
        email: `${username}@warehouseiq.internal`,
        first_name: username === "admin" ? "Warehouse" : username.charAt(0).toUpperCase() + username.slice(1),
        last_name: username === "admin" ? "Administrator" : "Operator",
        role: username === "admin" ? "ADMIN" : username === "manager" ? "MANAGER" : "OPERATOR",
        is_active: true
      };
      API.setUser(user, "demo-mock-jwt-token-2026");
      return Promise.resolve({
        access_token: "demo-mock-jwt-token-2026",
        token_type: "bearer",
        user: user
      });
    }

    // Auth Logout
    if (url === "/api/auth/logout") {
      API.clearUser();
      return Promise.resolve({ success: true, message: "Logged out successfully" });
    }

    // Order Allocation
    if (url.includes("/allocate")) {
      const id = url.split("/")[3];
      return Promise.resolve(s.allocateOrder(id));
    }

    // Advance Stage
    if (url.startsWith("/api/operations/advance-stage/")) {
      const id = url.split("/")[4];
      return Promise.resolve(s.advanceOrderStage(id));
    }

    // Create Order
    if (url === "/api/orders") {
      return Promise.resolve(s.createOrder(data));
    }

    // Replenish Inventory
    if (url.includes("/replenish")) {
      const id = url.split("/")[3];
      return Promise.resolve(s.replenishSku(id, data.quantity, data.notes));
    }

    // Create Inventory SKU
    if (url === "/api/inventory") {
      return Promise.resolve(s.createSku(data));
    }

    // Exceptions
    if (url.includes("/resolve")) {
      const id = url.split("/")[3];
      return Promise.resolve(s.resolveException(id, data.resolution_notes, data.write_off_stock));
    }
    if (url === "/api/exceptions") {
      return Promise.resolve(s.createException(data));
    }

    // Simulation Triggers
    if (url.startsWith("/api/simulation/")) {
      const type = url.split("/")[3];
      return Promise.resolve(s.runSimulation(type));
    }
    if (url === "/api/system/reset-demo") {
      return Promise.resolve(s.runSimulation("reset"));
    }

    // Copilot AI Q&A
    if (url === "/api/copilot/query") {
      return Promise.resolve(s.answerCopilot(data.query));
    }

    // Password Change
    if (url === "/api/auth/change-password") {
      return Promise.resolve({ success: true, message: "Password updated successfully (Demo Mode)." });
    }

    console.warn(`[Mock API] Unhandled POST: ${endpoint}`);
    return Promise.resolve({ success: true, message: "Action performed (Demo Mode)" });
  },

  // --- Core Mock Router (Intercepts all PUT requests) ---
  async put(endpoint, data = {}) {
    if (endpoint === "/api/auth/profile") {
      const current = API.getUser();
      const updated = { ...current, ...data };
      API.setUser(updated, API.getToken());
      return Promise.resolve(updated);
    }
    return Promise.resolve({ success: true, ...data });
  },

  // --- Core Mock Router (Intercepts all DELETE requests) ---
  async delete(endpoint) {
    return Promise.resolve({ success: true });
  },

  applyCurrentRoleVisibility() {
    const user = API.getUser();
    applyRoleVisibility(user?.role);
  }
};

if (typeof window !== "undefined") {
  window.API = API;
}

// --- Toast Notification System ---
function showToast(message, type = "info", duration = 3800) {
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

// --- Topbar Setup & Demo Badges ---
function setupUserProfileHeader() {
  const topbarActions = document.querySelector(".topbar-actions");
  if (!topbarActions) return;

  const user = API.getUser() || {
    first_name: "Warehouse",
    last_name: "Administrator",
    username: "admin",
    role: "ADMIN"
  };

  const initials = `${(user.first_name || "W")[0]}${(user.last_name || "A")[0]}`.toUpperCase();
  const roleName = (user.role || "ADMIN").toUpperCase();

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
      <div class="user-dropdown-divider"></div>
      <button class="user-dropdown-item signout-btn" onclick="API.logout()">
        <svg width="16" height="16" fill="none" viewBox="0 0 24 24" stroke="#ef4444"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"/></svg>
        <span style="color:#ef4444;">Sign Out</span>
      </button>
    </div>
  `;

  applyRoleVisibility(user.role);
}

function toggleUserProfileDropdown(e) {
  e.stopPropagation();
  const card = document.getElementById("user-dropdown-card");
  if (card) card.classList.toggle("active");
}

document.addEventListener("click", () => {
  const card = document.getElementById("user-dropdown-card");
  if (card) card.classList.remove("active");
});

function applyRoleVisibility(role) {
  // Demo mode allows all features for full review capability
}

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

  setupUserProfileHeader();

  // Highlight Demo Mode Badge
  const demoBadges = document.querySelectorAll(".badge-demo-env");
  demoBadges.forEach(b => {
    b.style.display = "inline-flex";
    b.style.background = "rgba(59, 130, 246, 0.18)";
    b.style.color = "#93c5fd";
    b.style.border = "1px solid rgba(59, 130, 246, 0.35)";
    b.textContent = "REVIEW DEMO • LOCAL MOCK DATA";
  });

  const resetBtn = document.getElementById("btn-reset-demo");
  if (resetBtn) {
    resetBtn.addEventListener("click", async () => {
      if (confirm("Reset workspace to initial demonstration data?")) {
        try {
          await API.post("/api/system/reset-demo");
          showToast("Workspace reset to initial demo state!", "success");
          setTimeout(() => window.location.reload(), 400);
        } catch (e) {
          showToast("Reset failed: " + (e?.message || e), "error");
        }
      }
    });
  }
}

document.addEventListener("DOMContentLoaded", initTopbar);
