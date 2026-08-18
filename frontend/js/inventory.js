/**
 * WarehouseIQ Inventory Catalog & Audit Controller
 */

let allInventory = [];
let currentTab = "catalog";

async function loadInventory() {
  try {
    const q = document.getElementById("inventory-search")?.value || "";
    const category = document.getElementById("filter-category")?.value || "ALL";
    const status = document.getElementById("filter-status")?.value || "ALL";

    let url = `/api/inventory?`;
    if (q) url += `q=${encodeURIComponent(q)}&`;
    if (status) url += `status=${encodeURIComponent(status)}&`;

    allInventory = await API.get(url);

    // Populate Category filter if needed
    populateCategoryFilter(allInventory);

    // Apply category filter client-side if selected
    let filtered = allInventory;
    if (category && category !== "ALL") {
      filtered = filtered.filter(i => i.category === category);
    }

    renderInventoryTable(filtered);

    // Update sidebar warning badge
    const alertCount = allInventory.filter(i => i.status !== "HEALTHY").length;
    const badge = document.getElementById("sidebar-stock-badge");
    if (badge) {
      badge.textContent = alertCount;
      badge.style.display = alertCount > 0 ? "inline-block" : "none";
    }

    // Check reorder alerts bar
    const reorders = await API.get("/api/inventory/reorder-recommendations").catch(() => []);
    const alertBar = document.getElementById("reorder-alerts-bar");
    if (alertBar) {
      if (reorders.length > 0) {
        alertBar.style.display = "flex";
        document.getElementById("reorder-alert-title").textContent = `${reorders.length} SKU(s) Require Stock Replenishment`;
        document.getElementById("reorder-alert-sub").textContent = `Critical shortage on ${reorders[0].sku} (${reorders[0].product_name}): ${reorders[0].recommendation_text}`;
      } else {
        alertBar.style.display = "none";
      }
    }

  } catch (error) {
    const msg = error?.message || error?.detail || "Unable to load inventory items.";
    showToast("Failed to load inventory: " + msg, "error");
  }
}

function switchInventoryTab(tabName) {
  currentTab = tabName;
  const catalogBtn = document.getElementById("tab-catalog-btn");
  const txBtn = document.getElementById("tab-transactions-btn");
  const catalogView = document.getElementById("tab-catalog-view");
  const txView = document.getElementById("tab-transactions-view");

  if (tabName === "catalog") {
    catalogBtn.classList.add("active");
    txBtn.classList.remove("active");
    catalogView.style.display = "block";
    txView.style.display = "none";
    loadInventory();
  } else {
    txBtn.classList.add("active");
    catalogBtn.classList.remove("active");
    catalogView.style.display = "none";
    txView.style.display = "block";
    loadInventoryTransactions();
  }
}

