from typing import List, Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Order, Inventory, WarehouseException, ActivityLog
from ..schemas import DashboardStats, SmartActionItem, ActivityLogResponse, BottleneckReport, WarehouseHealthScore
from ..decision_engine import generate_smart_actions, detect_bottlenecks, calculate_warehouse_health_score

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])

@router.get("/stats", response_model=DashboardStats)
def get_dashboard_stats(db: Session = Depends(get_db)):
    total_orders = db.query(Order).count()
    pending_orders = db.query(Order).filter(Order.status.notin_(["DISPATCHED", "COMPLETED"])).count()
    orders_at_risk = db.query(Order).filter(Order.status == "AT_RISK").count()
    orders_ready_dispatch = db.query(Order).filter(Order.status == "READY_FOR_DISPATCH").count()
    
    # Inventory stats
    all_inv = db.query(Inventory).all()
    healthy_count = sum(1 for i in all_inv if i.calculate_status() == "HEALTHY")
    low_stock_count = sum(1 for i in all_inv if i.calculate_status() == "LOW_STOCK")
    out_of_stock_count = sum(1 for i in all_inv if i.calculate_status() == "OUT_OF_STOCK")

    # Exceptions
    open_exceptions_count = db.query(WarehouseException).filter(WarehouseException.status == "OPEN").count()

    # Fulfillment rate = Dispatched or Completed / Total Orders
    completed_orders = db.query(Order).filter(Order.status.in_(["DISPATCHED", "COMPLETED"])).count()
    fulfillment_rate = round((completed_orders / total_orders * 100), 1) if total_orders > 0 else 0.0

    # Bottleneck detection
    bottleneck = detect_bottlenecks(db)

    # Warehouse Health Score Calculation
    health_score_data = calculate_warehouse_health_score(db)

    # Check if demo dataset is active
    is_demo = db.query(Order).filter(Order.order_number == "ORD-1042").first() is not None or \
              db.query(Inventory).filter(Inventory.sku == "SKU-KB02-ALT").first() is not None

    return DashboardStats(
        total_orders=total_orders,
        pending_orders=pending_orders,
        orders_at_risk=orders_at_risk,
        orders_ready_dispatch=orders_ready_dispatch,
        low_stock_count=low_stock_count,
        out_of_stock_count=out_of_stock_count,
        healthy_stock_count=healthy_count,
        open_exceptions_count=open_exceptions_count,
        fulfillment_rate=fulfillment_rate,
        current_bottleneck_stage=bottleneck["current_bottleneck"],
        bottleneck_severity=bottleneck["severity"],
        bottleneck_recommendation=bottleneck["recommendation"],
        health_score=WarehouseHealthScore(**health_score_data),
        is_demo_active=is_demo
    )

@router.get("/health-score", response_model=WarehouseHealthScore)
def get_health_score(db: Session = Depends(get_db)):
    res = calculate_warehouse_health_score(db)
    return WarehouseHealthScore(**res)

@router.get("/smart-actions", response_model=List[SmartActionItem])
def get_smart_actions(db: Session = Depends(get_db)):
    actions = generate_smart_actions(db)
    return actions

@router.get("/bottleneck", response_model=BottleneckReport)
def get_bottleneck_details(db: Session = Depends(get_db)):
    return detect_bottlenecks(db)

@router.get("/activity", response_model=List[ActivityLogResponse])
def get_recent_activity(db: Session = Depends(get_db), limit: int = 10):
    logs = db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(limit).all()
    return logs
