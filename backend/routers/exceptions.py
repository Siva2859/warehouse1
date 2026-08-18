from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import WarehouseException, Order, OrderItem, Inventory, ActivityLog, InventoryTransaction, User
from ..schemas import (
    WarehouseExceptionResponse,
    WarehouseExceptionCreate,
    WarehouseExceptionResolve
)
from ..auth import require_roles

router = APIRouter(prefix="/api/exceptions", tags=["Exceptions"])

@router.get("", response_model=List[WarehouseExceptionResponse])
def list_exceptions(
    status: Optional[str] = Query(None, description="Filter by status (OPEN, RESOLVED, ALL)"),
    db: Session = Depends(get_db)
):
    query = db.query(WarehouseException)
    if status and status.upper() != "ALL":
        query = query.filter(WarehouseException.status == status.upper())

    exceptions = query.order_by(WarehouseException.created_at.desc()).all()
    results = []

    for exc in exceptions:
        order = db.query(Order).filter(Order.id == exc.order_id).first() if exc.order_id else None
        inv = db.query(Inventory).filter(Inventory.id == exc.inventory_id).first() if exc.inventory_id else None

        resp = WarehouseExceptionResponse(
            id=exc.id,
            order_id=exc.order_id,
            inventory_id=exc.inventory_id,
            type=exc.type,
            description=exc.description,
            severity=exc.severity,
            recommended_action=exc.recommended_action,
            status=exc.status,
            resolution_notes=exc.resolution_notes,
            created_at=exc.created_at,
            resolved_at=exc.resolved_at,
            order_number=order.order_number if order else None,
            sku=inv.sku if inv else None,
            product_name=inv.product_name if inv else None
        )
        results.append(resp)

    return results

@router.get("/{exception_id}", response_model=WarehouseExceptionResponse)
def get_exception_detail(exception_id: int, db: Session = Depends(get_db)):
    exc = db.query(WarehouseException).filter(WarehouseException.id == exception_id).first()
    if not exc:
        raise HTTPException(status_code=404, detail="Exception record not found")

    order = db.query(Order).filter(Order.id == exc.order_id).first() if exc.order_id else None
    inv = db.query(Inventory).filter(Inventory.id == exc.inventory_id).first() if exc.inventory_id else None

    return WarehouseExceptionResponse(
        id=exc.id,
        order_id=exc.order_id,
        inventory_id=exc.inventory_id,
        type=exc.type,
        description=exc.description,
        severity=exc.severity,
        recommended_action=exc.recommended_action,
        status=exc.status,
        resolution_notes=exc.resolution_notes,
        created_at=exc.created_at,
        resolved_at=exc.resolved_at,
        order_number=order.order_number if order else None,
        sku=inv.sku if inv else None,
        product_name=inv.product_name if inv else None
    )

