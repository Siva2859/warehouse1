from datetime import datetime, timedelta
from typing import Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Order, OrderItem, Inventory, ActivityLog, User
from ..decision_engine import calculate_priority_score, detect_bottlenecks, calculate_warehouse_health_score
from ..auth import require_roles

router = APIRouter(prefix="/api/simulation", tags=["Simulation"])


def _ensure_simulation_skus(db: Session) -> Dict[str, Inventory]:
    """
    Helper to ensure standard SKUs exist for simulation events if warehouse is empty.
    """
    required_skus = {
        "SKU-KB02": {"product_name": "Wireless Mechanical Pro Keyboard", "category": "Peripherals", "location": "A-01", "stock": 7, "price": 89.99, "reorder_level": 10, "reorder_quantity": 25},
        "SKU-MS01": {"product_name": "Ergonomic Laser Precision Mouse", "category": "Peripherals", "location": "A-02", "stock": 45, "price": 49.99, "reorder_level": 15, "reorder_quantity": 50},
        "SKU-DK03": {"product_name": "Aluminum 10-in-1 Laptop Dock", "category": "Accessories", "location": "B-02", "stock": 22, "price": 149.99, "reorder_level": 10, "reorder_quantity": 30}
    }
    inv_map = {i.sku: i for i in db.query(Inventory).all()}
    for sku, info in required_skus.items():
        if sku not in inv_map:
            new_item = Inventory(
                sku=sku,
                product_name=info["product_name"],
                category=info["category"],
                location=info["location"],
                stock=info["stock"],
                reserved=0,
                reorder_level=info["reorder_level"],
                reorder_quantity=info["reorder_quantity"],
                price=info["price"],
                status="LOW_STOCK" if info["stock"] <= info["reorder_level"] else "HEALTHY"
            )
            db.add(new_item)
            db.commit()
            db.refresh(new_item)
            inv_map[sku] = new_item
    return inv_map


