/**
 * WarehouseIQ — Command Center Dashboard Logic
 */

let dashboardRefreshInterval = null;

async function loadDashboard() {
  try {
    const stats = await API.get("/api/dashboard/stats");
    renderKPIs(stats);
    renderHealthScore(stats.health_score);
    renderFulfillmentPipeline();
    await renderSmartActions();
    await renderWarehouseMap();
    await renderActivityFeed();
  } catch (error) {
    console.error("Dashboard Load Error:", error);
    showToast("Failed to load dashboard metrics: " + error.message, "error");
  }
}

function renderKPIs(stats) {
  // KPI Cards
  document.getElementById("kpi-total-orders").textContent = stats.total_orders;
  document.getElementById("kpi-pending-orders").textContent = `${stats.pending_orders} pending fulfillment`;
  document.getElementById("kpi-at-risk").textContent = stats.orders_at_risk;
  document.getElementById("kpi-low-stock").textContent = stats.low_stock_count;
  document.getElementById("kpi-out-of-stock").textContent = `${stats.out_of_stock_count} out of stock`;
  document.getElementById("kpi-fulfillment-rate").textContent = `${stats.fulfillment_rate}%`;
  document.getElementById("kpi-ready-dispatch").textContent = `${stats.orders_ready_dispatch} ready for dispatch`;

  // Topbar summary chips
  const ordSummary = document.getElementById("summary-orders-count");
  if (ordSummary) ordSummary.textContent = stats.total_orders;
  const skuSummary = document.getElementById("summary-skus-count");
  if (skuSummary) skuSummary.textContent = (stats.healthy_stock_count + stats.low_stock_count + stats.out_of_stock_count);
  const excSummary = document.getElementById("summary-exceptions-count");
  if (excSummary) excSummary.textContent = stats.open_exceptions_count;

  // Sidebar badges
  const ordBadge = document.getElementById("sidebar-orders-badge");
  if (ordBadge) ordBadge.textContent = stats.pending_orders;
  const stockBadge = document.getElementById("sidebar-stock-badge");
  if (stockBadge) stockBadge.textContent = stats.low_stock_count + stats.out_of_stock_count;
  const excBadge = document.getElementById("sidebar-exceptions-badge");
  if (excBadge) excBadge.textContent = stats.open_exceptions_count;
}

function renderHealthScore(health) {
  if (!health) return;

  const scoreEl = document.getElementById("health-score-num");
  const badgeEl = document.getElementById("health-status-badge");
  const recEl = document.getElementById("health-rec-text");
  const breakdownContainer = document.getElementById("health-breakdown-container");

  const isNoData = (!health.status || health.status === "NO DATA" || health.overall_score === 0);

  if (scoreEl) {
    scoreEl.textContent = isNoData ? "--" : health.overall_score;
  }

  if (badgeEl) {
    badgeEl.textContent = isNoData ? "NO DATA" : health.status;
    badgeEl.className = "badge";
    if (isNoData) {
      badgeEl.classList.add("badge-low");
    } else if (health.overall_score >= 80) {
      badgeEl.classList.add("badge-healthy");
    } else if (health.overall_score >= 60) {
      badgeEl.classList.add("badge-high");
    } else {
      badgeEl.classList.add("badge-urgent");
    }
  }

  if (recEl) {
    recEl.textContent = health.primary_recommendation || health.recommendation || "No operational data yet. Add inventory and orders to begin operations.";
  }

  if (breakdownContainer && health.components) {
    const comps = Array.isArray(health.components) ? health.components : Object.entries(health.components).map(([k, v]) => ({
      name: k.replace(/_/g, ' ').toUpperCase(),
      score: v.score,
      weight: v.weight,
      detail: v.detail
    }));

    breakdownContainer.innerHTML = comps.map(comp => `
      <div class="health-bar-row">
        <div class="health-bar-labels">
          <span>${comp.name} (Weight: ${comp.weight}%)</span>
          <strong>${comp.score}%</strong>
        </div>
        <div class="health-bar-track">
          <div class="health-bar-fill" style="width: ${comp.score}%; background: ${comp.score < 50 ? 'var(--danger)' : comp.score < 75 ? 'var(--warning)' : 'var(--success)'};"></div>
        </div>
      </div>
    `).join('');
  }
}

