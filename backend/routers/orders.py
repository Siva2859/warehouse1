from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Order, OrderItem, Inventory, WarehouseException, ActivityLog, User
from ..schemas import (
    OrderResponse,
    OrderDetailResponse,
    OrderCreate,
    OrderUpdate,
    OrderItemResponse,
    AllocationResult
)
from ..decision_engine import (
    calculate_priority_score,
    calculate_detailed_decision_score,
    determine_next_best_action,
    evaluate_decision_impact,
    calculate_picking_route_optimization,
    evaluate_order_allocation
)
from ..auth import require_roles

router = APIRouter(prefix="/api/orders", tags=["Orders"])

@router.get("", response_model=List[OrderResponse])
def list_orders(
    status: Optional[str] = Query(None, description="Filter by status"),
    priority: Optional[str] = Query(None, description="Filter by priority"),
    q: Optional[str] = Query(None, description="Search order number or customer"),
    db: Session = Depends(get_db)
):
    query = db.query(Order)

    if status and status.upper() != "ALL":
        query = query.filter(Order.status == status.upper())
    
    if priority and priority.upper() != "ALL":
        query = query.filter(Order.priority == priority.upper())

    if q:
        search_pattern = f"%{q.strip()}%"
        query = query.filter(
            (Order.order_number.ilike(search_pattern)) |
            (Order.customer_name.ilike(search_pattern))
        )

    orders = query.order_by(Order.priority_score.desc(), Order.due_date.asc()).all()

    results = []
    for o in orders:
        items = db.query(OrderItem).filter(OrderItem.order_id == o.id).all()
        total_req = sum(it.quantity for it in items)
        total_alloc = sum(it.allocated_quantity for it in items)
        is_fully = (total_alloc >= total_req and total_req > 0)

        # Refresh score dynamically
        score, reason = calculate_priority_score(o, db)
        if o.priority_score != score or o.priority_reason != reason:
            o.priority_score = score
            o.priority_reason = reason
            db.commit()

        resp = OrderResponse(
            id=o.id,
            order_number=o.order_number,
            customer_name=o.customer_name,
            priority=o.priority,
            status=o.status,
            due_date=o.due_date,
            total_amount=o.total_amount,
            priority_score=o.priority_score,
            priority_reason=o.priority_reason,
            notes=o.notes,
            created_at=o.created_at,
            updated_at=o.updated_at,
            item_count=len(items),
            allocated_item_count=total_alloc,
            is_fully_allocated=is_fully
        )
        results.append(resp)

    return results