@router.post("/surge")
def simulate_order_surge(
    current_user: User = Depends(require_roles(["ADMIN"])),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Simulation Mode: Injects a realistic surge of urgent/high-priority orders
    to demonstrate real-time risk recalculation, dynamic allocation, and Smart Action alerts.
    Restricted to ADMIN users. Unauthenticated: 401. Non-admin: 403.
    """
    now = datetime.utcnow()
    inv_map = _ensure_simulation_skus(db)

    # Create 3 surge orders
    surge_orders = [
        {
            "num": f"ORD-SURGE-{int(now.timestamp()) % 10000:04d}-A",
            "cust": "Stark Advanced Robotics",
            "prio": "URGENT",
            "due": now + timedelta(hours=2),
            "sku": "SKU-KB02",
            "qty": 5,
            "notes": "Emergency replacement keyboards for manufacturing floor."
        },
        {
            "num": f"ORD-SURGE-{int(now.timestamp()) % 10000:04d}-B",
            "cust": "Nova Health Solutions",
            "prio": "HIGH",
            "due": now + timedelta(hours=4),
            "sku": "SKU-MS01",
            "qty": 6,
            "notes": "Hospital workstation expansion wave."
        },
        {
            "num": f"ORD-SURGE-{int(now.timestamp()) % 10000:04d}-C",
            "cust": "CyberGrid Data Corp",
            "prio": "HIGH",
            "due": now + timedelta(hours=5),
            "sku": "SKU-DK03",
            "qty": 4,
            "notes": "Urgent engineering docking station shipment."
        }
    ]

    created_ids = []
    for s in surge_orders:
        inv = inv_map.get(s["sku"])
        price = inv.price if inv else 99.99
        total_amt = price * s["qty"]

        order = Order(
            order_number=s["num"],
            customer_name=s["cust"],
            priority=s["prio"],
            status="CREATED",
            due_date=s["due"],
            total_amount=round(total_amt, 2),
            notes=s["notes"]
        )
        db.add(order)
        db.commit()
        db.refresh(order)

        if inv:
            db.add(OrderItem(order_id=order.id, inventory_id=inv.id, quantity=s["qty"], allocated_quantity=0))

        score, reason = calculate_priority_score(order, db)
        order.priority_score = score
        order.priority_reason = reason
        db.commit()

        created_ids.append(order.order_number)

    log = ActivityLog(
        action_type="SIMULATION_EVENT",
        description=f"SIMULATION TRIGGERED: Order surge injected ({len(surge_orders)} high-priority orders: {', '.join(created_ids)}) by admin {current_user.username}."
    )
    db.add(log)
    db.commit()

    health = calculate_warehouse_health_score(db)
    bottleneck = detect_bottlenecks(db)

    return {
        "success": True,
        "event": "ORDER_SURGE_SIMULATED",
        "orders_created": created_ids,
        "message": f"Simulated surge of {len(created_ids)} urgent orders! Priority engine and Smart Action Center updated in real time.",
        "warehouse_health_score": health["overall_score"],
        "current_bottleneck": bottleneck["current_bottleneck"]
    }


@router.post("/stockout")
def simulate_stockout(
    current_user: User = Depends(require_roles(["ADMIN"])),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Simulation Mode: Forces a high-demand SKU into OUT_OF_STOCK state
    to demonstrate instant reorder recommendations and shortage alerts.
    Restricted to ADMIN users. Unauthenticated: 401. Non-admin: 403.
    """
    inv = db.query(Inventory).filter(Inventory.stock > 0).first()
    if not inv:
        _ensure_simulation_skus(db)
        inv = db.query(Inventory).first()

    old_stock = inv.stock
    inv.stock = 0
    inv.reserved = 0
    inv.status = "OUT_OF_STOCK"

    log = ActivityLog(
        action_type="SIMULATION_EVENT",
        description=f"SIMULATION TRIGGERED: Simulated sudden stockout on {inv.sku} ({inv.product_name}) by admin {current_user.username}. Stock: {old_stock} ➔ 0."
    )
    db.add(log)
    db.commit()

    return {
        "success": True,
        "event": "STOCKOUT_SIMULATED",
        "affected_sku": inv.sku,
        "product_name": inv.product_name,
        "previous_stock": old_stock,
        "new_stock": 0,
        "new_status": "OUT_OF_STOCK",
        "message": f"Simulated stockout on {inv.sku}. Smart Action Center and Inventory Monitor immediately flagged for critical reorder!"
    }


@router.post("/packing-delay")
def simulate_packing_delay(
    current_user: User = Depends(require_roles(["ADMIN"])),
    db: Session = Depends(get_db)
) -> Dict[str, Any]:
    """
    Simulation Mode: Injects orders into PACKING stage to create an operational bottleneck
    and trigger automated staff rebalance recommendations.
    Restricted to ADMIN users. Unauthenticated: 401. Non-admin: 403.
    """
    now = datetime.utcnow()
    # Move non-dispatched orders into PACKING
    orders_to_move = db.query(Order).filter(Order.status.in_(["CREATED", "ALLOCATED", "PICKING"])).limit(5).all()
    
    moved_numbers = []
    if orders_to_move:
        for o in orders_to_move:
            o.status = "PACKING"
            o.updated_at = now
            moved_numbers.append(o.order_number)
    else:
        # Create 4 orders directly in PACKING stage if no orders exist
        inv_map = _ensure_simulation_skus(db)
        sample_delay_orders = [
            ("ORD-DELAY-01", "Vanguard Systems", "HIGH", 179.97, now + timedelta(hours=2)),
            ("ORD-DELAY-02", "Cascade Logistics", "NORMAL", 89.99, now + timedelta(hours=3)),
            ("ORD-DELAY-03", "Solaria Energy", "URGENT", 249.99, now + timedelta(hours=1)),
            ("ORD-DELAY-04", "Nordic Supplies", "NORMAL", 149.99, now + timedelta(hours=4))
        ]
        for num, cust, prio, amt, due in sample_delay_orders:
            ord_p = Order(
                order_number=num,
                customer_name=cust,
                priority=prio,
                status="PACKING",
                due_date=due,
                total_amount=amt,
                priority_score=60,
                priority_reason="Simulated packing wave"
            )
            db.add(ord_p)
            db.commit()
            db.refresh(ord_p)
            inv = list(inv_map.values())[0] if inv_map else None
            if inv:
                db.add(OrderItem(order_id=ord_p.id, inventory_id=inv.id, quantity=2, allocated_quantity=2))
            moved_numbers.append(num)

    log = ActivityLog(
        action_type="SIMULATION_EVENT",
        description=f"SIMULATION TRIGGERED: Packing delay simulated by routing orders ({', '.join(moved_numbers)}) to Packing Queue by admin {current_user.username}."
    )
    db.add(log)
    db.commit()

    bottleneck = detect_bottlenecks(db)

    return {
        "success": True,
        "event": "PACKING_DELAY_SIMULATED",
        "orders_moved_to_packing": moved_numbers,
        "bottleneck_stage": bottleneck["current_bottleneck"],
        "severity": bottleneck["severity"],
        "recommendation": bottleneck["recommendation"],
        "message": f"Simulated packing delay! Bottleneck detector identified {bottleneck['current_bottleneck']} backlog ({bottleneck['severity']})."
    }
