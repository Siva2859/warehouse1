/**
 * WarehouseIQ Orders Management & Explainable Decision Controller
 */

let allOrders = [];
let availableInventory = [];

async function loadOrders() {
  try {
    const q = document.getElementById("order-search")?.value || "";
    const priority = document.getElementById("filter-priority")?.value || "ALL";
    const status = document.getElementById("filter-status")?.value || "ALL";

    let url = `/api/orders?`;
    if (q) url += `q=${encodeURIComponent(q)}&`;
    if (priority) url += `priority=${encodeURIComponent(priority)}&`;
    if (status) url += `status=${encodeURIComponent(status)}&`;

    allOrders = await API.get(url);
    renderOrdersTable(allOrders);

    // Update sidebar counts
    const pending = allOrders.filter(o => !["DISPATCHED", "COMPLETED"].includes(o.status)).length;
    const badge = document.getElementById("sidebar-orders-badge");
    if (badge) badge.textContent = pending;

  } catch (error) {
    const msg = error?.message || error?.detail || "Unable to load orders.";
    showToast("Failed to load orders: " + msg, "error");
  }
}

function handleOrderFilter() {
  loadOrders();
}

function renderOrdersTable(orders) {
  const tbody = document.getElementById("orders-table-body");
  if (!tbody) return;

  if (!orders || orders.length === 0) {
    const isFilter = (document.getElementById("order-search")?.value || document.getElementById("filter-priority")?.value !== "ALL" || document.getElementById("filter-status")?.value !== "ALL");
    tbody.innerHTML = `
      <tr>
        <td colspan="7" style="text-align:center;padding:50px 20px;color:var(--text-muted);">
          <div style="font-size:24px;margin-bottom:8px;">📦</div>
          <div style="font-weight:600;font-size:14px;color:var(--text-secondary);margin-bottom:4px;">
            ${isFilter ? "No orders found matching filter criteria." : "No orders available."}
          </div>
          <div style="font-size:12px;margin-bottom:14px;">
            ${isFilter ? "Try clearing your search filters." : "Click '+ New Order' to create an outbound fulfillment order."}
          </div>
          ${!isFilter ? '<button class="btn btn-primary btn-sm" onclick="openCreateOrderModal()">+ New Order</button>' : ''}
        </td>
      </tr>
    `;
    return;
  }

  tbody.innerHTML = orders.map(o => {
    const totalAlloc = o.allocated_item_count || 0;
    const totalItems = o.item_count || 1;
    const isFull = o.is_fully_allocated;
    const allocPct = Math.min(100, Math.round((totalAlloc / (totalItems || 1)) * 100));

    let progressCls = "partial";
    if (isFull) progressCls = "full";
    else if (totalAlloc === 0) progressCls = "zero";

    const canAllocate = ["CREATED", "ON_HOLD", "AT_RISK", "PARTIALLY_ALLOCATED"].includes(o.status);

    return `
      <tr>
        <td>
          <span class="cell-code">${o.order_number}</span>
          <span class="cell-subtext">${o.customer_name}</span>
        </td>
        <td>
          <div style="display:flex;flex-direction:column;gap:3px;align-items:flex-start;">
            ${getPriorityBadge(o.priority)}
            <span style="font-size:11px;color:var(--text-muted);font-family:var(--font-mono);">
              Score: ${o.priority_score}
            </span>
          </div>
        </td>
        <td>
          <span style="font-size:12.5px;color:#ffffff;">${formatDate(o.due_date)}</span>
        </td>
        <td>
          <span class="cell-code" style="color:#34d399;">${formatCurrency(o.total_amount)}</span>
        </td>
        <td style="min-width:140px;">
          <div style="display:flex;align-items:center;justify-content:space-between;font-size:11.5px;">
            <span>${totalAlloc} / ${totalItems} units</span>
            <span style="font-weight:700;color:${isFull ? '#34d399' : '#fbbf24'}">${allocPct}%</span>
          </div>
          <div class="progress-bar-wrap">
            <div class="progress-bar-fill ${progressCls}" style="width: ${allocPct}%;"></div>
          </div>
        </td>
        <td>
          ${getStatusBadge(o.status)}
        </td>
        <td style="text-align:right;white-space:nowrap;">
          <button class="btn btn-secondary btn-xs" onclick="openOrderDetailModal(${o.id})">
            Details
          </button>
          ${canAllocate ? `
            <button class="btn btn-primary btn-xs" onclick="quickAllocateOrder(${o.id})">
              ⚡ Allocate
            </button>
          ` : `
            <button class="btn btn-outline btn-xs" onclick="quickAdvanceOrder(${o.id})">
              ➔ Advance
            </button>
          `}
        </td>
      </tr>
    `;
  }).join("");
}