@router.get("/{order_id}", response_model=OrderDetailResponse)
def get_order_detail(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    items = db.query(OrderItem).filter(OrderItem.order_id == order.id).all()
    item_responses = []
    total_alloc = 0
    total_req = 0

    for it in items:
        inv = db.query(Inventory).filter(Inventory.id == it.inventory_id).first()
        total_alloc += it.allocated_quantity
        total_req += it.quantity
        item_responses.append(OrderItemResponse(
            id=it.id,
            order_id=it.order_id,
            inventory_id=it.inventory_id,
            quantity=it.quantity,
            allocated_quantity=it.allocated_quantity,
            sku=inv.sku if inv else "UNKNOWN",
            product_name=inv.product_name if inv else "Deleted Product",
            location=inv.location if inv else "N/A",
            price=inv.price if inv else 0.0,
            available_stock=inv.available_stock if inv else 0
        ))

    exceptions = db.query(WarehouseException).filter(WarehouseException.order_id == order.id).all()

    # Run decision engine simulation & detailed explainability
    alloc_eval = evaluate_order_allocation(order, db, commit=False)
    score_details = calculate_detailed_decision_score(order, db)
    nba = determine_next_best_action(order, db)
    impact = evaluate_decision_impact(order, alloc_eval["decision"], db)
    route_opt = calculate_picking_route_optimization(order, db)

    # Activity Timeline for this order
    timeline_logs = db.query(ActivityLog).filter(
        ActivityLog.order_id == order.id
    ).order_by(ActivityLog.created_at.asc()).all()

    return OrderDetailResponse(
        id=order.id,
        order_number=order.order_number,
        customer_name=order.customer_name,
        priority=order.priority,
        status=order.status,
        due_date=order.due_date,
        total_amount=order.total_amount,
        priority_score=order.priority_score,
        priority_reason=order.priority_reason,
        notes=order.notes,
        created_at=order.created_at,
        updated_at=order.updated_at,
        item_count=len(items),
        allocated_item_count=total_alloc,
        is_fully_allocated=(total_alloc >= total_req and total_req > 0),
        items=item_responses,
        exceptions=exceptions,
        smart_decision=alloc_eval["decision"],
        smart_recommendation=alloc_eval["recommendation"],
        decision_score_details=score_details,
        next_best_action=nba,
        decision_impact=impact,
        activity_timeline=timeline_logs,
        picking_route=route_opt
    )

@router.post("", response_model=OrderDetailResponse, status_code=201)
def create_order(
    payload: OrderCreate,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER", "OPERATOR"])),
    db: Session = Depends(get_db)
):
    existing = db.query(Order).filter(Order.order_number == payload.order_number.strip().upper()).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"Order number {payload.order_number} already exists.")

    if not payload.items or len(payload.items) == 0:
        raise HTTPException(status_code=400, detail="Order must contain at least one product item.")

    # Validate and merge duplicate SKU rows if provided
    item_map = {}
    for it in payload.items:
        if it.quantity <= 0:
            raise HTTPException(status_code=400, detail=f"Item quantity must be greater than 0.")
        inv = db.query(Inventory).filter(Inventory.id == it.inventory_id).first()
        if not inv:
            raise HTTPException(status_code=400, detail=f"Invalid inventory item ID: {it.inventory_id}. Product does not exist.")
        item_map[it.inventory_id] = item_map.get(it.inventory_id, 0) + it.quantity

    total_amount = 0.0
    for inv_id, qty in item_map.items():
        inv = db.query(Inventory).filter(Inventory.id == inv_id).first()
        total_amount += inv.price * qty

    order = Order(
        order_number=payload.order_number.strip().upper(),
        customer_name=payload.customer_name.strip(),
        priority=payload.priority.upper(),
        status="CREATED",
        due_date=payload.due_date,
        total_amount=round(total_amount, 2),
        notes=payload.notes
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    for inv_id, qty in item_map.items():
        order_item = OrderItem(
            order_id=order.id,
            inventory_id=inv_id,
            quantity=qty,
            allocated_quantity=0
        )
        db.add(order_item)
    db.commit()

    # Evaluate and allocate stock automatically upon creation
    alloc_eval = evaluate_order_allocation(order, db, commit=True)

    # Calculate final priority score
    score, reason = calculate_priority_score(order, db)
    order.priority_score = score
    order.priority_reason = reason
    db.commit()

    log = ActivityLog(
        action_type="ORDER_CREATED",
        description=f"Order {order.order_number} created for {order.customer_name} ({order.priority} priority, ${order.total_amount:.2f}) by {current_user.username}. Decision: {alloc_eval['decision']}.",
        order_id=order.id
    )
    db.add(log)
    db.commit()

    return get_order_detail(order.id, db)

@router.post("/{order_id}/allocate", response_model=AllocationResult)
def allocate_order(
    order_id: int,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER", "OPERATOR"])),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    result = evaluate_order_allocation(order, db, commit=True)
    
    # Recalculate priority score after allocation
    score, reason = calculate_priority_score(order, db)
    order.priority_score = score
    order.priority_reason = reason
    db.commit()

    return AllocationResult(**result)

@router.post("/{order_id}/hold", response_model=OrderResponse)
def hold_order(
    order_id: int,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER", "OPERATOR"])),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    order.status = "ON_HOLD"
    log = ActivityLog(
        action_type="STATUS_CHANGE",
        description=f"Order {order.order_number} manually placed ON HOLD by {current_user.username}.",
        order_id=order.id
    )
    db.add(log)
    db.commit()
    return order
