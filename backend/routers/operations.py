from typing import List, Dict, Any, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Body, status
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Order, OrderItem, Inventory, WarehouseException, ActivityLog, InventoryTransaction, User
from ..schemas import (
    KanbanColumn,
    KanbanCard,
    PickingQueueItem,
    BottleneckReport
)
from ..decision_engine import (
    detect_bottlenecks,
    optimize_picking_queue,
    calculate_priority_score,
    evaluate_order_allocation
)
from ..auth import require_roles

router = APIRouter(prefix="/api/operations", tags=["Operations"])

STAGE_SEQUENCE = [
    "CREATED",
    "ALLOCATED",
    "PICKING",
    "PACKING",
    "QUALITY_CHECK",
    "READY_FOR_DISPATCH",
    "DISPATCHED"
]

STAGE_TITLES = {
    "CREATED": "Created (Unallocated)",
    "ALLOCATED": "Allocated (Ready to Pick)",
    "PICKING": "Picking in Progress",
    "PACKING": "Packing & Labeling",
    "QUALITY_CHECK": "Quality Inspection",
    "READY_FOR_DISPATCH": "Ready for Dispatch",
    "DISPATCHED": "Dispatched & Fulfilled"
}

@router.get("/kanban", response_model=List[KanbanColumn])
def get_kanban_board(db: Session = Depends(get_db)):
    columns = []

    for stage in STAGE_SEQUENCE:
        if stage == "CREATED":
            orders = db.query(Order).filter(Order.status.in_(["CREATED", "AT_RISK", "ON_HOLD", "PARTIALLY_ALLOCATED"])).all()
        else:
            orders = db.query(Order).filter(Order.status == stage).all()

        cards = []
        for o in orders:
            items = db.query(OrderItem).filter(OrderItem.order_id == o.id).all()
            total_req = sum(it.quantity for it in items)
            total_alloc = sum(it.allocated_quantity for it in items)

            locations = []
            for it in items:
                inv = db.query(Inventory).filter(Inventory.id == it.inventory_id).first()
                if inv and inv.location:
                    locations.append(inv.location)
            locations.sort()

            # Check open exceptions
            exc = db.query(WarehouseException).filter(
                WarehouseException.order_id == o.id,
                WarehouseException.status == "OPEN"
            ).first()

            score, _ = calculate_priority_score(o, db)

            card = KanbanCard(
                id=o.id,
                order_number=o.order_number,
                customer_name=o.customer_name,
                priority=o.priority,
                priority_score=score,
                status=o.status,
                due_date=o.due_date,
                total_amount=o.total_amount,
                total_items=total_req,
                allocated_items=total_alloc,
                locations=locations,
                has_exception=(exc is not None),
                exception_summary=exc.description if exc else None
            )
            cards.append(card)

        # Sort cards by priority score desc
        cards.sort(key=lambda x: -x.priority_score)

        columns.append(KanbanColumn(
            stage=stage,
            title=STAGE_TITLES.get(stage, stage),
            count=len(cards),
            cards=cards
        ))

    return columns

@router.post("/advance-stage/{order_id}")
def advance_order_stage(
    order_id: int,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER", "OPERATOR"])),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    current_status = order.status.upper()

    # Block advancement if there is an unresolved exception
    open_exc = db.query(WarehouseException).filter(
        WarehouseException.order_id == order.id,
        WarehouseException.status == "OPEN"
    ).first()
    if open_exc:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot advance order: Unresolved exception '{open_exc.type}' is blocking fulfillment."
        )

    # Determine next stage
    if current_status in ["CREATED", "ON_HOLD", "AT_RISK", "PARTIALLY_ALLOCATED"]:
        # Transition from Created -> Allocated
        alloc_res = evaluate_order_allocation(order, db, commit=True)
        if order.status in ["CREATED", "ON_HOLD"]:
            raise HTTPException(
                status_code=400,
                detail=f"Allocation paused: {alloc_res['recommendation']}"
            )
        next_stage = order.status
    elif current_status == "ALLOCATED":
        next_stage = "PICKING"
    elif current_status == "PICKING":
        next_stage = "PACKING"
    elif current_status == "PACKING":
        next_stage = "QUALITY_CHECK"
    elif current_status == "QUALITY_CHECK":
        next_stage = "READY_FOR_DISPATCH"
    elif current_status == "READY_FOR_DISPATCH":
        next_stage = "DISPATCHED"
        # Decrement physical stock and reserved counters
        items = db.query(OrderItem).filter(OrderItem.order_id == order.id).all()
        for it in items:
            inv = db.query(Inventory).filter(Inventory.id == it.inventory_id).first()
            if inv:
                old_stock = inv.stock
                qty_deducted = it.allocated_quantity
                inv.stock = max(0, inv.stock - qty_deducted)
                inv.reserved = max(0, inv.reserved - qty_deducted)
                inv.status = inv.calculate_status()

                # Record Dispatched Inventory Transaction
                tx = InventoryTransaction(
                    inventory_id=inv.id,
                    sku=inv.sku,
                    transaction_type="DISPATCHED",
                    quantity_change=-qty_deducted,
                    stock_before=old_stock,
                    stock_after=inv.stock,
                    order_id=order.id,
                    user_id=current_user.id,
                    reason=f"Order {order.order_number} dispatched to {order.customer_name}"
                )
                db.add(tx)
        
        log = ActivityLog(
            action_type="DISPATCH",
            description=f"Order {order.order_number} DISPATCHED to {order.customer_name} by {current_user.username}. Physical inventory deducted.",
            order_id=order.id
        )
        db.add(log)
    elif current_status == "DISPATCHED":
        raise HTTPException(status_code=400, detail="Order is already DISPATCHED and completed.")
    else:
        next_stage = "PICKING"

    order.status = next_stage
    order.updated_at = datetime.utcnow()
    
    log = ActivityLog(
        action_type="STATUS_CHANGE",
        description=f"Order {order.order_number} moved from {current_status} ➔ {next_stage} by {current_user.username}.",
        order_id=order.id
    )
    db.add(log)
    db.commit()

    return {
        "success": True,
        "order_id": order.id,
        "order_number": order.order_number,
        "previous_status": current_status,
        "new_status": next_stage,
        "message": f"Order {order.order_number} advanced to {STAGE_TITLES.get(next_stage, next_stage)}."
    }

@router.get("/picking-queue", response_model=List[PickingQueueItem])
def get_picking_queue_endpoint(db: Session = Depends(get_db)):
    return optimize_picking_queue(db)

@router.get("/bottleneck-diagnostics", response_model=BottleneckReport)
def get_bottleneck_diagnostics_endpoint(db: Session = Depends(get_db)):
    return detect_bottlenecks(db)