async function renderFulfillmentPipeline() {
  try {
    const orders = await API.get("/api/orders");
    const bottleneck = await API.get("/api/dashboard/bottleneck");

    const counts = {
      CREATED: 0,
      ALLOCATED: 0,
      PICKING: 0,
      PACKING: 0,
      QUALITY_CHECK: 0,
      READY_FOR_DISPATCH: 0,
      DISPATCHED: 0
    };

    orders.forEach(o => {
      if (counts[o.status] !== undefined) counts[o.status]++;
    });

    const pipelineContainer = document.getElementById("pipeline-track-container");
    if (pipelineContainer) {
      const stages = [
        { key: "CREATED", label: "Created" },
        { key: "ALLOCATED", label: "Allocated" },
        { key: "PICKING", label: "Picking" },
        { key: "PACKING", label: "Packing" },
        { key: "QUALITY_CHECK", label: "QC" },
        { key: "READY_FOR_DISPATCH", label: "Ready" },
        { key: "DISPATCHED", label: "Dispatched" }
      ];

      pipelineContainer.innerHTML = stages.map(s => {
        const isBneck = (s.key === bottleneck.current_bottleneck && bottleneck.severity !== "HEALTHY" && bottleneck.severity !== "NONE");
        return `
          <div class="pipeline-step ${isBneck ? 'bottleneck' : ''}">
            <div class="pipeline-step-top">
              <span class="pipeline-step-name">${s.label}</span>
              ${isBneck ? '<span style="color:#f87171;font-size:10px;font-weight:700;">⚠ BOTTLENECK</span>' : ''}
            </div>
            <div class="pipeline-step-count" style="${isBneck ? 'color:#f87171;' : ''}">${counts[s.key] || 0}</div>
          </div>
        `;
      }).join('');
    }

    const bneckBox = document.getElementById("bottleneck-summary-box");
    const bneckTitle = document.getElementById("bottleneck-summary-title");
    if (bneckBox && bneckTitle) {
      if (!bottleneck.current_bottleneck || bottleneck.current_bottleneck === "NONE" || bottleneck.severity === "HEALTHY") {
        bneckBox.style.borderColor = "rgba(16,185,129,0.3)";
        bneckBox.style.background = "rgba(16,185,129,0.08)";
        bneckBox.style.color = "#34d399";
        bneckTitle.innerHTML = `<strong>Pipeline Clear:</strong> No active workflow backlogs detected.`;
      } else {
        bneckBox.style.borderColor = "rgba(239,68,68,0.3)";
        bneckBox.style.background = "rgba(239,68,68,0.1)";
        bneckBox.style.color = "#f87171";
        bneckTitle.innerHTML = `<strong>${bottleneck.current_bottleneck} Backlog (${bottleneck.severity}):</strong> ${bottleneck.recommendation}`;
      }
    }
  } catch (e) {
    console.error("Pipeline render error:", e);
  }
}