async function loadInventoryTransactions() {
  const tbody = document.getElementById("transactions-table-body");
  if (!tbody) return;

  try {
    const skuSearch = document.getElementById("tx-search")?.value || "";
    let url = `/api/inventory/transactions?limit=50`;
    if (skuSearch) url += `&sku=${encodeURIComponent(skuSearch)}`;

    const transactions = await API.get(url);
    renderTransactionsTable(transactions);
  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="9" style="text-align:center;padding:20px;color:#f87171;">Failed to load transaction history: ${e.message}</td></tr>`;
  }
}

function renderTransactionsTable(transactions) {
  const tbody = document.getElementById("transactions-table-body");
  if (!tbody) return;

  if (!transactions || transactions.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="9" style="text-align:center;padding:40px 20px;color:var(--text-muted);">
          <div style="font-size:20px;margin-bottom:6px;">📋</div>
          <div style="font-weight:600;font-size:13px;color:var(--text-secondary);">No inventory transactions recorded yet.</div>
          <div style="font-size:11.5px;color:var(--text-dim);">Stock changes, order allocations, and replenishment will appear here in the audit log.</div>
        </td>
      </tr>
    `;
    return;
  }

  tbody.innerHTML = transactions.map(tx => {
    const isPositive = tx.quantity_change > 0;
    const qtyClass = isPositive ? "color:#34d399;" : tx.quantity_change < 0 ? "color:#f87171;" : "color:#94a3b8;";
    const qtySign = isPositive ? `+${tx.quantity_change}` : `${tx.quantity_change}`;

    const badgeClassMap = {
      STOCK_IN: "tx-stock-in",
      REPLENISHED: "tx-replenished",
      ALLOCATED: "tx-allocated",
      DISPATCHED: "tx-dispatched",
      DAMAGED: "tx-damaged",
      ADJUSTMENT: "tx-adjustment",
      BUFFER_REPLACEMENT: "tx-buffer",
      RELEASED: "tx-allocated"
    };
    const badgeClass = badgeClassMap[tx.transaction_type] || "tx-adjustment";

    return `
      <tr>
        <td style="font-family:var(--font-mono);font-size:11.5px;color:var(--text-dim);">${formatDate(tx.created_at)}</td>
        <td><span class="cell-code">${tx.sku}</span></td>
        <td><span class="tx-type-badge ${badgeClass}">${tx.transaction_type.replace(/_/g, ' ')}</span></td>
        <td style="font-weight:700;font-family:var(--font-mono);${qtyClass}">${qtySign}</td>
        <td style="font-family:var(--font-mono);">${tx.stock_before}</td>
        <td style="font-family:var(--font-mono);font-weight:700;color:#ffffff;">${tx.stock_after}</td>
        <td>${tx.order_id ? `<span class="badge badge-stage">Order #${tx.order_id}</span>` : '<span style="color:var(--text-dim);">-</span>'}</td>
        <td style="font-size:12px;color:var(--text-secondary);">${tx.user_name || 'System / Admin'}</td>
        <td style="font-size:12px;color:var(--text-muted);">${tx.reason || '-'}</td>
      </tr>
    `;
  }).join("");
}

function handleInventoryFilter() {
  loadInventory();
}

function populateCategoryFilter(items) {
  const select = document.getElementById("filter-category");
  if (!select || select.options.length > 1) return;

  const cats = [...new Set(items.map(i => i.category))].filter(Boolean);
  cats.forEach(c => {
    const opt = document.createElement("option");
    opt.value = c;
    opt.textContent = c;
    select.appendChild(opt);
  });
}

function renderInventoryTable(items) {
  const tbody = document.getElementById("inventory-table-body");
  if (!tbody) return;

  if (!items || items.length === 0) {
    const isFilter = (document.getElementById("inventory-search")?.value || document.getElementById("filter-category")?.value !== "ALL" || document.getElementById("filter-status")?.value !== "ALL");
    tbody.innerHTML = `
      <tr>
        <td colspan="10" style="text-align:center;padding:50px 20px;color:var(--text-muted);">
          <div style="font-size:24px;margin-bottom:8px;">📦</div>
          <div style="font-weight:600;font-size:14px;color:var(--text-secondary);margin-bottom:4px;">
            ${isFilter ? "No inventory SKUs found matching filter criteria." : "No inventory items configured."}
          </div>
          <div style="font-size:12px;margin-bottom:14px;">
            ${isFilter ? "Try clearing your search filters." : "Click '+ Add SKU' to register warehouse products and stock."}
          </div>
          ${!isFilter ? '<button class="btn btn-primary btn-sm" onclick="openAddSkuModal()">+ Add SKU</button>' : ''}
        </td>
      </tr>
    `;
    return;
  }

  tbody.innerHTML = items.map(it => {
    const avail = it.available_stock;
    const isLow = (avail <= it.reorder_level && it.stock > 0);
    const isOut = (avail === 0 && it.stock === 0);

    let recText = "Stock level healthy. Safety buffer intact.";
    if (isOut) {
      recText = `OUT OF STOCK: Immediate replenishment of ${it.reorder_quantity} units recommended.`;
    } else if (isLow) {
      recText = `LOW STOCK: Reorder ${it.reorder_quantity} units to maintain safety buffer.`;
    }

    return `
      <tr>
        <td>
          <span class="cell-code">${it.sku}</span>
          <span class="cell-subtext">${it.product_name}</span>
        </td>
        <td>
          <span style="font-size:12.5px;color:var(--text-secondary);">${it.category}</span>
        </td>
        <td>
          <span class="location-chip">📍 ${it.location}</span>
        </td>
        <td>
          <strong style="color:#ffffff;">${it.stock}</strong>
        </td>
        <td style="color:#f59e0b;font-weight:600;">
          ${it.reserved}
        </td>
        <td style="color:${avail > it.reorder_level ? '#34d399' : avail > 0 ? '#fbbf24' : '#f87171'};font-weight:700;">
          ${avail}
        </td>
        <td>
          <span class="cell-code">${formatCurrency(it.price)}</span>
        </td>
        <td>
          ${getStockStatusBadge(it.status)}
        </td>
        <td>
          <div style="font-size:11.5px;color:var(--text-secondary);line-height:1.35;">
            ${recText}
          </div>
        </td>
        <td style="text-align:right;white-space:nowrap;">
          <button class="btn btn-success btn-xs" onclick="openReplenishModal(${it.id}, '${it.sku}', '${it.product_name.replace(/'/g, "\\'")}', ${it.stock}, ${it.reserved}, ${it.reorder_quantity})">
            + Restock
          </button>
        </td>
      </tr>
    `;
  }).join("");
}

// --- Replenishment Modal ---
function openReplenishModal(invId, sku, name, stock, reserved, suggestedQty) {
  document.getElementById("replenish-inv-id").value = invId;
  document.getElementById("replenish-item-name").textContent = `${sku} — ${name}`;
  document.getElementById("replenish-item-meta").textContent = `Current Stock: ${stock} | Reserved: ${reserved} | Available: ${stock - reserved}`;
  document.getElementById("replenish-qty").value = suggestedQty || 25;
  document.getElementById("replenish-note").value = "";

  document.getElementById("replenish-modal").classList.add("active");
}

function closeReplenishModal() {
  document.getElementById("replenish-modal").classList.remove("active");
}

async function submitReplenish(e) {
  e.preventDefault();
  try {
    const invId = document.getElementById("replenish-inv-id").value;
    const qty = parseInt(document.getElementById("replenish-qty").value);
    const note = document.getElementById("replenish-note").value;

    if (isNaN(qty) || qty <= 0) {
      showToast("Quantity to add must be greater than 0.", "error");
      return;
    }

    await API.post(`/api/inventory/${invId}/replenish`, {
      quantity: qty,
      note: note || undefined
    });

    showToast(`Replenished +${qty} units successfully!`, "success");
    closeReplenishModal();
    loadInventory();
  } catch (error) {
    showToast(error.message || "Failed to replenish stock.", "error");
  }
}

// --- Add SKU Modal ---
function openAddSkuModal() {
  document.getElementById("add-sku-form").reset();
  document.getElementById("add-sku-modal").classList.add("active");
}

function closeAddSkuModal() {
  document.getElementById("add-sku-modal").classList.remove("active");
}

async function submitAddSku(e) {
  e.preventDefault();
  try {
    const sku = document.getElementById("new-sku-code").value.trim();
    const name = document.getElementById("new-sku-name").value.trim();
    const category = document.getElementById("new-sku-category").value.trim();
    const location = document.getElementById("new-sku-location").value.trim();
    const price = parseFloat(document.getElementById("new-sku-price").value);
    const stock = parseInt(document.getElementById("new-sku-stock").value) || 0;
    const reorderLevel = parseInt(document.getElementById("new-sku-reorder-level").value) || 10;
    const reorderQty = parseInt(document.getElementById("new-sku-reorder-qty").value) || 25;

    if (!sku || !name || !category || !location || isNaN(price)) {
      showToast("Please fill all required SKU fields.", "error");
      return;
    }

    const created = await API.post("/api/inventory", {
      sku: sku,
      product_name: name,
      category: category,
      location: location,
      price: price,
      stock: stock,
      reserved: 0,
      reorder_level: reorderLevel,
      reorder_quantity: reorderQty
    });

    showToast(`SKU ${created.sku} created successfully!`, "success");
    closeAddSkuModal();
    loadInventory();
  } catch (error) {
    showToast(error.message || "Failed to create SKU.", "error");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  loadInventory();
});