async function quickAllocateOrder(orderId) {
  try {
    const res = await API.post(`/api/orders/${orderId}/allocate`);
    showToast(`Order ${res.order_number}: ${res.recommendation}`, "success");
    loadOrders();
  } catch (error) {
    const msg = error?.message || error?.detail || "Allocation failed.";
    showToast("Allocation failed: " + msg, "error");
  }
}

async function quickAdvanceOrder(orderId) {
  try {
    const res = await API.post(`/api/operations/advance-stage/${orderId}`);
    showToast(`Order advanced to ${res.new_status}`, "success");
    loadOrders();
  } catch (error) {
    const msg = error?.message || error?.detail || "Advance stage failed.";
    showToast("Advance stage failed: " + msg, "error");
  }
}

async function openOrderDetailModal(orderId) {
  const modal = document.getElementById("order-detail-modal");
  if (!modal) return;

  try {
    const order = await API.get(`/api/orders/${orderId}`);
    
    document.getElementById("modal-order-title").textContent = `Order ${order.order_number}`;
    document.getElementById("modal-order-sub").textContent = `Customer: ${order.customer_name} | Created: ${formatDate(order.created_at)}`;
    document.getElementById("modal-status-badge").innerHTML = getStatusBadge(order.status);
    document.getElementById("modal-priority-badge").innerHTML = getPriorityBadge(order.priority);

    // 1. Lifecycle Steps
    renderLifecycleSteps(order.status);

    // 2. Next Best Action
    renderNextBestAction(order);

    // 3. Decision Intelligence Breakdown
    renderDecisionIntelligence(order);

    // 4. Decision Impact
    renderDecisionImpact(order);

    // 5. Picking Route Optimization
    renderPickingRoute(order);

    // 6. Line Items Breakdown
    renderOrderItems(order.items || []);

    // 7. Exceptions
    renderOrderExceptions(order.exceptions || []);

    // 8. Order Activity Timeline
    renderOrderTimeline(order);

    // Footer actions
    renderModalFooterActions(order);

    modal.classList.add("active");
  } catch (error) {
    showToast("Failed to load order details: " + (error?.message || error), "error");
  }
}

function closeOrderDetailModal() {
  const modal = document.getElementById("order-detail-modal");
  if (modal) modal.classList.remove("active");
}

function renderLifecycleSteps(status) {
  const stepsContainer = document.getElementById("modal-lifecycle-steps");
  if (!stepsContainer) return;

  const stages = [
    { key: "CREATED", label: "Created" },
    { key: "ALLOCATED", label: "Allocated" },
    { key: "PICKING", label: "Picking" },
    { key: "PACKING", label: "Packing" },
    { key: "QUALITY_CHECK", label: "QC" },
    { key: "READY_FOR_DISPATCH", label: "Ready" },
    { key: "DISPATCHED", label: "Dispatched" }
  ];

  const currentIdx = stages.findIndex(s => s.key === status);

  stepsContainer.innerHTML = stages.map((s, idx) => {
    let cls = "";
    if (status === "AT_RISK" || status === "ON_HOLD") {
      cls = (idx === 0) ? "completed" : "pending";
    } else if (currentIdx === -1) {
      cls = (idx === 0) ? "active" : "pending";
    } else if (idx < currentIdx) {
      cls = "completed";
    } else if (idx === currentIdx) {
      cls = "active";
    } else {
      cls = "pending";
    }

    return `
      <div class="step-node ${cls}">
        <div class="step-circle">${idx + 1}</div>
        <span class="step-label">${s.label}</span>
      </div>
    `;
  }).join("");
}

