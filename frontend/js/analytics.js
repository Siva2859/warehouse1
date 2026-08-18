/**
 * WarehouseIQ Operational Analytics Controller
 */

let stageChart = null;
let priorityChart = null;
let categoryChart = null;
let healthChart = null;

async function loadAnalytics() {
  try {
    const data = await API.get("/api/analytics/summary");

    // Render Metrics with N/A support
    const slaVal = (data.sla_compliance_rate !== null && data.sla_compliance_rate !== undefined) ? `${data.sla_compliance_rate}%` : "N/A";
    const cycleVal = (data.avg_fulfillment_time_hours !== null && data.avg_fulfillment_time_hours !== undefined) ? `${data.avg_fulfillment_time_hours}h` : "N/A";
    document.getElementById("metric-rate").textContent = `${data.fulfillment_rate}%`;
    document.getElementById("metric-sla").textContent = slaVal;
    document.getElementById("metric-cycle").textContent = cycleVal;
    document.getElementById("metric-exceptions").textContent = `${data.exceptions_metrics.resolved}/${data.exceptions_metrics.total}`;

    // Empty state banner
    const totalItems = (data.inventory_health.HEALTHY + data.inventory_health.LOW_STOCK + data.inventory_health.OUT_OF_STOCK);
    let banner = document.getElementById("analytics-empty-banner");
    if (data.total_orders === 0 && totalItems === 0) {
      if (!banner) {
        banner = document.createElement("div");
        banner.id = "analytics-empty-banner";
        banner.style.cssText = "padding:16px 20px;margin-bottom:20px;background:rgba(59,130,246,0.08);border:1px solid rgba(59,130,246,0.2);border-radius:10px;display:flex;align-items:center;gap:12px;color:#93c5fd;font-size:13px;";
        banner.innerHTML = `
          <svg width="20" height="20" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>
          <span><strong>Clean Initial State:</strong> Analytics will appear after warehouse activity begins. Add inventory items or create orders to see real-time fulfillment intelligence.</span>
        `;
        const main = document.querySelector(".content-view");
        if (main) main.insertBefore(banner, main.firstChild);
      }
    } else if (banner) {
      banner.remove();
    }

    // Render Charts
    renderStageChart(data.stage_distribution, data.bottleneck.current_bottleneck);
    renderPriorityChart(data.priority_distribution);
    renderCategoryChart(data.category_stock);
    renderInventoryHealthChart(data.inventory_health);

  } catch (error) {
    showToast("Failed to load analytics: " + error.message, "error");
  }
}

function renderStageChart(stages, bottleneckStage) {
  const ctx = document.getElementById("stageVolumeChart");
  if (!ctx) return;

  const labels = Object.keys(stages).map(s => s.replace(/_/g, ' '));
  const counts = Object.values(stages);
  const colors = Object.keys(stages).map(s => (s === bottleneckStage && s !== "NONE" ? '#ef4444' : '#3b82f6'));

  if (stageChart) {
    stageChart.data.labels = labels;
    stageChart.data.datasets[0].data = counts;
    stageChart.data.datasets[0].backgroundColor = colors;
    stageChart.update();
  } else {
    stageChart = new Chart(ctx, {
      type: "bar",
      data: {
        labels: labels,
        datasets: [{
          label: "Active Orders",
          data: counts,
          backgroundColor: colors,
          borderRadius: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false }
        },
        scales: {
          x: {
            grid: { color: "rgba(255,255,255,0.05)" },
            ticks: { color: "#94a3b8", font: { size: 11 } }
          },
          y: {
            beginAtZero: true,
            grid: { color: "rgba(255,255,255,0.05)" },
            ticks: { color: "#94a3b8", precision: 0 }
          }
        }
      }
    });
  }
}

function renderPriorityChart(priorities) {
  const ctx = document.getElementById("priorityChart");
  if (!ctx) return;

  const labels = Object.keys(priorities);
  let counts = Object.values(priorities);
  const total = counts.reduce((a, b) => a + b, 0);

  // If no orders, show single neutral slice
  const bgColors = total === 0 ? ["#334155"] : ["#ec4899", "#f59e0b", "#3b82f6", "#64748b"];
  const displayCounts = total === 0 ? [1] : counts;
  const displayLabels = total === 0 ? ["No Orders"] : labels;

  if (priorityChart) {
    priorityChart.data.labels = displayLabels;
    priorityChart.data.datasets[0].data = displayCounts;
    priorityChart.data.datasets[0].backgroundColor = bgColors;
    priorityChart.update();
  } else {
    priorityChart = new Chart(ctx, {
      type: "doughnut",
      data: {
        labels: displayLabels,
        datasets: [{
          data: displayCounts,
          backgroundColor: bgColors,
          borderColor: "#131b2e",
          borderWidth: 3
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: 'right',
            labels: { color: "#cbd5e1", font: { size: 12 } }
          }
        },
        cutout: "65%"
      }
    });
  }
}

function renderCategoryChart(categoryStock) {
  const ctx = document.getElementById("categoryChart");
  if (!ctx) return;

  let labels = Object.keys(categoryStock);
  let counts = Object.values(categoryStock);

  if (labels.length === 0) {
    labels = ["No Categories Configured"];
    counts = [0];
  }

  if (categoryChart) {
    categoryChart.data.labels = labels;
    categoryChart.data.datasets[0].data = counts;
    categoryChart.update();
  } else {
    categoryChart = new Chart(ctx, {
      type: "bar",
      data: {
        labels: labels,
        datasets: [{
          label: "Stock Units",
          data: counts,
          backgroundColor: "rgba(99, 102, 241, 0.8)",
          borderRadius: 6
        }]
      },
      options: {
        indexAxis: 'y',
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: {
            beginAtZero: true,
            grid: { color: "rgba(255,255,255,0.05)" },
            ticks: { color: "#94a3b8", precision: 0 }
          },
          y: {
            grid: { display: false },
            ticks: { color: "#94a3b8" }
          }
        }
      }
    });
  }
}

function renderInventoryHealthChart(health) {
  const ctx = document.getElementById("invHealthChart");
  if (!ctx) return;

  const total = health.HEALTHY + health.LOW_STOCK + health.OUT_OF_STOCK;
  const labels = total === 0 ? ["No Stock Loaded"] : ["Healthy", "Low Stock", "Out of Stock"];
  const counts = total === 0 ? [1] : [health.HEALTHY, health.LOW_STOCK, health.OUT_OF_STOCK];
  const bgColors = total === 0 ? ["#334155"] : ["#10b981", "#f59e0b", "#ef4444"];

  if (healthChart) {
    healthChart.data.labels = labels;
    healthChart.data.datasets[0].data = counts;
    healthChart.data.datasets[0].backgroundColor = bgColors;
    healthChart.update();
  } else {
    healthChart = new Chart(ctx, {
      type: "doughnut",
      data: {
        labels: labels,
        datasets: [{
          data: counts,
          backgroundColor: bgColors,
          borderColor: "#131b2e",
          borderWidth: 3
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: 'right',
            labels: { color: "#cbd5e1", font: { size: 12 } }
          }
        },
        cutout: "65%"
      }
    });
  }
}

document.addEventListener("DOMContentLoaded", loadAnalytics);
