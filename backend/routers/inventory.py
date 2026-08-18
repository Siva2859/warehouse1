from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Inventory, ActivityLog, InventoryTransaction, User
from ..schemas import (
    InventoryResponse,
    InventoryCreate,
    InventoryUpdate,
    InventoryReplenish,
    ReorderRecommendation,
    WarehouseZoneLayout,
    InventoryTransactionResponse
)
from ..decision_engine import get_reorder_recommendations, get_warehouse_zone_layout
from ..auth import require_roles

router = APIRouter(prefix="/api/inventory", tags=["Inventory"])


@router.get("/layout", response_model=List[WarehouseZoneLayout])
def get_warehouse_layout(db: Session = Depends(get_db)):
    """
    Returns 2D warehouse layout with bin locations, SKU assignments, and stock status.
    """
    return get_warehouse_zone_layout(db)


@router.get("/transactions", response_model=List[InventoryTransactionResponse])
def list_inventory_transactions(
    sku: Optional[str] = Query(None, description="Filter by SKU"),
    limit: int = Query(50, ge=1, le=200, description="Max transactions to return"),
    db: Session = Depends(get_db)
):
    """
    Returns chronological audit history of inventory stock changes.
    """
    query = db.query(InventoryTransaction)
    if sku:
        query = query.filter(InventoryTransaction.sku.ilike(f"%{sku.strip()}%"))

    transactions = query.order_by(InventoryTransaction.created_at.desc()).limit(limit).all()
    results = []
    for tx in transactions:
        user_name = None
        if tx.user_id:
            user = db.query(User).filter(User.id == tx.user_id).first()
            if user:
                user_name = f"{user.first_name} {user.last_name}".strip() or user.username
        
        results.append(InventoryTransactionResponse(
            id=tx.id,
            inventory_id=tx.inventory_id,
            sku=tx.sku,
            transaction_type=tx.transaction_type,
            quantity_change=tx.quantity_change,
            stock_before=tx.stock_before,
            stock_after=tx.stock_after,
            order_id=tx.order_id,
            user_id=tx.user_id,
            user_name=user_name,
            created_at=tx.created_at,
            reason=tx.reason
        ))
    return results


@router.get("", response_model=List[InventoryResponse])
def list_inventory(
    q: Optional[str] = Query(None, description="Search term for SKU, product name, or category"),
    status: Optional[str] = Query(None, description="Filter by status (HEALTHY, LOW_STOCK, OUT_OF_STOCK)"),
    db: Session = Depends(get_db)
):
    query = db.query(Inventory)
    
    if q:
        search_pattern = f"%{q.strip()}%"
        query = query.filter(
            (Inventory.sku.ilike(search_pattern)) |
            (Inventory.product_name.ilike(search_pattern)) |
            (Inventory.category.ilike(search_pattern)) |
            (Inventory.location.ilike(search_pattern))
        )
    
    items = query.all()
    results = []
    for item in items:
        computed_status = item.calculate_status()
        if item.status != computed_status:
            item.status = computed_status
            db.commit()

        if status and status.upper() != "ALL":
            if computed_status != status.upper():
                continue

        results.append(item)

    return results


@router.get("/reorder-recommendations", response_model=List[ReorderRecommendation])
def get_reorders(db: Session = Depends(get_db)):
    return get_reorder_recommendations(db)


