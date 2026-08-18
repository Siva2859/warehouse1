/**
 * WarehouseIQ Exceptions & Resolution Controller
 */

let allExceptions = [];
let ordersList = [];
let inventoryList = [];

async function loadExceptions() {
  try {
    const status = document.getElementById("filter-exc-status").value;
    const url = `/api/exceptions?status=${encodeURIComponent(status)}`;
    
    allExceptions = await API.get(url);
    renderExceptionsList(allExceptions);

    // Update sidebar badge
    const openCount = allExceptions.filter(e => e.status === "OPEN").length;
    const badge = document.getElementById("sidebar-exceptions-badge");
    if (badge) {
      badge.textContent = openCount;
      badge.style.display = openCount > 0 ? "inline-block" : "none";
    }

  } catch (error) {
    showToast("Failed to load exceptions: " + error.message, "error");
  }
}

function renderExceptionsList(exceptions) {
  const container = document.getElementById("exceptions-container");
  if (!container) return;

  if (!exceptions || exceptions.length === 0) {
    container.innerHTML = `
      <div style="grid-column:1/-1;text-align:center;padding:48px 20px;background:var(--bg-surface);border-radius:14px;border:1px dashed var(--border-subtle);">
        <svg width="36" height="36" fill="none" viewBox="0 0 24 24" stroke="#10b981" style="margin-bottom:8px;"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>
        <h4 style="color:#ffffff;font-size:15px;font-weight:700;margin-bottom:4px;">No active exceptions.</h4>
        <p style="color:var(--text-muted);font-size:12.5px;margin-bottom:16px;">No operational exceptions have been detected.</p>
        <button class="btn btn-secondary btn-sm" onclick="openRaiseModal()">+ Log Exception</button>
      </div>
    `;
    return;
  }

  container.innerHTML = exceptions.map(exc => {
    const isOpen = (exc.status === "OPEN");
    const sevCls = (exc.severity || "MEDIUM").toLowerCase();

    return `
      <div class="action-card ${sevCls}" style="background:var(--bg-surface);">
        <div class="action-card-top">
          <div>
            <span class="badge ${sevCls === 'critical' ? 'badge-urgent' : sevCls === 'high' ? 'badge-high' : 'badge-normal'}">
              ${exc.severity}
            </span>
            <span class="badge badge-stage" style="margin-left:6px;">
              ${exc.type.replace(/_/g, ' ')}
            </span>
          </div>
          <span style="font-size:11.5px;color:var(--text-dim);font-family:var(--font-mono);">
            #${exc.id} • ${formatDate(exc.created_at)}
          </span>
        </div>

        <div style="margin-top:4px;">
          <h4 style="font-size:14px;color:#ffffff;font-weight:700;">
            ${exc.order_number ? `Order ${exc.order_number}` : 'Warehouse Inventory'} 
            ${exc.sku ? `— SKU: ${exc.sku}` : ''}
          </h4>
          <p style="font-size:12.5px;color:var(--text-secondary);margin-top:4px;">
            ${exc.description}
          </p>
        </div>

        <!-- Intelligent Recommendation Box -->
        <div style="background:rgba(30,58,138,0.2);border:1px solid rgba(59,130,246,0.3);border-radius:8px;padding:10px 12px;margin-top:6px;">
          <div style="font-size:11px;font-weight:700;color:#93c5fd;text-transform:uppercase;letter-spacing:0.04em;">
            💡 Smart Resolution Advisor
          </div>
          <div style="font-size:12px;color:#ffffff;margin-top:2px;">
            ${exc.recommended_action}
          </div>
        </div>

        ${!isOpen ? `
          <div style="background:var(--success-bg);border:1px solid rgba(16,185,129,0.3);border-radius:6px;padding:8px 12px;font-size:12px;color:#34d399;">
            <strong>✓ RESOLVED on ${formatDate(exc.resolved_at)}:</strong> ${exc.resolution_notes}
          </div>
        ` : ''}

        <div class="action-card-footer">
          ${isOpen ? `
            <button class="btn btn-success btn-sm" onclick="openResolveModal(${exc.id}, '${exc.recommended_action.replace(/'/g, "\\'")}')">
              Apply Resolution ➔
            </button>
          ` : `
            <span style="font-size:12px;color:#34d399;font-weight:700;">CLOSED</span>
          `}
        </div>
      </div>
    `;
  }).join("");
}

function openResolveModal(excId, recAction) {
  document.getElementById("resolve-exc-id").value = excId;
  document.getElementById("resolve-rec-action").textContent = recAction;
  document.getElementById("resolve-notes").value = `Applied recommended resolution: ${recAction}`;
  document.getElementById("resolve-modal").classList.add("active");
}

function closeResolveModal() {
  document.getElementById("resolve-modal").classList.remove("active");
}

async function submitResolveException(e) {
  e.preventDefault();
  try {
    const excId = document.getElementById("resolve-exc-id").value;
    const resType = document.getElementById("resolve-type-select").value;
    const notes = document.getElementById("resolve-notes").value;

    const res = await API.post(`/api/exceptions/${excId}/resolve`, {
      resolution_type: resType,
      resolution_notes: notes
    });

    showToast(`Exception #${res.id} resolved successfully. Fulfillment unblocked.`, "success");
    closeResolveModal();
    loadExceptions();

  } catch (error) {
    showToast("Failed to resolve exception: " + error.message, "error");
  }
}

async function openReportExceptionModal() {
  const modal = document.getElementById("report-modal");
  
  // Load orders & inventory for dropdowns
  if (ordersList.length === 0) ordersList = await API.get("/api/orders");
  if (inventoryList.length === 0) inventoryList = await API.get("/api/inventory");

  const orderSelect = document.getElementById("report-order-select");
  orderSelect.innerHTML = `<option value="">-- No specific order --</option>` + ordersList.map(o => `
    <option value="${o.id}">${o.order_number} (${o.customer_name})</option>
  `).join("");

  const skuSelect = document.getElementById("report-sku-select");
  skuSelect.innerHTML = `<option value="">-- No specific SKU --</option>` + inventoryList.map(i => `
    <option value="${i.id}">${i.sku} — ${i.product_name} (Loc: ${i.location})</option>
  `).join("");

  modal.classList.add("active");
}

function closeReportModal() {
  document.getElementById("report-modal").classList.remove("active");
}

async function submitReportException(e) {
  e.preventDefault();
  try {
    const type = document.getElementById("report-type").value;
    const severity = document.getElementById("report-severity").value;
    const orderId = document.getElementById("report-order-select").value ? parseInt(document.getElementById("report-order-select").value) : null;
    const invId = document.getElementById("report-sku-select").value ? parseInt(document.getElementById("report-sku-select").value) : null;
    const desc = document.getElementById("report-desc").value;

    const payload = {
      type: type,
      severity: severity,
      order_id: orderId,
      inventory_id: invId,
      description: desc
    };

    const res = await API.post("/api/exceptions", payload);
    showToast(`Exception reported: ${res.recommended_action}`, "warning");
    closeReportModal();
    loadExceptions();

  } catch (error) {
    showToast("Failed to report exception: " + error.message, "error");
  }
}

document.addEventListener("DOMContentLoaded", loadExceptions);
