/**
 * WarehouseIQ Operations & Kanban Board Controller
 */

async function loadOperations() {
  try {
    const [kanban, bottleneck] = await Promise.all([
      API.get("/api/operations/kanban"),
      API.get("/api/operations/bottleneck-diagnostics")
    ]);

    renderBottleneckHeader(bottleneck);
    renderKanbanBoard(kanban, bottleneck.current_bottleneck);

  } catch (error) {
    showToast("Failed to load operations data: " + error.message, "error");
  }
}

function renderBottleneckHeader(b) {
  const isHealthy = (!b.current_bottleneck || b.current_bottleneck === "NONE" || b.severity === "HEALTHY");
  
  if (isHealthy) {
    document.getElementById("op-bottleneck-title").textContent = "Fulfillment Pipeline: Balanced & Clear";
    document.getElementById("op-bottleneck-desc").textContent = "No active stage backlogs detected. Workflow queues are balanced.";
    const badgeContainer = document.getElementById("op-bottleneck-badge");
    if (badgeContainer) {
      badgeContainer.innerHTML = `<span class="badge badge-healthy">Pipeline Clear</span>`;
    }
  } else {
    document.getElementById("op-bottleneck-title").textContent = `Fulfillment Bottleneck: ${b.current_bottleneck.replace(/_/g, ' ')}`;
    document.getElementById("op-bottleneck-desc").textContent = b.recommendation;
    const badgeContainer = document.getElementById("op-bottleneck-badge");
    if (badgeContainer) {
      badgeContainer.innerHTML = `
        <span class="badge ${b.severity === 'CRITICAL' ? 'badge-urgent' : b.severity === 'WARNING' ? 'badge-high' : 'badge-healthy'}">
          ${b.severity} Backlog
        </span>
      `;
    }
  }
}

function renderKanbanBoard(columns, bottleneckStage) {
  const container = document.getElementById("kanban-board-container");
  if (!container) return;

  container.innerHTML = columns.map(col => {
    const isBottleneck = (col.stage === bottleneckStage && col.count > 2);

    return `
      <div class="kanban-column" style="${isBottleneck ? 'border-color:var(--danger);' : ''}">
        <div class="kanban-column-header">
          <div class="kanban-column-title">
            <span>${col.title}</span>
            ${isBottleneck ? '<span style="font-size:10px;color:#f87171;font-weight:700;">⚠ BOTTLENECK</span>' : ''}
          </div>
          <span class="kanban-counter" style="${isBottleneck ? 'background:var(--danger-bg);color:var(--danger);' : ''}">
            ${col.count}
          </span>
        </div>

        <div class="kanban-cards-wrap">
          ${col.cards.length === 0 ? `
            <div style="text-align:center;padding:24px 10px;color:var(--text-dim);font-size:12px;">
              No orders in this stage
            </div>
          ` : col.cards.map(c => renderKanbanCard(c, col.stage)).join("")}
        </div>
      </div>
    `;
  }).join("");
}

function renderKanbanCard(c, stage) {
  const nextLabels = {
    CREATED: "Allocate Stock",
    ALLOCATED: "Start Picking ➔",
    PICKING: "Move to Packing ➔",
    PACKING: "Send to QC ➔",
    QUALITY_CHECK: "Pass QC & Ready ➔",
    READY_FOR_DISPATCH: "Dispatch Carrier ➔",
    DISPATCHED: "Completed"
  };

  const btnLabel = nextLabels[stage] || "Advance ➔";
  const isDispatched = (stage === "DISPATCHED");

  return `
    <div class="kanban-card ${c.has_exception ? 'has-exception' : ''}" onclick="event.stopPropagation();">
      <div class="kanban-card-top">
        <span class="cell-code" style="font-size:12.5px;">${c.order_number}</span>
        ${getPriorityBadge(c.priority)}
      </div>

      <div class="kanban-card-cust">${c.customer_name}</div>

      <div class="kanban-card-meta">
        <span>${c.total_items} items</span>
        <span style="color:#34d399;font-weight:600;">${formatCurrency(c.total_amount)}</span>
      </div>

      ${c.locations && c.locations.length > 0 ? `
        <div style="display:flex;align-items:center;gap:4px;flex-wrap:wrap;margin-top:2px;">
          ${c.locations.map(loc => `<span class="location-chip">📍 ${loc}</span>`).join("")}
        </div>
      ` : ''}

      ${c.has_exception ? `
        <div style="background:var(--danger-bg);border:1px solid rgba(239,68,68,0.3);border-radius:4px;padding:6px;font-size:11px;color:#f87171;">
          <strong>⚠ Exception Blocking:</strong> ${c.exception_summary}
        </div>
      ` : ''}

      <div class="kanban-card-actions">
        ${isDispatched ? `
          <span style="font-size:11px;color:#34d399;font-weight:700;">✓ FULFILLED</span>
        ` : c.has_exception ? `
          <a href="exceptions.html" class="btn btn-outline-danger btn-xs">Resolve Exception ➔</a>
        ` : `
          <button class="btn btn-primary btn-xs" onclick="advanceKanbanOrder(${c.id})">
            ${btnLabel}
          </button>
        `}
      </div>
    </div>
  `;
}