function renderNextBestAction(order) {
  const container = document.getElementById("modal-nba-container");
  if (!container) return;

  const nba = order.next_best_action || {
    recommended_step: "Review order requirements",
    expected_impact: "Ensures compliance",
    action_endpoint: null,
    action_label: "Review"
  };

  container.innerHTML = `
    <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:12px;">
      <div>
        <div class="nba-title">⚡ NEXT BEST ACTION: ${nba.recommended_step}</div>
        <div class="nba-impact">Expected Impact: ${nba.expected_impact}</div>
      </div>
      ${nba.action_endpoint ? `
        <button class="btn btn-primary btn-sm" onclick="executeNbaAction('${nba.action_endpoint}', ${order.id})">
          ${nba.action_label} ➔
        </button>
      ` : ''}
    </div>
  `;
}

async function executeNbaAction(endpoint, orderId) {
  try {
    await API.post(endpoint);
    showToast("Action executed successfully!", "success");
    closeOrderDetailModal();
    loadOrders();
  } catch (error) {
    showToast("Execution failed: " + (error?.message || error), "error");
  }
}

function renderDecisionIntelligence(order) {
  const container = document.getElementById("modal-intel-container");
  if (!container) return;

  const breakdown = order.priority_breakdown || {
    due_urgency_score: 25,
    customer_tier_score: 20,
    shortage_risk_score: 15,
    bottleneck_score: 10,
    total_priority_score: order.priority_score || 70,
    explanation: "Priority computed from due urgency, customer tier, and warehouse bottleneck factors."
  };

  container.innerHTML = `
    <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;">
      <h4 style="font-size:13px;font-weight:700;color:#ffffff;margin:0;">Dynamic Priority Breakdown (Score: ${breakdown.total_priority_score}/100)</h4>
      <span style="font-size:11px;color:#93c5fd;font-family:var(--font-mono);">Explainable Rule Matrix</span>
    </div>
    
    <div style="display:grid;grid-template-columns: repeat(4, 1fr);gap:8px;margin-bottom:12px;text-align:center;">
      <div style="background:var(--bg-surface-elevated);padding:8px;border-radius:6px;border:1px solid var(--border-subtle);">
        <div style="font-size:10.5px;color:var(--text-muted);">Due Urgency</div>
        <div style="font-size:15px;font-weight:800;color:#60a5fa;">+${breakdown.due_urgency_score}</div>
      </div>
      <div style="background:var(--bg-surface-elevated);padding:8px;border-radius:6px;border:1px solid var(--border-subtle);">
        <div style="font-size:10.5px;color:var(--text-muted);">Customer Tier</div>
        <div style="font-size:15px;font-weight:800;color:#34d399;">+${breakdown.customer_tier_score}</div>
      </div>
      <div style="background:var(--bg-surface-elevated);padding:8px;border-radius:6px;border:1px solid var(--border-subtle);">
        <div style="font-size:10.5px;color:var(--text-muted);">Shortage Risk</div>
        <div style="font-size:15px;font-weight:800;color:#fbbf24;">+${breakdown.shortage_risk_score}</div>
      </div>
      <div style="background:var(--bg-surface-elevated);padding:8px;border-radius:6px;border:1px solid var(--border-subtle);">
        <div style="font-size:10.5px;color:var(--text-muted);">Bottleneck Bias</div>
        <div style="font-size:15px;font-weight:800;color:#a78bfa;">+${breakdown.bottleneck_score}</div>
      </div>
    </div>

    <div style="font-size:12px;color:var(--text-secondary);background:rgba(0,0,0,0.25);padding:8px 12px;border-radius:6px;">
      💡 <strong>Rationale:</strong> ${breakdown.explanation}
    </div>
  `;
}