@router.post("", response_model=WarehouseExceptionResponse, status_code=201)
def report_exception(
    payload: WarehouseExceptionCreate,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER", "OPERATOR"])),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(Order.id == payload.order_id).first() if payload.order_id else None
    inv = db.query(Inventory).filter(Inventory.id == payload.inventory_id).first() if payload.inventory_id else None

    # Generate intelligent recommended action based on type and inventory state
    if payload.type == "DAMAGED_ITEM":
        # Search for replacement buffer or active stock
        alt_sku = f"{inv.sku}-ALT" if inv else None
        alt_inv = db.query(Inventory).filter(Inventory.sku == alt_sku).first() if alt_sku else None
        
        if alt_inv and alt_inv.available_stock > 0:
            rec_action = f"Replace damaged unit from buffer stock at Location {alt_inv.location} ({alt_inv.sku}) and resume order processing."
        elif inv and inv.available_stock > 0:
            rec_action = f"Replace damaged unit using available warehouse stock in bin {inv.location}."
        else:
            rec_action = f"No immediate replacement in stock. Place order AT_RISK and trigger emergency replenishment of {inv.sku if inv else 'item'}."
    elif payload.type == "MISSING_ITEM":
        rec_action = f"Initiate bin location audit for {inv.location if inv else 'aisle'}. If unfound, substitute with replacement SKU or issue shortage credit."
    elif payload.type == "QUALITY_FAILURE":
        rec_action = "Reject packaging, return item to QA inspection hold, and request fresh pick wave."
    else:
        rec_action = "Investigate discrepancy with warehouse floor supervisor and adjust inventory counts."

    exc = WarehouseException(
        order_id=payload.order_id,
        inventory_id=payload.inventory_id,
        type=payload.type.strip().upper(),
        description=payload.description.strip(),
        severity=payload.severity.strip().upper() if payload.severity else "MEDIUM",
        recommended_action=rec_action,
        status="OPEN"
    )
    db.add(exc)
    db.commit()
    db.refresh(exc)

    # Place related order on AT_RISK status if damaged or missing
    if order and order.status not in ["COMPLETED", "DISPATCHED"]:
        order.status = "AT_RISK"
        order.updated_at = datetime.utcnow()

    log = ActivityLog(
        action_type="EXCEPTION_RAISED",
        description=f"Exception #{exc.id} ({exc.type}) logged for {order.order_number if order else 'Warehouse'} by {current_user.username}: {exc.description}.",
        order_id=exc.order_id,
        inventory_id=exc.inventory_id
    )
    db.add(log)
    db.commit()

    return get_exception_detail(exc.id, db)

@router.post("/{exception_id}/resolve", response_model=WarehouseExceptionResponse)
def resolve_exception(
    exception_id: int,
    payload: WarehouseExceptionResolve,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER", "OPERATOR"])),
    db: Session = Depends(get_db)
):
    exc = db.query(WarehouseException).filter(WarehouseException.id == exception_id).first()
    if not exc:
        raise HTTPException(status_code=404, detail="Exception record not found")

    if exc.status == "RESOLVED":
        raise HTTPException(status_code=400, detail="Exception is already marked RESOLVED")

    order = db.query(Order).filter(Order.id == exc.order_id).first() if exc.order_id else None
    inv = db.query(Inventory).filter(Inventory.id == exc.inventory_id).first() if exc.inventory_id else None

    exc.status = "RESOLVED"
    exc.resolved_at = datetime.utcnow()
    exc.resolution_notes = payload.resolution_notes.strip()

    # Apply automated stock adjustment if damaged item replacement was chosen
    if exc.type == "DAMAGED_ITEM" and inv:
        # 1. Write off damaged physical unit
        old_damaged_stock = inv.stock
        if inv.stock > 0:
            inv.stock = max(0, inv.stock - 1)
            # If unit was previously reserved for this order, decrement reserved count on damaged SKU
            if inv.reserved > 0:
                inv.reserved = max(0, inv.reserved - 1)
            inv.status = inv.calculate_status()

            # Record Damaged Transaction
            tx_dmg = InventoryTransaction(
                inventory_id=inv.id,
                sku=inv.sku,
                transaction_type="DAMAGED",
                quantity_change=-1,
                stock_before=old_damaged_stock,
                stock_after=inv.stock,
                order_id=exc.order_id,
                user_id=current_user.id,
                reason=f"Exception #{exc.id} Damaged unit write-off"
            )
            db.add(tx_dmg)

        log_writeoff = ActivityLog(
            action_type="DAMAGE_WRITEOFF",
            description=f"Damaged 1 unit of {inv.sku} ({inv.product_name}) written off from Bin {inv.location}. Stock: {old_damaged_stock} ➔ {inv.stock}.",
            order_id=exc.order_id,
            inventory_id=inv.id
        )
        db.add(log_writeoff)

        # 2. Check for buffer replacement inventory (e.g. SKU-KB02-ALT) or active warehouse stock
        alt_sku = f"{inv.sku}-ALT" if not inv.sku.endswith("-ALT") else inv.sku
        alt_inv = db.query(Inventory).filter(Inventory.sku == alt_sku).first()
        
        if alt_inv and alt_inv.available_stock > 0:
            # Draw replacement unit from buffer bin
            alt_inv.reserved += 1
            alt_inv.status = alt_inv.calculate_status()
            
            tx_buf = InventoryTransaction(
                inventory_id=alt_inv.id,
                sku=alt_inv.sku,
                transaction_type="BUFFER_REPLACEMENT",
                quantity_change=0,
                stock_before=alt_inv.stock,
                stock_after=alt_inv.stock,
                order_id=exc.order_id,
                user_id=current_user.id,
                reason=f"Exception #{exc.id} Buffer replacement unit reserved from Location {alt_inv.location}"
            )
            db.add(tx_buf)

            log_replace = ActivityLog(
                action_type="BUFFER_REPLACEMENT",
                description=f"Replaced damaged unit for {order.order_number if order else 'order'} from Buffer Bin {alt_inv.location} ({alt_inv.sku}). Reserved updated: {alt_inv.reserved}/{alt_inv.stock}.",
                order_id=exc.order_id,
                inventory_id=alt_inv.id
            )
            db.add(log_replace)
        elif inv.available_stock > 0:
            # Allocate from main SKU safety stock
            inv.reserved += 1
            inv.status = inv.calculate_status()
            
            tx_buf = InventoryTransaction(
                inventory_id=inv.id,
                sku=inv.sku,
                transaction_type="BUFFER_REPLACEMENT",
                quantity_change=0,
                stock_before=inv.stock,
                stock_after=inv.stock,
                order_id=exc.order_id,
                user_id=current_user.id,
                reason=f"Exception #{exc.id} Replacement unit reserved from primary stock"
            )
            db.add(tx_buf)

            log_replace = ActivityLog(
                action_type="BUFFER_REPLACEMENT",
                description=f"Replaced damaged unit for {order.order_number if order else 'order'} from primary stock at Bin {inv.location}.",
                order_id=exc.order_id,
                inventory_id=inv.id
            )
            db.add(log_replace)

        # 3. Unblock order fulfillment workflow
        if order:
            if order.status in ["ON_HOLD", "AT_RISK"]:
                order.status = "PACKING" if "packing" in (exc.description or "").lower() else "ALLOCATED"
            order.updated_at = datetime.utcnow()

    log_resolve = ActivityLog(
        action_type="EXCEPTION_RESOLVED",
        description=f"Exception #{exc.id} ({exc.type}) RESOLVED by {current_user.username}: {exc.resolution_notes}",
        order_id=exc.order_id,
        inventory_id=exc.inventory_id
    )
    db.add(log_resolve)
    db.commit()

    return get_exception_detail(exc.id, db)