async function advanceKanbanOrder(orderId) {
  try {
    const res = await API.post(`/api/operations/advance-stage/${orderId}`);
    showToast(res.message, "success");
    loadOperations();
  } catch (error) {
    showToast("Stage advance blocked: " + error.message, "error");
  }
}

async function togglePickQueueModal() {
  const modal = document.getElementById("pick-queue-modal");
  if (modal.classList.contains("active")) {
    modal.classList.remove("active");
  } else {
    try {
      const queue = await API.get("/api/operations/picking-queue");
      const listContainer = document.getElementById("pick-queue-list");
      
      if (!queue || queue.length === 0) {
        listContainer.innerHTML = `<div style="text-align:center;padding:24px;color:var(--text-muted);">No allocated orders currently waiting in the picking queue.</div>`;
      } else {
        listContainer.innerHTML = queue.map(q => {
          const route = q.picking_route;
          const hasRoute = route && route.picking_sequence && route.picking_sequence.length > 0;

          return `
            <div style="background:var(--bg-surface-elevated);border:1px solid var(--border-medium);border-radius:10px;padding:14px;display:flex;flex-direction:column;gap:10px;">
              <div style="display:flex;align-items:center;justify-content:space-between;">
                <div style="display:flex;align-items:center;gap:10px;">
                  <div style="width:28px;height:28px;border-radius:50%;background:rgba(59,130,246,0.2);color:#60a5fa;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:12px;">
                    #${q.suggested_sequence}
                  </div>
                  <div>
                    <span class="cell-code">${q.order_number}</span>
                    <span style="font-size:12px;color:var(--text-secondary);margin-left:6px;">${q.customer_name}</span>
                  </div>
                </div>

                <div style="display:flex;align-items:center;gap:8px;">
                  ${getPriorityBadge(q.priority)}
                  <span style="font-size:11px;font-family:var(--font-mono);color:#93c5fd;">Score: ${q.priority_score}</span>
                </div>
              </div>

              <!-- Picking Route & Optimization Metrics -->
              <div style="background:rgba(15,23,42,0.6);border:1px solid rgba(255,255,255,0.06);border-radius:8px;padding:10px;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;">
                <div>
                  <div style="font-size:11px;color:var(--text-muted);text-transform:uppercase;font-weight:700;">Serpentine Aisle Route</div>
                  <div style="font-size:13px;color:#ffffff;font-family:var(--font-mono);margin-top:2px;">
                    ${hasRoute ? route.picking_sequence.map(bin => `<span class="location-chip">📍 ${bin}</span>`).join(' ➔ ') : q.route_preview}
                  </div>
                </div>

                ${hasRoute ? `
                  <div style="display:flex;align-items:center;gap:10px;font-size:11.5px;">
                    <span style="background:rgba(16,185,129,0.15);color:#34d399;padding:3px 8px;border-radius:4px;font-weight:700;">
                      ✓ ${route.distance_saved_meters}m saved (${route.distance_saved_percentage}%)
                    </span>
                    <span style="color:var(--text-secondary);">
                      ⏱ <strong>${route.estimated_pick_time_minutes} min</strong>
                    </span>
                  </div>
                ` : ''}
              </div>

              <div style="display:flex;align-items:center;justify-content:space-between;border-top:1px solid rgba(255,255,255,0.05);padding-top:8px;">
                <span style="font-size:11.5px;color:var(--text-muted);">${q.item_count} items to pick • Heavy items first (Zone A/B)</span>
                <button class="btn btn-primary btn-xs" onclick="advanceKanbanOrder(${q.order_id}); togglePickQueueModal();">
                  Start Picking Wave ➔
                </button>
              </div>
            </div>
          `;
        }).join("");
      }

      modal.classList.add("active");
    } catch (e) {
      showToast("Error loading picking queue: " + e.message, "error");
    }
  }
}

document.addEventListener("DOMContentLoaded", loadOperations);