function renderDecisionImpact(order) {
  const container = document.getElementById("modal-impact-container");
  if (!container) return;

  const impact = order.decision_impact || {
    before_status: "CREATED",
    after_status: order.status,
    sla_risk_delta: "-45% Risk",
    cycle_time_saved: "35 mins",
    summary: "Immediate stock reservation secures order against buffer exhaustion."
  };

  container.innerHTML = `
    <div style="background:rgba(59,130,246,0.06);border:1px solid rgba(59,130,246,0.2);border-radius:8px;padding:12px 14px;">
      <div style="font-size:11px;font-weight:700;color:#93c5fd;text-transform:uppercase;margin-bottom:6px;">Decision Impact Summary</div>
      <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;font-size:12.5px;">
        <span style="color:#ffffff;">${impact.summary}</span>
        <span style="font-family:var(--font-mono);color:#34d399;font-weight:700;white-space:nowrap;">⏱ ${impact.cycle_time_saved} saved</span>
      </div>
    </div>
  `;
}

function renderPickingRoute(order) {
  const container = document.getElementById("modal-picking-route-container");
  if (!container) return;

  if (!order.picking_route || order.picking_route.length === 0) {
    container.innerHTML = "";
    return;
  }

  const route = order.picking_route;
  container.innerHTML = `
    <div style="background:var(--bg-surface);border:1px solid var(--border-medium);border-radius:8px;padding:12px;">
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:8px;">
        <h4 style="font-size:12.5px;font-weight:700;color:#ffffff;margin:0;">🗺 Optimized Pick-Path Route</h4>
        <span style="font-size:11px;color:#34d399;font-family:var(--font-mono);">Est. Travel: ${order.estimated_pick_time_mins || 6} mins</span>
      </div>
      <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
        ${route.map((node, i) => `
          <div style="display:flex;align-items:center;gap:6px;">
            <div style="background:var(--bg-surface-elevated);border:1px solid var(--border-subtle);padding:4px 8px;border-radius:6px;font-size:11.5px;">
              <span style="color:var(--text-muted);font-size:10px;">#${i+1}</span>
              <strong style="color:#60a5fa;">${node.location}</strong> (${node.sku})
            </div>
            ${i < route.length - 1 ? `<span style="color:var(--text-dim);">➔</span>` : ''}
          </div>
        `).join("")}
      </div>
    </div>
  `;
}

function renderOrderItems(items) {
  const tbody = document.getElementById("modal-items-body");
  if (!tbody) return;

  if (!items || items.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" style="text-align:center;color:var(--text-muted);padding:14px;">No items attached.</td></tr>`;
    return;
  }

  tbody.innerHTML = items.map(it => {
    const isFull = it.allocated_quantity >= it.quantity;
    return `
      <tr>
        <td><span class="cell-code">${it.sku}</span></td>
        <td><span style="color:#ffffff;">${it.product_name}</span></td>
        <td><span class="location-chip">📍 ${it.location}</span></td>
        <td><strong style="color:#ffffff;">${it.quantity}</strong></td>
        <td><span style="color:${isFull ? '#34d399' : '#f59e0b'};font-weight:700;">${it.allocated_quantity}</span></td>
        <td><span style="color:var(--text-secondary);font-family:var(--font-mono);">${it.available_stock}</span></td>
      </tr>
    `;
  }).join("");
}