@router.get("/{inventory_id}", response_model=InventoryResponse)
def get_inventory_item(inventory_id: int, db: Session = Depends(get_db)):
    item = db.query(Inventory).filter(Inventory.id == inventory_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory SKU not found")
    item.status = item.calculate_status()
    return item


@router.post("", response_model=InventoryResponse, status_code=201)
def create_inventory_item(
    payload: InventoryCreate,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER", "OPERATOR"])),
    db: Session = Depends(get_db)
):
    existing = db.query(Inventory).filter(Inventory.sku.ilike(payload.sku.strip())).first()
    if existing:
        raise HTTPException(status_code=400, detail=f"SKU {payload.sku} already exists in warehouse catalog.")
    
    item = Inventory(
        sku=payload.sku.strip().upper(),
        product_name=payload.product_name.strip(),
        category=payload.category.strip(),
        location=payload.location.strip().upper(),
        stock=payload.stock,
        reserved=payload.reserved,
        reorder_level=payload.reorder_level,
        reorder_quantity=payload.reorder_quantity,
        price=payload.price
    )
    item.status = item.calculate_status()
    db.add(item)
    db.commit()
    db.refresh(item)

    # Record Initial Inventory Transaction
    tx = InventoryTransaction(
        inventory_id=item.id,
        sku=item.sku,
        transaction_type="STOCK_IN",
        quantity_change=item.stock,
        stock_before=0,
        stock_after=item.stock,
        user_id=current_user.id,
        reason="Initial SKU registration"
    )
    db.add(tx)

    log = ActivityLog(
        action_type="INVENTORY_CREATED",
        description=f"New SKU created by {current_user.username}: {item.sku} ({item.product_name}) at Location {item.location} with {item.stock} initial units.",
        inventory_id=item.id
    )
    db.add(log)
    db.commit()

    return item


@router.put("/{inventory_id}", response_model=InventoryResponse)
def update_inventory_item(
    inventory_id: int,
    payload: InventoryUpdate,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER", "OPERATOR"])),
    db: Session = Depends(get_db)
):
    item = db.query(Inventory).filter(Inventory.id == inventory_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory SKU not found")
    
    old_stock = item.stock

    if payload.product_name is not None:
        item.product_name = payload.product_name.strip()
    if payload.category is not None:
        item.category = payload.category.strip()
    if payload.location is not None:
        item.location = payload.location.strip().upper()
    if payload.stock is not None:
        stock_diff = payload.stock - old_stock
        item.stock = payload.stock
        if stock_diff != 0:
            tx = InventoryTransaction(
                inventory_id=item.id,
                sku=item.sku,
                transaction_type="ADJUSTMENT",
                quantity_change=stock_diff,
                stock_before=old_stock,
                stock_after=item.stock,
                user_id=current_user.id,
                reason="Manual inventory count adjustment"
            )
            db.add(tx)

    if payload.reorder_level is not None:
        item.reorder_level = payload.reorder_level
    if payload.reorder_quantity is not None:
        item.reorder_quantity = payload.reorder_quantity
    if payload.price is not None:
        item.price = payload.price

    item.status = item.calculate_status()
    db.commit()
    db.refresh(item)
    return item


@router.post("/{inventory_id}/replenish", response_model=InventoryResponse)
def replenish_inventory(
    inventory_id: int,
    payload: InventoryReplenish,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER", "OPERATOR"])),
    db: Session = Depends(get_db)
):
    item = db.query(Inventory).filter(Inventory.id == inventory_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Inventory SKU not found")
    
    old_stock = item.stock
    item.stock += payload.quantity
    item.status = item.calculate_status()

    # Record Replenishment Transaction
    tx = InventoryTransaction(
        inventory_id=item.id,
        sku=item.sku,
        transaction_type="REPLENISHED",
        quantity_change=payload.quantity,
        stock_before=old_stock,
        stock_after=item.stock,
        user_id=current_user.id,
        reason=payload.note or "Standard warehouse replenishment"
    )
    db.add(tx)

    log_desc = f"Replenished {payload.quantity} units for {item.sku} ({item.product_name}) by {current_user.username}. Stock updated: {old_stock} ➔ {item.stock}."
    if payload.note:
        log_desc += f" Note: {payload.note}"

    log = ActivityLog(
        action_type="REPLENISHMENT",
        description=log_desc,
        inventory_id=item.id
    )
    db.add(log)
    db.commit()
    db.refresh(item)

    return item