async function renderSmartActions() {
  const container = document.getElementById("smart-actions-container");
  if (!container) return;

  try {
    const actions = await API.get("/api/dashboard/smart-actions");
    if (!actions || actions.length === 0) {
      container.innerHTML = `
        <div style="grid-column: 1 / -1; padding: 28px; text-align: center; color: var(--text-muted); background: var(--bg-surface); border-radius: var(--radius-lg); border: 1px dashed var(--border-subtle);">
          <div style="font-size:20px;margin-bottom:6px;">✓</div>
          <div style="font-weight:600;color:var(--text-secondary);font-size:14px;margin-bottom:4px;">No actions currently require attention</div>
          <div style="font-size:12px;">Dynamic operational recommendations will appear automatically as orders and inventory are processed.</div>
        </div>
      `;
      return;
    }

    container.innerHTML = actions.map(act => {
      const sevClass = act.severity === "CRITICAL" ? "critical" : act.severity === "HIGH" ? "warning" : "info";
      
      let actionBtn = "";
      if (act.action_type === "ALLOCATE" && act.payload && act.payload.order_id) {
        actionBtn = `<button class="btn btn-primary btn-sm" onclick="executeSmartAction('ALLOCATE', ${act.payload.order_id}, '${act.title}')">⚡ Allocate Stock</button>`;
      } else if (act.action_type === "REORDER") {
        actionBtn = `<a href="inventory.html" class="btn btn-warning btn-sm">📦 View Reorders</a>`;
      } else if (act.action_type === "RESOLVE") {
        actionBtn = `<a href="exceptions.html" class="btn btn-danger btn-sm">🚨 Resolve Exception</a>`;
      } else {
        actionBtn = `<a href="operations.html" class="btn btn-secondary btn-sm">➔ View Operations</a>`;
      }

      return `
        <div class="action-card ${sevClass}">
          <div class="action-card-top">
            <div>
              <span class="badge ${act.severity === 'CRITICAL' ? 'badge-urgent' : act.severity === 'HIGH' ? 'badge-high' : 'badge-normal'}">${act.severity}</span>
              <span style="font-size:11px;color:var(--text-muted);margin-left:6px;">${act.category}</span>
            </div>
            <span style="font-size:11px;font-family:var(--font-mono);color:#93c5fd;">#${act.id}</span>
          </div>

          <h4 class="action-card-title">${act.title}</h4>

          <!-- 5-Step Explainability Structure -->
          <div style="display:flex;flex-direction:column;gap:6px;margin:6px 0;">
            ${act.situation ? `
              <div class="action-flow-step situation">
                <span class="flow-label blue">1. Situation</span>
                <span style="color:#ffffff;">${act.situation}</span>
              </div>
            ` : ''}

            ${act.analysis ? `
              <div class="action-flow-step analysis">
                <span class="flow-label purple">2. Analysis</span>
                <span style="color:#cbd5e1;">${act.analysis}</span>
              </div>
            ` : ''}

            ${act.decision ? `
              <div class="action-flow-step decision">
                <span class="flow-label green">3. Decision</span>
                <span style="color:#ffffff;font-weight:600;">${act.decision}</span>
              </div>
            ` : ''}

            ${act.impact ? `
              <div class="action-flow-step impact">
                <span class="flow-label amber">4. Expected Impact</span>
                <span style="color:#fde68a;">${act.impact}</span>
              </div>
            ` : ''}
          </div>

          <div class="action-card-footer">
            ${actionBtn}
          </div>
        </div>
      `;
    }).join('');
  } catch (e) {
    console.error("Smart actions render error:", e);
    container.innerHTML = `<div style="color:var(--danger);padding:14px;">Error loading smart actions: ${e.message}</div>`;
  }
}

async function renderWarehouseMap() {
  const container = document.getElementById("warehouse-zone-map-container");
  if (!container) return;

  try {
    const layout = await API.get("/api/inventory/layout");
    
    container.innerHTML = layout.map(zone => `
      <div class="zone-block">
        <div class="zone-header">
          <span class="zone-name">${zone.title || ('Zone ' + zone.zone)}</span>
          <span style="font-size:11px;color:var(--text-muted);">${zone.bins.length} Bins</span>
        </div>

        <div class="zone-bins-wrap">
          ${zone.bins.map(bin => {
            const loc = bin.bin_location || bin.bin_code || 'A-01';
            const status = (bin.status || 'EMPTY').toUpperCase();
            const cls = status === 'HEALTHY' ? 'healthy' : status === 'LOW_STOCK' ? 'low-stock' : status === 'OUT_OF_STOCK' ? 'out-of-stock' : 'empty';
            const label = bin.sku ? `${bin.sku} (${bin.available_stock || 0})` : 'Empty Bin';
            return `
              <div class="bin-cell ${cls}" onclick="openBinDetails('${loc}', '${bin.sku || ''}', '${bin.product_name || ''}', ${bin.stock || 0}, ${bin.reserved || 0}, ${bin.available_stock || 0}, ${bin.reorder_level || 0}, '${status}')" title="${loc}: ${label}">
                <div class="bin-code">${loc}</div>
                <div class="bin-stock">${bin.sku ? (bin.available_stock || 0) : '—'}</div>
              </div>
            `;
          }).join('')}
        </div>
      </div>
    `).join('');
  } catch (e) {
    console.error("Warehouse map render error:", e);
  }
}