function renderOrderExceptions(exceptions) {
  const container = document.getElementById("modal-exceptions-container");
  if (!container) return;

  if (!exceptions || exceptions.length === 0) {
    container.style.display = "none";
    return;
  }

  container.style.display = "block";
  container.innerHTML = `
    <h4 style="font-size:13px;font-weight:700;color:#f87171;margin-bottom:8px;">⚠️ Active Exception on this Order</h4>
    <div style="background:rgba(239,68,68,0.08);border:1px solid rgba(239,68,68,0.3);border-radius:8px;padding:12px;">
      ${exceptions.map(exc => `
        <div style="display:flex;align-items:center;justify-content:space-between;font-size:12.5px;">
          <div>
            <span style="font-weight:700;color:#f87171;">[${exc.exception_type}]</span>
            <span style="color:#ffffff;margin-left:6px;">${exc.description}</span>
          </div>
          <span class="badge badge-urgent">${exc.severity}</span>
        </div>
      `).join("")}
    </div>
  `;
}

function renderOrderTimeline(order) {
  const container = document.getElementById("modal-timeline-container");
  if (!container) return;

  const timeline = order.timeline || [
    { time: formatDate(order.created_at), text: `Order created for customer ${order.customer_name}` },
    { time: formatDate(order.updated_at || order.created_at), text: `Decision Engine evaluated state: ${order.status}` }
  ];

  container.innerHTML = timeline.map(node => `
    <div class="timeline-v2-node">
      <span class="timeline-v2-time">${node.time}</span>
      <span class="timeline-v2-desc">${node.text}</span>
    </div>
  `).join("");
}

function renderModalFooterActions(order) {
  const footer = document.getElementById("modal-order-footer");
  if (!footer) return;

  const canAllocate = ["CREATED", "ON_HOLD", "AT_RISK", "PARTIALLY_ALLOCATED"].includes(order.status);
  const canAdvance = ["ALLOCATED", "PICKING", "PACKING", "QUALITY_CHECK", "READY_FOR_DISPATCH"].includes(order.status);

  footer.innerHTML = `
    <button class="btn btn-secondary btn-sm" onclick="closeOrderDetailModal()">Close</button>
    ${canAllocate ? `
      <button class="btn btn-primary btn-sm" onclick="quickAllocateOrder(${order.id}); closeOrderDetailModal();">
        ⚡ Run Smart Allocation
      </button>
    ` : ''}
    ${canAdvance ? `
      <button class="btn btn-success btn-sm" onclick="quickAdvanceOrder(${order.id}); closeOrderDetailModal();">
        Advance to Next Stage ➔
      </button>
    ` : ''}
  `;
}

// --- Multi-Item Create Order Modal Setup ---
async function openCreateOrderModal() {
  const modal = document.getElementById("create-order-modal");
  const alertBox = document.getElementById("empty-inventory-alert");
  const itemsContainer = document.getElementById("multi-items-container");
  const submitBtn = document.getElementById("btn-create-order-submit");

  if (!modal) return;

  try {
    availableInventory = await API.get("/api/inventory");

    if (!availableInventory || availableInventory.length === 0) {
      if (alertBox) alertBox.style.display = "block";
      if (itemsContainer) itemsContainer.innerHTML = "";
      if (submitBtn) submitBtn.disabled = true;
    } else {
      if (alertBox) alertBox.style.display = "none";
      if (itemsContainer) {
        itemsContainer.innerHTML = "";
        addOrderItemRow(); // add initial item row
      }
      if (submitBtn) submitBtn.disabled = false;
    }

    modal.classList.add("active");
  } catch (error) {
    showToast("Error loading inventory items: " + (error?.message || error), "error");
  }
}

