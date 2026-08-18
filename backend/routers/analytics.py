from typing import Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Order, Inventory, WarehouseException
from ..decision_engine import detect_bottlenecks

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])

@router.get("/summary")
def get_analytics_summary(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Computes 100% real-time operational analytics directly from active database records.
    Never uses hardcoded or synthetic metrics.
    """
    all_orders = db.query(Order).all()
    total_orders = len(all_orders)
    
    completed_orders = [o for o in all_orders if o.status in ["DISPATCHED", "COMPLETED"]]
    completed_count = len(completed_orders)

    # 1. SLA Compliance Calculation
    # SLA Compliance = (orders completed on or before due date / total completed orders) * 100
    if completed_count > 0:
        on_time_completed = sum(1 for o in completed_orders if o.updated_at <= o.due_date)
        sla_compliance_rate = round((on_time_completed / completed_count) * 100, 1)
    else:
        sla_compliance_rate = None # Signal to display N/A

    # 2. Average Fulfillment Cycle Calculation
    # dispatch_time (updated_at) - created_at in hours
    if completed_count > 0:
        total_cycle_seconds = sum(max(0, (o.updated_at - o.created_at).total_seconds()) for o in completed_orders)
        avg_cycle_hours = round(total_cycle_seconds / (completed_count * 3600.0), 1)
    else:
        avg_cycle_hours = None # Signal to display N/A

    # 3. Fulfillment Rate Calculation
    # completed/dispatched orders / total orders * 100
    fulfillment_rate = round((completed_count / total_orders * 100), 1) if total_orders > 0 else 0.0

    # 4. Priority Breakdown
    priorities = {"URGENT": 0, "HIGH": 0, "NORMAL": 0, "LOW": 0}
    for o in all_orders:
        p = o.priority.upper()
        if p in priorities:
            priorities[p] += 1
        else:
            priorities["NORMAL"] += 1

    # 5. Stage Volume Breakdown
    all_stages = ["CREATED", "ALLOCATED", "PICKING", "PACKING", "QUALITY_CHECK", "READY_FOR_DISPATCH", "DISPATCHED", "ON_HOLD", "AT_RISK"]
    stage_distribution = {s: 0 for s in all_stages}
    for o in all_orders:
        if o.status in stage_distribution:
            stage_distribution[o.status] += 1
        else:
            stage_distribution["CREATED"] += 1

    # 6. Inventory Health Breakdown
    all_inv = db.query(Inventory).all()
    inv_health = {
        "HEALTHY": sum(1 for i in all_inv if i.calculate_status() == "HEALTHY"),
        "LOW_STOCK": sum(1 for i in all_inv if i.calculate_status() == "LOW_STOCK"),
        "OUT_OF_STOCK": sum(1 for i in all_inv if i.calculate_status() == "OUT_OF_STOCK")
    }

    # 7. Stock by Category Breakdown
    category_stock = {}
    for i in all_inv:
        cat = i.category or "Unassigned"
        category_stock[cat] = category_stock.get(cat, 0) + i.stock

    # 8. Operational Bottleneck Detection
    bottleneck = detect_bottlenecks(db)

    # 9. Exceptions Breakdown & Resolution Rate
    open_exc = db.query(WarehouseException).filter(WarehouseException.status == "OPEN").count()
    resolved_exc = db.query(WarehouseException).filter(WarehouseException.status == "RESOLVED").count()
    total_exc = open_exc + resolved_exc
    exception_resolution_rate = round((resolved_exc / total_exc) * 100, 1) if total_exc > 0 else None

    return {
        "total_orders": total_orders,
        "completed_orders": completed_count,
        "fulfillment_rate": fulfillment_rate,
        "sla_compliance_rate": sla_compliance_rate,
        "avg_fulfillment_time_hours": avg_cycle_hours,
        "exception_resolution_rate": exception_resolution_rate,
        "priority_distribution": priorities,
        "stage_distribution": stage_distribution,
        "inventory_health": inv_health,
        "category_stock": category_stock,
        "bottleneck": bottleneck,
        "exceptions_metrics": {
            "open": open_exc,
            "resolved": resolved_exc,
            "total": total_exc
        }
    }