function openBinDetails(loc, sku, name, stock, reserved, avail, reorder, status) {
  const modal = document.getElementById("bin-detail-modal");
  const title = document.getElementById("bin-modal-title");
  const body = document.getElementById("bin-modal-body");

  if (!modal || !body) return;

  title.textContent = `Bin Location ${loc}`;

  if (!sku) {
    body.innerHTML = `
      <div style="text-align:center;padding:20px;color:var(--text-muted);">
        <p style="font-size:14px;color:var(--text-primary);font-weight:600;margin-bottom:4px;">Unassigned Bin Location</p>
        <p style="font-size:12px;">This storage slot is currently empty. You can assign a SKU to Location ${loc} from the Inventory page.</p>
        <div style="margin-top:16px;">
          <a href="inventory.html" class="btn btn-primary btn-sm">+ Add SKU to this Bin</a>
        </div>
      </div>
    `;
  } else {
    body.innerHTML = `
      <div style="display:flex;flex-direction:column;gap:12px;">
        <div style="display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid var(--border-subtle);padding-bottom:10px;">
          <div>
            <h4 style="font-size:15px;color:#ffffff;font-weight:700;">${name}</h4>
            <span style="font-size:12px;font-family:var(--font-mono);color:#93c5fd;">${sku}</span>
          </div>
          <span class="badge ${status === 'HEALTHY' ? 'badge-healthy' : status === 'LOW_STOCK' ? 'badge-low-stock' : 'badge-out-of-stock'}">${status}</span>
        </div>

        <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;text-align:center;">
          <div style="background:var(--bg-surface-elevated);padding:10px;border-radius:8px;">
            <div style="font-size:11px;color:var(--text-muted);">Total Physical</div>
            <div style="font-size:18px;font-weight:800;color:#ffffff;">${stock}</div>
          </div>
          <div style="background:var(--bg-surface-elevated);padding:10px;border-radius:8px;">
            <div style="font-size:11px;color:var(--text-muted);">Reserved</div>
            <div style="font-size:18px;font-weight:800;color:#f59e0b;">${reserved}</div>
          </div>
          <div style="background:var(--bg-surface-elevated);padding:10px;border-radius:8px;">
            <div style="font-size:11px;color:var(--text-muted);">Available</div>
            <div style="font-size:18px;font-weight:800;color:#10b981;">${avail}</div>
          </div>
        </div>

        <div style="font-size:12px;color:var(--text-secondary);background:rgba(15,23,42,0.6);padding:10px;border-radius:8px;">
          Reorder Threshold: <strong>${reorder} units</strong>. ${avail <= reorder ? '⚠️ Stock is low or exhausted. Restock recommended.' : '✓ Stock level is sufficient.'}
        </div>
      </div>
    `;
  }

  modal.classList.add("open");
}

function closeBinModal() {
  const modal = document.getElementById("bin-detail-modal");
  if (modal) modal.classList.remove("open");
}