function addOrderItemRow() {
  const container = document.getElementById("multi-items-container");
  if (!container) return;

  const row = document.createElement("div");
  row.className = "order-item-row";

  row.innerHTML = `
    <select class="form-control item-sku-select" onchange="updateOrderSummary()" style="flex:3;">
      <option value="">-- Select Product Item --</option>
      ${availableInventory.map(inv => `
        <option value="${inv.id}" data-price="${inv.price}" data-avail="${inv.available_stock}" data-sku="${inv.sku}" data-name="${inv.product_name.replace(/"/g, '&quot;')}">
          ${inv.sku} — ${inv.product_name} (Avail: ${inv.available_stock} | ${formatCurrency(inv.price)})
        </option>
      `).join("")}
    </select>
    <input type="number" class="form-control item-qty-input" value="1" min="1" max="1000" placeholder="Qty" oninput="updateOrderSummary()" style="flex:1;min-width:70px;">
    <button type="button" class="btn-remove-item" onclick="removeOrderItemRow(this)" title="Remove product">✕</button>
  `;

  container.appendChild(row);
  updateOrderSummary();
}

function removeOrderItemRow(btn) {
  const container = document.getElementById("multi-items-container");
  const rows = container.querySelectorAll(".order-item-row");
  if (rows.length > 1) {
    btn.closest(".order-item-row").remove();
  } else {
    // If only one row, reset it
    const row = rows[0];
    row.querySelector(".item-sku-select").value = "";
    row.querySelector(".item-qty-input").value = "1";
  }
  updateOrderSummary();
}

function updateOrderSummary() {
  const container = document.getElementById("multi-items-container");
  if (!container) return;

  const rows = container.querySelectorAll(".order-item-row");
  let totalUnits = 0;
  let totalPrice = 0.0;
  let validSkuCount = 0;

  rows.forEach(r => {
    const sel = r.querySelector(".item-sku-select");
    const qtyInput = r.querySelector(".item-qty-input");

    const invId = sel?.value;
    const qty = parseInt(qtyInput?.value || "0");
    const opt = sel?.selectedOptions[0];

    if (invId && qty > 0 && opt) {
      const price = parseFloat(opt.dataset.price || "0");
      totalUnits += qty;
      totalPrice += (price * qty);
      validSkuCount++;
    }
  });

  const qtyEl = document.getElementById("summary-total-qty");
  const priceEl = document.getElementById("summary-total-price");

  if (qtyEl) qtyEl.textContent = `${totalUnits} unit(s) (${validSkuCount} SKU${validSkuCount !== 1 ? 's' : ''})`;
  if (priceEl) priceEl.textContent = formatCurrency(totalPrice);
}

function closeCreateOrderModal() {
  const modal = document.getElementById("create-order-modal");
  if (modal) modal.classList.remove("active");
}

async function submitCreateOrder(e) {
  e.preventDefault();

  const custNameInput = document.getElementById("new-cust-name");
  const priorityInput = document.getElementById("new-order-priority");
  const dueHoursInput = document.getElementById("new-order-due-hours");
  const notesInput = document.getElementById("new-order-notes");
  const submitBtn = document.getElementById("btn-create-order-submit");

  const custName = custNameInput?.value?.trim() || "";
  const priority = priorityInput?.value || "NORMAL";
  const dueHours = parseInt(dueHoursInput?.value || "6");
  const notes = notesInput?.value?.trim() || "";

  if (!custName) {
    showToast("Customer name is required.", "error");
    if (custNameInput) custNameInput.focus();
    return;
  }

  // Collect multi-items
  const rows = document.querySelectorAll("#multi-items-container .order-item-row");
  const itemsMap = new Map();

  for (const r of rows) {
    const sel = r.querySelector(".item-sku-select");
    const qtyInput = r.querySelector(".item-qty-input");

    const invIdVal = sel?.value;
    const qty = parseInt(qtyInput?.value || "0");

    if (!invIdVal) {
      showToast("Please select a product for all order item rows.", "error");
      return;
    }

    if (isNaN(qty) || qty <= 0) {
      showToast("Item quantity must be at least 1 unit.", "error");
      return;
    }

    const invId = parseInt(invIdVal);
    if (itemsMap.has(invId)) {
      itemsMap.set(invId, itemsMap.get(invId) + qty);
    } else {
      itemsMap.set(invId, qty);
    }
  }

  if (itemsMap.size === 0) {
    showToast("Please add at least one product item to the order.", "error");
    return;
  }

  const items = Array.from(itemsMap.entries()).map(([invId, qty]) => ({
    inventory_id: invId,
    quantity: qty
  }));

  const dueDate = new Date(Date.now() + dueHours * 3600 * 1000).toISOString();
  const orderNum = "ORD-" + Math.floor(1000 + Math.random() * 9000);

  const payload = {
    order_number: orderNum,
    customer_name: custName,
    priority: priority,
    due_date: dueDate,
    notes: notes || null,
    items: items
  };

  try {
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.textContent = "Evaluating Decision...";
    }

    const createdOrder = await API.post("/api/orders", payload);
    
    closeCreateOrderModal();
    showToast(`Order ${createdOrder.order_number} created & evaluated!`, "success");

    // Reset form
    if (custNameInput) custNameInput.value = "";
    if (notesInput) notesInput.value = "";

    // Show Explainable Evaluation Popup Modal
    showOrderEvaluationModal(createdOrder);

    // Refresh orders list
    await loadOrders();

  } catch (error) {
    const errorMsg = error?.message || error?.detail || "Unable to create order.";
    showToast("Unable to create order: " + errorMsg, "error");
  } finally {
    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.textContent = "Create & Evaluate Order";
    }
  }
}