async function renderActivityFeed() {
  const container = document.getElementById("recent-activity-container");
  if (!container) return;

  try {
    const logs = await API.get("/api/dashboard/activity?limit=8");
    if (!logs || logs.length === 0) {
      container.innerHTML = `
        <div style="padding: 24px; text-align: center; color: var(--text-muted); font-size: 13px;">
          No recent activity recorded yet. Activity logs and audit trails will appear as actions occur.
        </div>
      `;
      return;
    }

    container.innerHTML = logs.map(l => {
      const typeIcons = {
        ORDER_CREATED: `<span style="color:#60a5fa;">📦</span>`,
        ALLOCATION: `<span style="color:#34d399;">⚡</span>`,
        STATUS_CHANGE: `<span style="color:#a78bfa;">➔</span>`,
        EXCEPTION_RAISED: `<span style="color:#f87171;">🚨</span>`,
        EXCEPTION_RESOLVED: `<span style="color:#34d399;">✓</span>`,
        REPLENISHMENT: `<span style="color:#fbbf24;">📥</span>`,
        DISPATCH: `<span style="color:#38bdf8;">🚚</span>`,
        SYSTEM_BOOT: `<span style="color:#94a3b8;">⚙️</span>`,
        SIMULATION_EVENT: `<span style="color:#f472b6;">🎮</span>`
      };

      return `
        <div class="activity-item">
          <div class="activity-icon">${typeIcons[l.action_type] || '●'}</div>
          <div class="activity-content">
            <div class="activity-text">${l.description}</div>
            <div class="activity-time">${formatDate(l.created_at)}</div>
          </div>
        </div>
      `;
    }).join('');
  } catch (e) {
    console.error("Activity feed error:", e);
  }
}

async function executeSmartAction(type, orderId, title) {
  if (type === "ALLOCATE") {
    try {
      const res = await API.post(`/api/orders/${orderId}/allocate`);
      showToast(`Allocation completed on ${res.order_number}: ${res.decision}`, "success");
      loadDashboard();
    } catch (e) {
      showToast("Allocation failed: " + e.message, "error");
    }
  }
}

async function triggerSimulation(type) {
  try {
    const res = await API.post(`/api/simulation/${type}`);
    showToast(res.message || "Simulation event executed!", "success");
    loadDashboard();
  } catch (e) {
    showToast("Simulation failed: " + e.message, "error");
  }
}

async function askCopilot(query) {
  const input = document.getElementById("copilot-input");
  if (input) input.value = query;
  await sendCopilotQuery(query);
}

async function handleCopilotSubmit(e) {
  e.preventDefault();
  const input = document.getElementById("copilot-input");
  if (input && input.value.trim()) {
    const q = input.value.trim();
    await sendCopilotQuery(q);
  }
}

async function sendCopilotQuery(query) {
  const box = document.getElementById("copilot-response-box");
  if (!box) return;

  box.innerHTML = `
    <div style="display:flex;align-items:center;gap:8px;color:var(--text-muted);font-size:13px;">
      <span class="pulse-dot"></span>
      <span>Analyzing warehouse database & decision engine...</span>
    </div>
  `;

  try {
    const res = await API.post("/api/copilot/query", { query: query });
    
    let metricsHtml = "";
    if (res.key_metrics && Object.keys(res.key_metrics).length > 0) {
      metricsHtml = `
        <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:10px;">
          ${Object.entries(res.key_metrics).map(([k, v]) => `
            <span style="background:rgba(255,255,255,0.06);border:1px solid rgba(255,255,255,0.1);border-radius:6px;padding:3px 8px;font-size:11.5px;color:#93c5fd;">
              <strong>${k.replace(/_/g, ' ')}:</strong> ${v}
            </span>
          `).join('')}
        </div>
      `;
    }

    box.innerHTML = `
      <div style="font-size:13px;line-height:1.6;color:#ffffff;">
        ${res.answer}
      </div>
      ${metricsHtml}
      <div style="font-size:10.5px;color:var(--text-dim);margin-top:8px;font-family:var(--font-mono);">
        Source: ${res.data_source || 'Explainable Decision Engine'}
      </div>
    `;
  } catch (e) {
    box.innerHTML = `<div style="color:var(--danger);font-size:13px;">Copilot error: ${e.message}</div>`;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  loadDashboard();
  dashboardRefreshInterval = setInterval(loadDashboard, 15000);
});