// --- Order Evaluation Popup Modal ---
function showOrderEvaluationModal(order) {
  const modal = document.getElementById("order-eval-result-modal");
  const body = document.getElementById("eval-modal-body");
  const title = document.getElementById("eval-modal-title");
  const sub = document.getElementById("eval-modal-subtitle");
  const viewBtn = document.getElementById("btn-eval-view-details");

  if (!modal || !body) return;

  if (title) title.textContent = `Order ${order.order_number} Evaluated`;
  if (sub) sub.textContent = `Customer: ${order.customer_name} | Priority: ${order.priority} (Score: ${order.priority_score}/100)`;

  const items = order.items || [];
  const totalReq = items.reduce((acc, it) => acc + it.quantity, 0);
  const totalAlloc = items.reduce((acc, it) => acc + (it.allocated_quantity || 0), 0);
  const shortage = Math.max(0, totalReq - totalAlloc);

  let statusBadge = getStatusBadge(order.status);
  let decisionTitle = order.smart_decision || (totalAlloc >= totalReq ? "FULL_ALLOCATION" : totalAlloc > 0 ? "PARTIAL_ALLOCATION_EXPEDITE" : "STOCKOUT_HOLD");

  // Determine Explainable Reasoning
  let situationText = `Customer ordered ${totalReq} unit(s) across ${items.length} SKU(s).`;
  let analysisText = "";
  let decisionText = "";
  let impactText = "";

  if (totalAlloc >= totalReq) {
    analysisText = `All required line items have sufficient available stock in storage bins.`;
    decisionText = `Allocated full required quantity (${totalAlloc}/${totalReq} units). Status moved to ALLOCATED.`;
    impactText = `Order is 100% secured and queued for physical picking wave release.`;
  } else if (totalAlloc > 0) {
    analysisText = `Partial stock available. Detected shortage of ${shortage} unit(s) on selected line items.`;
    decisionText = `Allocated ${totalAlloc} available units immediately to minimize lead time. Restock recommendation generated for ${shortage} units.`;
    impactText = `Enables picking progress while preventing complete fulfillment stoppage.`;
  } else {
    analysisText = `Storage bins have 0 available units (Total stockout on required SKUs).`;
    decisionText = `Order held in ${order.status} state. Automated replenishment PO recommendations generated.`;
    impactText = `Protects operations from picking deadlocks and alerts procurement.`;
  }

  body.innerHTML = `
    <!-- Top Summary Banner -->
    <div style="display:flex;align-items:center;justify-content:space-between;background:var(--bg-surface-elevated);padding:14px;border-radius:10px;border:1px solid var(--border-subtle);">
      <div>
        <div style="font-size:11px;color:var(--text-muted);text-transform:uppercase;">Decision Result</div>
        <div style="font-size:15px;font-weight:800;color:#ffffff;margin-top:2px;">${decisionTitle.replace(/_/g, ' ')}</div>
      </div>
      <div>
        ${statusBadge}
      </div>
    </div>

    <!-- Allocation Metrics Grid -->
    <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;text-align:center;">
      <div style="background:var(--bg-surface);padding:10px;border-radius:8px;border:1px solid var(--border-subtle);">
        <div style="font-size:11px;color:var(--text-muted);">Required Units</div>
        <div style="font-size:18px;font-weight:800;color:#ffffff;">${totalReq}</div>
      </div>
      <div style="background:var(--bg-surface);padding:10px;border-radius:8px;border:1px solid var(--border-subtle);">
        <div style="font-size:11px;color:var(--text-muted);">Allocated Units</div>
        <div style="font-size:18px;font-weight:800;color:${totalAlloc >= totalReq ? '#10b981' : '#f59e0b'};">${totalAlloc}</div>
      </div>
      <div style="background:var(--bg-surface);padding:10px;border-radius:8px;border:1px solid var(--border-subtle);">
        <div style="font-size:11px;color:var(--text-muted);">Shortage</div>
        <div style="font-size:18px;font-weight:800;color:${shortage > 0 ? '#ef4444' : '#10b981'};">${shortage}</div>
      </div>
    </div>

    <!-- Explainable 4-Step Intelligence -->
    <div style="display:flex;flex-direction:column;gap:8px;margin-top:4px;">
      <div class="action-flow-step situation" style="padding:8px 12px;background:rgba(59,130,246,0.08);border-left:3px solid #3b82f6;border-radius:6px;">
        <span class="flow-label blue" style="font-size:10.5px;font-weight:700;color:#93c5fd;display:block;margin-bottom:2px;">1. Situation</span>
        <span style="font-size:12.5px;color:#ffffff;">${situationText}</span>
      </div>

      <div class="action-flow-step analysis" style="padding:8px 12px;background:rgba(168,85,247,0.08);border-left:3px solid #a855f7;border-radius:6px;">
        <span class="flow-label purple" style="font-size:10.5px;font-weight:700;color:#d8b4fe;display:block;margin-bottom:2px;">2. Analysis</span>
        <span style="font-size:12.5px;color:#e2e8f0;">${analysisText}</span>
      </div>

      <div class="action-flow-step decision" style="padding:8px 12px;background:rgba(16,185,129,0.08);border-left:3px solid #10b981;border-radius:6px;">
        <span class="flow-label green" style="font-size:10.5px;font-weight:700;color:#6ee7b7;display:block;margin-bottom:2px;">3. Decision</span>
        <span style="font-size:12.5px;color:#ffffff;font-weight:600;">${decisionText}</span>
      </div>

      <div class="action-flow-step impact" style="padding:8px 12px;background:rgba(245,158,11,0.08);border-left:3px solid #f59e0b;border-radius:6px;">
        <span class="flow-label amber" style="font-size:10.5px;font-weight:700;color:#fde68a;display:block;margin-bottom:2px;">4. Expected Impact</span>
        <span style="font-size:12.5px;color:#fde68a;">${impactText}</span>
      </div>
    </div>
  `;

  if (viewBtn) {
    viewBtn.onclick = () => {
      closeOrderEvalResultModal();
      openOrderDetailModal(order.id);
    };
  }

  modal.classList.add("active");
}

function closeOrderEvalResultModal() {
  const modal = document.getElementById("order-eval-result-modal");
  if (modal) modal.classList.remove("active");
}

document.addEventListener("DOMContentLoaded", () => {
  loadOrders();
});
