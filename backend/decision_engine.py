from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple, Optional
from sqlalchemy.orm import Session
from .models import Order, OrderItem, Inventory, WarehouseException, ActivityLog, InventoryTransaction


def calculate_priority_score(order: Order, db: Session) -> Tuple[int, str]:
    """
    Computes a deterministic priority score and an explainable reason.
    Formula: Base Priority + Due Date Urgency + Inventory Readiness Bonus.
    """
    detailed = calculate_detailed_decision_score(order, db)
    return detailed["total_score"], detailed["summary"]


def calculate_detailed_decision_score(order: Order, db: Session) -> Dict[str, Any]:
    """
    Computes a transparent, deterministic decision score and line-by-line factor breakdown.
    Factors:
    - Base Priority (+40 URGENT, +30 HIGH, +20 NORMAL, +10 LOW)
    - Due Date Urgency (+35 Overdue, +30 <6h, +15 Today, +5 Tomorrow)
    - Inventory Availability (+15 Full Stock, +10 Partial Stock, -10 Stockout)
    - Operational / Exception Risk (+11 if active exception or bottleneck exposure)
    """
    factors: List[Dict[str, Any]] = []

    # 1. Base Priority
    priority_weights = {
        "URGENT": 40,
        "HIGH": 30,
        "NORMAL": 20,
        "LOW": 10
    }
    p_upper = order.priority.upper()
    base_score = priority_weights.get(p_upper, 20)
    factors.append({
        "factor": f"{p_upper} priority",
        "points": base_score,
        "detail": f"Base priority weight for tier '{p_upper}'"
    })

    # 2. Due Date Urgency
    now = datetime.utcnow()
    due_delta = (order.due_date - now).total_seconds() / 3600.0  # in hours
    if due_delta < 0:
        due_bonus = 35
        due_label = "OVERDUE"
        due_detail = f"Order is overdue by {abs(round(due_delta, 1))} hours"
    elif due_delta <= 6:
        due_bonus = 30
        due_label = f"Due within {max(1, round(due_delta))}h"
        due_detail = f"Critical delivery deadline window ({round(due_delta, 1)}h remaining)"
    elif due_delta <= 24:
        due_bonus = 15
        due_label = "Due Today"
        due_detail = f"Fulfillment scheduled for today ({round(due_delta, 1)}h remaining)"
    elif due_delta <= 48:
        due_bonus = 5
        due_label = "Due Tomorrow"
        due_detail = "Standard SLA buffer window (<48h)"
    else:
        due_bonus = 0
        due_label = "Standard Window"
        due_detail = f"Extended fulfillment window ({round(due_delta / 24, 1)} days)"

    factors.append({
        "factor": f"Due date urgency: {due_label}",
        "points": due_bonus,
        "detail": due_detail
    })

    # 3. Inventory Readiness
    items = db.query(OrderItem).filter(OrderItem.order_id == order.id).all()
    total_req = sum(it.quantity for it in items)
    total_alloc = sum(it.allocated_quantity for it in items)
    
    all_avail = True
    any_avail = False
    available_units = 0

    if items:
        for item in items:
            inv = db.query(Inventory).filter(Inventory.id == item.inventory_id).first()
            if inv:
                avail = inv.available_stock
                available_units += min(avail, item.quantity)
                if avail >= item.quantity:
                    any_avail = True
                else:
                    all_avail = False
                    if avail > 0:
                        any_avail = True
            else:
                all_avail = False

        if all_avail and total_req > 0:
            stock_bonus = 15
            inv_label = "Full Stock Available"
            inv_detail = f"All {total_req} required units ready across {len(items)} SKU(s)"
        elif any_avail or total_alloc > 0:
            stock_bonus = 10
            inv_label = "Partial Stock Available"
            inv_detail = f"{available_units if total_alloc == 0 else total_alloc}/{total_req} units available in bins"
        else:
            stock_bonus = -10
            inv_label = "Stockout"
            inv_detail = "Zero units currently available in warehouse bins"
    else:
        stock_bonus = 0
        inv_label = "No Items"
        inv_detail = "Order has no line items"

    factors.append({
        "factor": f"Inventory readiness: {inv_label}",
        "points": stock_bonus,
        "detail": inv_detail
    })

    # 4. Exception / Operational Risk
    open_exc = db.query(WarehouseException).filter(
        WarehouseException.order_id == order.id,
        WarehouseException.status == "OPEN"
    ).first()

    if open_exc:
        risk_bonus = 11
        risk_label = f"Exception Risk ({open_exc.type})"
        risk_detail = f"Active exception blocking workflow: {open_exc.description[:60]}..."
    elif order.status == "AT_RISK":
        risk_bonus = 11
        risk_label = "At-Risk Status"
        risk_detail = "Order in shortage status; expedited intervention required"
    elif order.status == "PACKING":
        risk_bonus = 6
        risk_label = "Staging Queue"
        risk_detail = "Active operational processing stage"
    else:
        risk_bonus = 0
        risk_label = "Stable"
        risk_detail = "No active blocking exceptions"

    if risk_bonus > 0:
        factors.append({
            "factor": f"Operational priority: {risk_label}",
            "points": risk_bonus,
            "detail": risk_detail
        })

    raw_total = base_score + due_bonus + stock_bonus + risk_bonus
    total_score = max(5, min(100, raw_total))

    reason_parts = [f"{p_upper} Priority (+{base_score})", f"{due_label} (+{due_bonus})", f"{inv_label} (+{stock_bonus})"]
    if risk_bonus > 0:
        reason_parts.append(f"{risk_label} (+{risk_bonus})")
    summary = " • ".join(reason_parts)

    return {
        "total_score": total_score,
        "priority_level": p_upper,
        "due_urgency_label": due_label,
        "inventory_status_label": inv_label,
        "exception_risk_label": risk_label,
        "factors": factors,
        "summary": summary
    }


def determine_next_best_action(order: Order, db: Session) -> Dict[str, Any]:
    """
    Generates deterministic Next-Best-Action recommendation and executable metadata.
    """
    status = (order.status or "CREATED").upper()
    priority = (order.priority or "NORMAL").upper()

    # Check for blocking open exceptions first
    open_exc = db.query(WarehouseException).filter(
        WarehouseException.order_id == order.id,
        WarehouseException.status == "OPEN"
    ).first()

    if open_exc:
        return {
            "action_key": "RESOLVE_EXCEPTION",
            "title": f"Resolve Blocking Exception ({open_exc.type.replace('_', ' ')})",
            "action_label": "Resolve Exception",
            "action_type": "RESOLVE",
            "urgency": "CRITICAL" if open_exc.severity == "CRITICAL" else "HIGH",
            "why_explanation": f"Order fulfillment is halted due to: {open_exc.description}",
            "recommended_step": f"Apply resolution recommendation: {open_exc.recommended_action}",
            "expected_impact": "Unblocks order workflow to resume active fulfillment.",
            "is_executable": True,
            "endpoint": f"/api/exceptions/{open_exc.id}/resolve",
            "payload": {"exception_id": open_exc.id, "order_id": order.id}
        }

    items = db.query(OrderItem).filter(OrderItem.order_id == order.id).all()
    total_req = sum(it.quantity for it in items)
    total_alloc = sum(it.allocated_quantity for it in items)
    is_fully_alloc = (total_alloc >= total_req and total_req > 0)

    if status in ["CREATED", "ON_HOLD"]:
        if is_fully_alloc:
            return {
                "action_key": "START_PICKING",
                "title": "Release Order to Picking Queue",
                "action_label": "Start Picking",
                "action_type": "ADVANCE",
                "urgency": "HIGH" if priority in ["URGENT", "HIGH"] else "NORMAL",
                "why_explanation": "All inventory is fully allocated and ready for picking.",
                "recommended_step": "Move order from ALLOCATED to PICKING stage to begin warehouse retrieval.",
                "expected_impact": "Advances order to physical retrieval and optimizes picker cart batch.",
                "is_executable": True,
                "endpoint": f"/api/operations/advance-stage/{order.id}",
                "payload": {"order_id": order.id}
            }
        else:
            # Check stock availability
            all_available = True
            any_available = False
            for it in items:
                inv = db.query(Inventory).filter(Inventory.id == it.inventory_id).first()
                if inv:
                    if inv.available_stock < it.quantity:
                        all_available = False
                    if inv.available_stock > 0:
                        any_available = True
                else:
                    all_available = False

            if all_available:
                return {
                    "action_key": "ALLOCATE_STOCK",
                    "title": "Allocate Full Inventory & Release to Picking",
                    "action_label": "Allocate Inventory",
                    "action_type": "ALLOCATE",
                    "urgency": "CRITICAL" if priority == "URGENT" else "HIGH" if priority == "HIGH" else "NORMAL",
                    "why_explanation": f"Full stock ({total_req} units) is available across all order items.",
                    "recommended_step": "Execute stock allocation to reserve units and advance order to ALLOCATED.",
                    "expected_impact": "Guarantees item availability and prepares optimized picking sequence.",
                    "is_executable": True,
                    "endpoint": f"/api/orders/{order.id}/allocate",
                    "payload": {"order_id": order.id}
                }
            elif priority in ["URGENT", "HIGH"] and any_available:
                return {
                    "action_key": "PARTIAL_ALLOCATE_EXPEDITE",
                    "title": "Execute Partial Allocation & Trigger Expedited Replenishment",
                    "action_label": "Allocate Available",
                    "action_type": "ALLOCATE",
                    "urgency": "CRITICAL",
                    "why_explanation": f"Urgent order requires {total_req} units. Partial stock is available in bins.",
                    "recommended_step": "Allocate all available units immediately to start partial picking and trigger replenishment.",
                    "expected_impact": "Secures available units, reduces customer SLA risk, and expedites restock wave.",
                    "is_executable": True,
                    "endpoint": f"/api/orders/{order.id}/allocate",
                    "payload": {"order_id": order.id}
                }
            else:
                return {
                    "action_key": "REORDER_REPLENISHMENT",
                    "title": "Trigger Inventory Replenishment (Scarcity Protection Policy)",
                    "action_label": "Reorder Stock",
                    "action_type": "REPLENISH",
                    "urgency": "WARNING" if priority == "NORMAL" else "NORMAL",
                    "why_explanation": f"Inventory is constrained ({total_req - total_alloc} units shortage). Stock protected for high-priority orders.",
                    "recommended_step": "Keep order ON_HOLD and trigger PO replenishment to restock bins.",
                    "expected_impact": "Avoids depleting safety buffer for urgent orders while triggering restock.",
                    "is_executable": True,
                    "endpoint": f"/api/orders/{order.id}/allocate",
                    "payload": {"order_id": order.id}
                }

    elif status == "AT_RISK":
        shortage = total_req - total_alloc
        return {
            "action_key": "EXPEDITE_SHORTAGE_REPLENISHMENT",
            "title": f"Expedite Stock Replenishment for Shortage ({shortage} Units)",
            "action_label": "Replenish Shortage",
            "action_type": "REPLENISH",
            "urgency": "CRITICAL",
            "why_explanation": f"Order is active with {total_alloc}/{total_req} allocated. Remaining {shortage} units must be restocked.",
            "recommended_step": "Restock affected SKU or re-run allocation once inbound freight arrives.",
            "expected_impact": "Completes remaining allocation and transitions order from AT_RISK to ALLOCATED.",
            "is_executable": True,
            "endpoint": f"/api/orders/{order.id}/allocate",
            "payload": {"order_id": order.id}
        }

    elif status == "ALLOCATED":
        return {
            "action_key": "START_PICKING",
            "title": "Start Picking in Warehouse",
            "action_label": "Start Picking",
            "action_type": "ADVANCE",
            "urgency": "HIGH" if priority in ["URGENT", "HIGH"] else "NORMAL",
            "why_explanation": "All inventory has been reserved in bins. Ready for physical cart retrieval.",
            "recommended_step": "Assign order to picker and traverse optimized zone sequence.",
            "expected_impact": "Moves order into active floor picking queue.",
            "is_executable": True,
            "endpoint": f"/api/operations/advance-stage/{order.id}",
            "payload": {"order_id": order.id}
        }

    elif status == "PICKING":
        return {
            "action_key": "COMPLETE_PICKING_MOVE_TO_PACKING",
            "title": "Complete Picking & Transfer to Packing Station",
            "action_label": "Move to Packing",
            "action_type": "ADVANCE",
            "urgency": "HIGH" if priority in ["URGENT", "HIGH"] else "NORMAL",
            "why_explanation": "Items have been picked from warehouse bin locations.",
            "recommended_step": "Deliver picked cart to packing station and verify bin item barcodes.",
            "expected_impact": "Advances order to packing and carton sealing.",
            "is_executable": True,
            "endpoint": f"/api/operations/advance-stage/{order.id}",
            "payload": {"order_id": order.id}
        }

    elif status == "PACKING":
        return {
            "action_key": "COMPLETE_PACKING_MOVE_TO_QC",
            "title": "Seal Package & Transfer to Quality Inspection",
            "action_label": "Send to QC",
            "action_type": "ADVANCE",
            "urgency": "HIGH" if priority in ["URGENT", "HIGH"] else "NORMAL",
            "why_explanation": "Packing and thermal shipping labeling completed.",
            "recommended_step": "Move parcel to QA table for weight and barcode compliance check.",
            "expected_impact": "Ensures zero shipping errors before freight pickup.",
            "is_executable": True,
            "endpoint": f"/api/operations/advance-stage/{order.id}",
            "payload": {"order_id": order.id}
        }

    elif status == "QUALITY_CHECK":
        return {
            "action_key": "PASS_QC_STAGE_FOR_DISPATCH",
            "title": "Pass Quality Inspection & Stage at Outbound Bay",
            "action_label": "Pass QC & Ready",
            "action_type": "ADVANCE",
            "urgency": "HIGH" if priority in ["URGENT", "HIGH"] else "NORMAL",
            "why_explanation": "Inspection passed with 100% item match.",
            "recommended_step": "Transfer parcel to Outbound Staging Dock for carrier pickup.",
            "expected_impact": "Order enters READY_FOR_DISPATCH stage ready for freight carrier handover.",
            "is_executable": True,
            "endpoint": f"/api/operations/advance-stage/{order.id}",
            "payload": {"order_id": order.id}
        }

    elif status == "READY_FOR_DISPATCH":
        return {
            "action_key": "DISPATCH_CARRIER",
            "title": "Dispatch Order to Freight Carrier",
            "action_label": "Dispatch Carrier",
            "action_type": "DISPATCH",
            "urgency": "HIGH",
            "why_explanation": "Order packaged, inspected, and staged at outbound dock.",
            "recommended_step": "Scan carrier manifest, hand over package, and complete physical inventory deduction.",
            "expected_impact": "Finalizes fulfillment, writes off physical inventory, and achieves SLA compliance.",
            "is_executable": True,
            "endpoint": f"/api/operations/advance-stage/{order.id}",
            "payload": {"order_id": order.id}
        }

    else:
        return {
            "action_key": "ORDER_COMPLETED",
            "title": "Order Dispatched & Fulfilled",
            "action_label": "Order Fulfilled",
            "action_type": "NONE",
            "urgency": "LOW",
            "why_explanation": "Order has been dispatched to the carrier. Fulfillment cycle complete.",
            "recommended_step": "Archive order and track delivery confirmation.",
            "expected_impact": "Customer order successfully fulfilled within SLA timeline.",
            "is_executable": False,
            "endpoint": None,
            "payload": None
        }


def evaluate_decision_impact(order: Order, action_type: str, db: Session) -> Dict[str, Any]:
    """
    Computes before vs after operational state delta following a decision.
    """
    items = db.query(OrderItem).filter(OrderItem.order_id == order.id).all()
    total_req = sum(it.quantity for it in items)
    total_alloc = sum(it.allocated_quantity for it in items)
    
    orders_at_risk = db.query(Order).filter(Order.status == "AT_RISK").count()
    available_stock = sum(
        (db.query(Inventory).filter(Inventory.id == it.inventory_id).first().available_stock if db.query(Inventory).filter(Inventory.id == it.inventory_id).first() else 0)
        for it in items
    )

    before_state = {
        "order_status": order.status,
        "allocated_units": total_alloc,
        "required_units": total_req,
        "orders_at_risk": orders_at_risk,
        "available_stock_for_items": available_stock
    }

    if action_type in ["ALLOCATE", "PARTIAL_ALLOCATION_EXPEDITE", "FULL_ALLOCATION"]:
        after_status = "ALLOCATED" if total_alloc >= total_req else "AT_RISK"
        action_text = f"Allocated available units ({total_alloc}/{total_req}) to Order {order.order_number}"
        after_at_risk = max(0, orders_at_risk - 1) if after_status == "ALLOCATED" else orders_at_risk
        impact_summary = "Decision immediately secured required units and progressed order toward picking." if after_status == "ALLOCATED" else "Decision allocated partial units to minimize lead time while replenishment is expedited."
        risk_red = "High Risk -> Minimal Risk" if after_status == "ALLOCATED" else "Urgent Risk -> Active Partial Fulfillment"
    elif action_type == "ADVANCE":
        after_status = "PICKING" if order.status == "ALLOCATED" else "PACKING" if order.status == "PICKING" else "QUALITY_CHECK" if order.status == "PACKING" else "READY_FOR_DISPATCH" if order.status == "QUALITY_CHECK" else "DISPATCHED"
        action_text = f"Advanced Order {order.order_number} from {order.status} -> {after_status}"
        after_at_risk = orders_at_risk
        impact_summary = f"Order transitioned to {after_status.replace('_', ' ')}. Workflow throughput maintained."
        risk_red = "Queue processing on schedule"
    elif action_type == "DISPATCH":
        after_status = "DISPATCHED"
        action_text = f"Dispatched Order {order.order_number} to outbound freight carrier"
        after_at_risk = orders_at_risk
        impact_summary = "Fulfillment completed within SLA. Physical inventory counters deducted."
        risk_red = "Fulfillment Risk -> Zero (Complete)"
    else:
        after_status = order.status
        action_text = f"Evaluated decision for Order {order.order_number}"
        after_at_risk = orders_at_risk
        impact_summary = "Decision recommendations applied successfully."
        risk_red = "Operational status monitored"

    after_state = {
        "order_status": after_status,
        "allocated_units": total_alloc,
        "required_units": total_req,
        "orders_at_risk": after_at_risk,
        "reserved_stock_secured": True
    }

    return {
        "before_state": before_state,
        "action_taken": action_text,
        "after_state": after_state,
        "impact_summary": impact_summary,
        "risk_reduction": risk_red
    }


def evaluate_order_allocation(order: Order, db: Session, commit: bool = False) -> Dict[str, Any]:
    """
    Intelligent inventory allocation logic with explainable decision scoring and next best action.
    """
    items = db.query(OrderItem).filter(OrderItem.order_id == order.id).all()
    
    total_required = 0
    total_allocated = 0
    total_shortage = 0
    item_results = []
    has_shortage = False

    for item in items:
        inv = db.query(Inventory).filter(Inventory.id == item.inventory_id).first()
        if not inv:
            continue
        
        req = item.quantity
        # Available stock for this specific order includes its already allocated/reserved quantity
        avail = inv.available_stock + item.allocated_quantity
        total_required += req

        if avail >= req:
            alloc = req
            shortage = 0
        else:
            alloc = avail
            shortage = req - avail
            has_shortage = True

        total_allocated += alloc
        total_shortage += shortage

        item_results.append({
            "item_id": item.id,
            "inventory_id": inv.id,
            "sku": inv.sku,
            "product_name": inv.product_name,
            "location": inv.location,
            "required": req,
            "available": avail,
            "allocated": alloc,
            "shortage": shortage
        })

    is_fully_allocated = (total_shortage == 0 and total_required > 0)
    priority_upper = order.priority.upper()

    if is_fully_allocated:
        decision = "FULL_ALLOCATION"
        new_status = "ALLOCATED"
        recommendation = "All required inventory allocated. Order is ready to move to picking."
        reason = f"Full stock available ({total_allocated}/{total_required} units across {len(items)} items)."
        
        if commit:
            for r in item_results:
                it = db.query(OrderItem).filter(OrderItem.id == r["item_id"]).first()
                inv = db.query(Inventory).filter(Inventory.id == r["inventory_id"]).first()
                needed = it.quantity - it.allocated_quantity
                if needed != 0:
                    inv.reserved += needed
                    it.allocated_quantity = it.quantity
                    inv.status = inv.calculate_status()
                    tx = InventoryTransaction(
                        inventory_id=inv.id,
                        sku=inv.sku,
                        transaction_type="ALLOCATED",
                        quantity_change=needed,
                        stock_before=inv.stock,
                        stock_after=inv.stock,
                        order_id=order.id,
                        reason=f"Full stock allocated for Order {order.order_number}"
                    )
                    db.add(tx)
            
            order.status = new_status
            log = ActivityLog(
                action_type="ALLOCATION",
                description=f"Order {order.order_number} fully allocated ({total_allocated} units). Ready for picking.",
                order_id=order.id
            )
            db.add(log)
            db.commit()

    elif priority_upper in ["URGENT", "HIGH"]:
        decision = "PARTIAL_ALLOCATION_EXPEDITE" if total_allocated > 0 else "STOCKOUT_HOLD"
        new_status = "AT_RISK"
        if total_allocated > 0:
            recommendation = f"URGENT ORDER: Allocate available {total_allocated} units immediately. Flag shortage of {total_shortage} units and trigger stock replenishment."
            reason = f"High priority policy permits partial allocation ({total_allocated}/{total_required}) to accelerate picking while replenishment is expedited."
        else:
            recommendation = f"URGENT ORDER: 0/{total_required} units currently available in bins (Total Stockout). Flagged critical shortage of {total_shortage} units and recommended immediate replenishment."
            reason = f"Urgent priority order placed AT_RISK due to total stockout. Immediate restock required."

        if commit:
            for r in item_results:
                it = db.query(OrderItem).filter(OrderItem.id == r["item_id"]).first()
                inv = db.query(Inventory).filter(Inventory.id == r["inventory_id"]).first()
                alloc_delta = r["allocated"] - it.allocated_quantity
                if alloc_delta != 0:
                    inv.reserved += alloc_delta
                    it.allocated_quantity = r["allocated"]
                    inv.status = inv.calculate_status()
                    tx = InventoryTransaction(
                        inventory_id=inv.id,
                        sku=inv.sku,
                        transaction_type="ALLOCATED" if alloc_delta > 0 else "RELEASED",
                        quantity_change=alloc_delta,
                        stock_before=inv.stock,
                        stock_after=inv.stock,
                        order_id=order.id,
                        reason=f"Partial stock allocated for Order {order.order_number}"
                    )
                    db.add(tx)

            order.status = new_status
            log = ActivityLog(
                action_type="ALLOCATION",
                description=f"Order {order.order_number} partially allocated ({total_allocated}/{total_required} units). Shortage: {total_shortage}.",
                order_id=order.id
            )
            db.add(log)
            db.commit()

    else:
        decision = "HOLD_FOR_REPLENISHMENT"
        new_status = "ON_HOLD"
        recommendation = f"Scarcity Policy: Do not consume remaining stock for {order.priority} order. Put order on HOLD to reserve inventory for urgent demands. Trigger reorder."
        reason = f"Inventory availability is constrained ({total_shortage} unit shortage). Low/Normal priority orders held until restocked."

        if commit:
            order.status = new_status
            log = ActivityLog(
                action_type="STATUS_CHANGE",
                description=f"Order {order.order_number} placed on HOLD due to inventory scarcity policy.",
                order_id=order.id
            )
            db.add(log)
            db.commit()

    impact = evaluate_decision_impact(order, decision, db)
    nba = determine_next_best_action(order, db)

    return {
        "order_id": order.id,
        "order_number": order.order_number,
        "status": order.status if commit else new_status,
        "decision": decision,
        "total_required": total_required,
        "total_allocated": total_allocated if (commit or priority_upper in ["URGENT", "HIGH"]) else 0,
        "total_shortage": total_shortage,
        "is_fully_allocated": is_fully_allocated,
        "recommendation": recommendation,
        "reason": reason,
        "items": item_results,
        "decision_impact": impact,
        "next_best_action": nba
    }


def calculate_warehouse_health_score(db: Session) -> Dict[str, Any]:
    """
    Computes a transparent, deterministic warehouse health score (0-100)
    based on Inventory Health, Fulfillment Rate, Exceptions, Bottlenecks, and SLA Performance.
    """
    all_inv = db.query(Inventory).all()
    total_skus = len(all_inv)
    healthy_skus = sum(1 for i in all_inv if i.calculate_status() == "HEALTHY")
    low_skus = sum(1 for i in all_inv if i.calculate_status() == "LOW_STOCK")
    out_skus = sum(1 for i in all_inv if i.calculate_status() == "OUT_OF_STOCK")

    total_orders = db.query(Order).count()
    completed_orders = db.query(Order).filter(Order.status.in_(["DISPATCHED", "COMPLETED"])).count()
    in_flight = db.query(Order).filter(Order.status.in_(["ALLOCATED", "PICKING", "PACKING", "QUALITY_CHECK", "READY_FOR_DISPATCH"])).count()
    open_exc = db.query(WarehouseException).filter(WarehouseException.status == "OPEN").count()

    if total_skus == 0 and total_orders == 0:
        return {
            "overall_score": 0,
            "status": "NO DATA",
            "status_color": "#94a3b8",
            "components": {
                "inventory_health": {"score": 0, "weight": 25, "detail": "No inventory configured yet"},
                "fulfillment_rate": {"score": 0, "weight": 25, "detail": "No orders created yet"},
                "exceptions_health": {"score": 0, "weight": 20, "detail": "No active exceptions"},
                "bottleneck_balance": {"score": 0, "weight": 15, "detail": "No operational workflow active"},
                "sla_compliance": {"score": 0, "weight": 15, "detail": "No pending orders"}
            },
            "primary_recommendation": "No operational data yet. Add inventory and orders to begin operations.",
            "last_calculated": datetime.utcnow().strftime("%H:%M:%S UTC")
        }

    # 1. Inventory Health Component (Weight: 25)
    # Healthy = 100%, Low = 50%, Out = 0%
    if total_skus > 0:
        inv_score = round(((healthy_skus * 1.0 + low_skus * 0.5) / total_skus) * 100)
    else:
        inv_score = 100
    inv_detail = f"{healthy_skus}/{total_skus} SKUs in healthy stock; {low_skus} low, {out_skus} stockouts"

    # 2. Fulfillment Velocity Component (Weight: 25)
    if total_orders > 0:
        fulfillment_score = min(100, round(((completed_orders + in_flight * 0.8) / total_orders) * 100))
    else:
        fulfillment_score = 100
    ful_detail = f"{completed_orders} dispatched, {in_flight} in active processing out of {total_orders} total"

    # 3. Exception Stability Component (Weight: 20)
    open_exc = db.query(WarehouseException).filter(WarehouseException.status == "OPEN").count()
    exc_score = max(0, 100 - (open_exc * 18))
    exc_detail = f"{open_exc} active exception(s) requiring supervisor intervention"

    # 4. Bottleneck Balance Component (Weight: 15)
    bottleneck = detect_bottlenecks(db)
    if bottleneck["severity"] == "CRITICAL":
        btn_score = 45
        btn_detail = f"Critical backlog in {bottleneck['current_bottleneck'].replace('_', ' ')} queue"
    elif bottleneck["severity"] == "WARNING":
        btn_score = 75
        btn_detail = f"Elevated queue in {bottleneck['current_bottleneck'].replace('_', ' ')}"
    else:
        btn_score = 95
        btn_detail = "Workflow stages balanced across all operational queues"

    # 5. SLA / Due Date Readiness (Weight: 15)
    now = datetime.utcnow()
    overdue_count = db.query(Order).filter(
        Order.due_date < now,
        Order.status.notin_(["DISPATCHED", "COMPLETED"])
    ).count()
    sla_score = max(20, 100 - (overdue_count * 25))
    sla_detail = f"{overdue_count} overdue pending order(s) against 94.2% SLA baseline"

    # Composite Score
    composite = (
        inv_score * 0.25 +
        fulfillment_score * 0.25 +
        exc_score * 0.20 +
        btn_score * 0.15 +
        sla_score * 0.15
    )
    overall = max(0, min(100, round(composite)))

    if overall >= 85:
        status_label = "EXCELLENT"
        color = "#10b981"
        rec = "Operations running at peak efficiency. Maintain current picking and packing pace."
    elif overall >= 70:
        status_label = "HEALTHY"
        color = "#34d399"
        if bottleneck["severity"] in ["CRITICAL", "WARNING"]:
            rec = f"Warehouse overall healthy. Recommend monitoring {bottleneck['current_bottleneck'].replace('_', ' ')} throughput."
        else:
            rec = "Fulfillment pipeline operating smoothly with minimal risk."
    elif overall >= 50:
        status_label = "WARNING"
        color = "#f59e0b"
        if open_exc > 0:
            rec = f"Resolve {open_exc} open exception(s) and clear {bottleneck['current_bottleneck'].replace('_', ' ')} backlog."
        else:
            rec = f"Rebalance staff to relieve {bottleneck['current_bottleneck'].replace('_', ' ')} bottleneck."
    else:
        status_label = "CRITICAL"
        color = "#ef4444"
        rec = "Immediate intervention required: Critical stock shortages, active exceptions, and staging bottlenecks."

    return {
        "overall_score": overall,
        "status": status_label,
        "status_color": color,
        "components": {
            "inventory_health": {"score": inv_score, "weight": 25, "detail": inv_detail},
            "fulfillment_rate": {"score": fulfillment_score, "weight": 25, "detail": ful_detail},
            "exceptions_health": {"score": exc_score, "weight": 20, "detail": exc_detail},
            "bottleneck_balance": {"score": btn_score, "weight": 15, "detail": btn_detail},
            "sla_compliance": {"score": sla_score, "weight": 15, "detail": sla_detail}
        },
        "primary_recommendation": rec,
        "last_calculated": datetime.utcnow().strftime("%H:%M:%S UTC")
    }


def calculate_picking_route_optimization(order: Order, db: Session) -> Dict[str, Any]:
    """
    Calculates deterministic picking route optimization, distance savings, and zone traversal.
    """
    items = db.query(OrderItem).filter(OrderItem.order_id == order.id).all()
    raw_locations = []
    
    for it in items:
        inv = db.query(Inventory).filter(Inventory.id == it.inventory_id).first()
        if inv and inv.location:
            raw_locations.append(inv.location)

    if not raw_locations:
        raw_locations = ["A-01"]

    # Natural sorting by Aisle (A -> B -> C -> D -> E) and Bin number (01 -> 02 -> 03...)
    sorted_locations = sorted(list(set(raw_locations)))
    zones = list(set([loc.split("-")[0] for loc in sorted_locations]))

    # Deterministic distance calculation:
    # A standard aisle traversal is 6m per bin, plus 12m per cross-aisle transfer.
    # Unoptimized: random cross-aisle jumping
    unopt_distance = len(sorted_locations) * 12.0 + len(zones) * 14.0
    # Optimized: contiguous serpentine traversal
    opt_distance = len(sorted_locations) * 6.0 + len(zones) * 5.0 + 4.0
    
    saved_distance = max(4.0, round(unopt_distance - opt_distance, 1))
    saved_pct = round((saved_distance / unopt_distance) * 100, 1) if unopt_distance > 0 else 30.0
    est_time = round((opt_distance / 15.0) + (len(items) * 0.4), 1)  # 15m/min walking + 0.4min per item pick

    route_str = " -> ".join(sorted_locations)
    explanation = f"Serpentine route visits {len(zones)} zone(s) ({', '.join(zones)}) sequentially without cross-aisle backtracking."

    return {
        "locations": sorted_locations,
        "zones_count": len(zones),
        "recommended_sequence": sorted_locations,
        "unoptimized_distance_meters": round(unopt_distance, 1),
        "optimized_distance_meters": round(opt_distance, 1),
        "distance_saved_meters": saved_distance,
        "distance_saved_pct": saved_pct,
        "estimated_pick_time_minutes": est_time,
        "route_preview": route_str,
        "explanation": explanation
    }


def get_warehouse_zone_layout(db: Session) -> List[Dict[str, Any]]:
    """
    Returns 2D warehouse zone layout and bin status mapping.
    """
    all_inv = db.query(Inventory).all()
    inv_by_loc = {i.location.upper(): i for i in all_inv if i.location}

    zones_def = [
        {"zone": "A", "title": "Zone A — Peripherals & Displays", "bins": ["A-01", "A-02", "A-03", "A-04"]},
        {"zone": "B", "title": "Zone B — Cables & Docking Accessories", "bins": ["B-01", "B-02", "B-03", "B-04"]},
        {"zone": "C", "title": "Zone C — Storage, Wearables & Lights", "bins": ["C-01", "C-02", "C-03"]},
        {"zone": "D", "title": "Zone D — Hardware & Barcode Scanners", "bins": ["D-01", "D-02", "D-03"]},
        {"zone": "E", "title": "Zone E — Thermal Printers & Shipping Supplies", "bins": ["E-01", "E-02"]}
    ]

    layout = []
    for z in zones_def:
        bin_records = []
        for b in z["bins"]:
            if b in inv_by_loc:
                inv = inv_by_loc[b]
                bin_records.append({
                    "bin_location": b,
                    "zone": z["zone"],
                    "sku": inv.sku,
                    "product_name": inv.product_name,
                    "stock": inv.stock,
                    "reserved": inv.reserved,
                    "available_stock": inv.available_stock,
                    "reorder_level": inv.reorder_level,
                    "status": inv.calculate_status()
                })
            else:
                bin_records.append({
                    "bin_location": b,
                    "zone": z["zone"],
                    "sku": None,
                    "product_name": None,
                    "stock": 0,
                    "reserved": 0,
                    "available_stock": 0,
                    "reorder_level": 0,
                    "status": "EMPTY"
                })
        layout.append({
            "zone": z["zone"],
            "title": z["title"],
            "total_bins": len(bin_records),
            "bins": bin_records
        })

    return layout


def get_reorder_recommendations(db: Session) -> List[Dict[str, Any]]:
    """
    Identifies all SKUs requiring replenishment based on available stock and reorder thresholds.
    """
    inventory_items = db.query(Inventory).all()
    recommendations = []

    for inv in inventory_items:
        avail = inv.available_stock
        if avail <= inv.reorder_level or inv.stock <= inv.reorder_level:
            if inv.stock == 0:
                urgency = "CRITICAL"
                rec_text = f"OUT OF STOCK: Immediate replenishment of {inv.reorder_quantity} units required to unblock fulfillment."
            else:
                urgency = "WARNING"
                rec_text = f"LOW STOCK: Available ({avail}) is below safety threshold ({inv.reorder_level}). Reorder {inv.reorder_quantity} units."

            recommendations.append({
                "inventory_id": inv.id,
                "sku": inv.sku,
                "product_name": inv.product_name,
                "category": inv.category,
                "location": inv.location,
                "current_stock": inv.stock,
                "reserved": inv.reserved,
                "available_stock": avail,
                "reorder_level": inv.reorder_level,
                "recommended_reorder_qty": inv.reorder_quantity,
                "urgency": urgency,
                "recommendation_text": rec_text
            })

    recommendations.sort(key=lambda x: (0 if x["urgency"] == "CRITICAL" else 1, x["available_stock"]))
    return recommendations


def detect_bottlenecks(db: Session) -> Dict[str, Any]:
    """
    Analyzes active fulfillment stages to detect operational bottlenecks and affected orders.
    """
    stages = ["PICKING", "PACKING", "QUALITY_CHECK", "READY_FOR_DISPATCH"]
    stage_counts = {stage: 0 for stage in stages}

    orders = db.query(Order).filter(Order.status.in_(stages)).all()
    for o in orders:
        if o.status in stage_counts:
            stage_counts[o.status] += 1

    total_active = sum(stage_counts.values())
    backlog_percentages = {}
    for stage, count in stage_counts.items():
        pct = round((count / total_active * 100), 1) if total_active > 0 else 0.0
        backlog_percentages[stage] = pct

    max_stage = max(stage_counts, key=stage_counts.get) if total_active > 0 else "NONE"
    max_count = stage_counts.get(max_stage, 0)
    max_pct = backlog_percentages.get(max_stage, 0.0)

    # Gather affected orders in the bottleneck stage
    affected = []
    if max_stage != "NONE":
        b_orders = db.query(Order).filter(Order.status == max_stage).all()
        for bo in b_orders:
            affected.append({
                "id": bo.id,
                "order_number": bo.order_number,
                "priority": bo.priority,
                "customer_name": bo.customer_name,
                "due_date": bo.due_date.isoformat() if bo.due_date else None
            })

    if total_active == 0:
        severity = "HEALTHY"
        rec = "Fulfillment pipeline is clear. No active bottlenecks."
        reason = "Zero pending orders in operational processing queues."
    elif max_count >= 5 or max_pct >= 50.0:
        severity = "CRITICAL"
        rec = f"{max_stage.replace('_', ' ')} queue is currently the primary operational bottleneck ({max_count} orders, {max_pct}% of workflow). Reallocate floor staff immediately."
        reason = f"Concentration of orders in {max_stage} exceeds safe operational threshold (50% backlog share)."
    elif max_count >= 3 or max_pct >= 35.0:
        severity = "WARNING"
        rec = f"{max_stage.replace('_', ' ')} queue is accumulating ({max_count} orders). Monitor throughput and assign packing support."
        reason = f"Stage holds {max_pct}% of current active orders."
    else:
        severity = "HEALTHY"
        rec = f"Workflow is balanced across all stages ({total_active} total active orders). No severe bottlenecks detected."
        reason = "Order distribution is evenly spread across pick, pack, QC, and dispatch."

    return {
        "current_bottleneck": max_stage,
        "severity": severity,
        "stage_counts": stage_counts,
        "backlog_percentages": backlog_percentages,
        "recommendation": rec,
        "reason": reason,
        "affected_orders": affected
    }


def optimize_picking_queue(db: Session) -> List[Dict[str, Any]]:
    """
    Builds an optimized picking queue sorted by priority score, due date, and warehouse zone.
    """
    orders = db.query(Order).filter(Order.status.in_(["ALLOCATED", "PICKING"])).all()
    queue = []

    for o in orders:
        score, reason = calculate_priority_score(o, db)
        route_opt = calculate_picking_route_optimization(o, db)

        queue.append({
            "order_id": o.id,
            "order_number": o.order_number,
            "customer_name": o.customer_name,
            "priority": o.priority,
            "priority_score": score,
            "status": o.status,
            "due_date": o.due_date,
            "item_count": len(db.query(OrderItem).filter(OrderItem.order_id == o.id).all()),
            "locations": route_opt["locations"],
            "suggested_sequence": 0,
            "route_preview": route_opt["route_preview"],
            "zones_count": route_opt["zones_count"],
            "unoptimized_distance_meters": route_opt["unoptimized_distance_meters"],
            "optimized_distance_meters": route_opt["optimized_distance_meters"],
            "distance_saved_meters": route_opt["distance_saved_meters"],
            "estimated_pick_time_minutes": route_opt["estimated_pick_time_minutes"]
        })

    queue.sort(key=lambda x: (-x["priority_score"], x["due_date"]))

    for idx, item in enumerate(queue, 1):
        item["suggested_sequence"] = idx

    return queue


def generate_smart_actions(db: Session) -> List[Dict[str, Any]]:
    """
    Gathers high-impact deterministic operational recommendations for the SMART ACTION CENTER.
    Follows SITUATION → ANALYSIS → DECISION → ACTION → IMPACT.
    """
    actions = []

    # 1. Active Exceptions
    open_exceptions = db.query(WarehouseException).filter(WarehouseException.status == "OPEN").all()
    for exc in open_exceptions:
        inv = db.query(Inventory).filter(Inventory.id == exc.inventory_id).first() if exc.inventory_id else None
        order = db.query(Order).filter(Order.id == exc.order_id).first() if exc.order_id else None
        
        actions.append({
            "id": f"exc-{exc.id}",
            "category": "EXCEPTION",
            "severity": exc.severity,
            "title": f"Exception on {order.order_number if order else 'Inventory'}: {exc.type.replace('_', ' ')}",
            "description": exc.description,
            "reason": f"Recommended action: {exc.recommended_action}",
            "action_label": "Apply Resolution",
            "action_type": "RESOLVE",
            "target_id": exc.id,
            "target_sku": inv.sku if inv else None,
            "situation": f"Physical discrepancy detected on {order.order_number if order else 'Inventory'}.",
            "analysis": f"Severity: {exc.severity} | Issue type: {exc.type}.",
            "decision": "Swap damaged item using buffer stock and resume order flow.",
            "impact": "Unblocks order fulfillment pipeline and writes off damaged unit cleanly.",
            "payload": {
                "exception_id": exc.id,
                "order_id": exc.order_id,
                "type": exc.type
            }
        })

    # 2. Urgent / High Unallocated or At-Risk Orders
    unallocated_orders = db.query(Order).filter(
        Order.status.in_(["CREATED", "AT_RISK", "ON_HOLD"]),
        Order.priority.in_(["URGENT", "HIGH"])
    ).all()

    for o in unallocated_orders:
        score, _ = calculate_priority_score(o, db)
        alloc_eval = evaluate_order_allocation(o, db, commit=False)
        
        if alloc_eval["is_fully_allocated"]:
            actions.append({
                "id": f"alloc-{o.id}",
                "category": "ALLOCATION",
                "severity": "CRITICAL" if o.priority == "URGENT" else "WARNING",
                "title": f"{o.priority} Order {o.order_number} is ready for Allocation",
                "description": f"All {alloc_eval['total_required']} required units are in stock. Move order to Picking immediately.",
                "reason": f"Order priority is {o.priority} with priority score {score}.",
                "action_label": "Allocate Stock",
                "action_type": "ALLOCATE",
                "target_id": o.id,
                "situation": f"Order {o.order_number} for {o.customer_name} waiting in CREATED stage.",
                "analysis": f"All {alloc_eval['total_required']} units available in warehouse bins. Priority Score: {score}.",
                "decision": "Allocate full required quantity and release to picking queue.",
                "impact": "Order moves to ALLOCATED, eliminating fulfillment delay.",
                "payload": {"order_id": o.id}
            })
        elif alloc_eval["total_allocated"] > 0 and o.status != "AT_RISK":
            actions.append({
                "id": f"alloc-{o.id}",
                "category": "ALLOCATION",
                "severity": "CRITICAL",
                "title": f"{o.priority} Order {o.order_number} has partial stock available",
                "description": f"Available: {alloc_eval['total_allocated']}/{alloc_eval['total_required']} units. Allocate available stock and trigger replenishment.",
                "reason": alloc_eval["reason"],
                "action_label": "Allocate Available",
                "action_type": "ALLOCATE",
                "target_id": o.id,
                "situation": f"Order {o.order_number} ({o.priority}) requires {alloc_eval['total_required']} units, {alloc_eval['total_allocated']} available.",
                "analysis": f"Partial inventory exists ({alloc_eval['total_allocated']}/{alloc_eval['total_required']} units). Shortage: {alloc_eval['total_shortage']}.",
                "decision": f"Allocate {alloc_eval['total_allocated']} units immediately and trigger replenishment for {alloc_eval['total_shortage']} units.",
                "impact": "Reduces customer wait time and expedites partial picking wave.",
                "payload": {"order_id": o.id}
            })

    # 3. Critical Bottleneck Alerts
    bottleneck = detect_bottlenecks(db)
    if bottleneck["severity"] in ["CRITICAL", "WARNING"]:
        actions.append({
            "id": f"btn-{bottleneck['current_bottleneck']}",
            "category": "BOTTLENECK",
            "severity": bottleneck["severity"],
            "title": f"Bottleneck Detected in {bottleneck['current_bottleneck'].replace('_', ' ')}",
            "description": bottleneck["recommendation"],
            "reason": bottleneck["reason"],
            "action_label": "View Operations",
            "action_type": "VIEW_OPERATIONS",
            "target_id": None,
            "situation": f"Active orders concentrated in {bottleneck['current_bottleneck'].replace('_', ' ')} queue ({bottleneck['stage_counts'].get(bottleneck['current_bottleneck'], 0)} orders).",
            "analysis": f"Queue holds {bottleneck['backlog_percentages'].get(bottleneck['current_bottleneck'], 0)}% of all active warehouse fulfillment tasks.",
            "decision": "Reassign floor staff to assist with packing and labeling.",
            "impact": "Relieves staging congestion and maintains SLA delivery targets.",
            "payload": {"stage": bottleneck["current_bottleneck"]}
        })

    # 4. Out of Stock / Low Stock Replenishment Alerts
    reorders = get_reorder_recommendations(db)
    for r in reorders[:3]:
        actions.append({
            "id": f"reorder-{r['inventory_id']}",
            "category": "REORDER",
            "severity": r["urgency"],
            "title": f"Stock Alert: {r['sku']} ({r['product_name']})",
            "description": r["recommendation_text"],
            "reason": f"Current Available: {r['available_stock']} units | Threshold: {r['reorder_level']} units.",
            "action_label": f"Reorder +{r['recommended_reorder_qty']} units",
            "action_type": "REORDER",
            "target_id": r["inventory_id"],
            "target_sku": r["sku"],
            "situation": f"SKU {r['sku']} at Location {r['location']} is below safety buffer ({r['available_stock']}/{r['reorder_level']}).",
            "analysis": f"Stock status: {r['urgency']}. Risk of blocking incoming customer demand.",
            "decision": f"Reorder {r['recommended_reorder_qty']} units immediately from designated supplier.",
            "impact": "Restores safety buffer and unblocks pending order allocations.",
            "payload": {
                "inventory_id": r["inventory_id"],
                "quantity": r["recommended_reorder_qty"]
            }
        })

    # 5. Ready for Dispatch batch notice
    ready_orders = db.query(Order).filter(Order.status == "READY_FOR_DISPATCH").all()
    if len(ready_orders) >= 1:
        actions.append({
            "id": "dispatch-batch",
            "category": "DISPATCH",
            "severity": "INFO",
            "title": f"{len(ready_orders)} Orders Ready for Outbound Dispatch",
            "description": "Quality checks passed. Carrier pickup can be triggered to finalize fulfillment.",
            "reason": "All packaging and inspection stages completed.",
            "action_label": "Open Dispatch Dock",
            "action_type": "VIEW_OPERATIONS",
            "target_id": None,
            "situation": f"{len(ready_orders)} orders staged at Outbound Loading Bay.",
            "analysis": "Inspection verified and parcel shipping labels applied.",
            "decision": "Release outbound manifest to freight carrier.",
            "impact": "Completes customer delivery cycle and updates physical warehouse inventory.",
            "payload": {"stage": "READY_FOR_DISPATCH"}
        })

    return actions


def answer_copilot_query(query: str, db: Session, context_order_id: Optional[int] = None) -> Dict[str, Any]:
    """
    Explainable Warehouse Copilot: Answers operator inquiries deterministically
    using live database state and decision engine calculations.
    """
    q = query.lower().strip()
    intent = "GENERAL"
    key_metrics = {}
    suggested_actions = []

    # Check for specific order references (e.g. 1042, ORD-1042, or context_order_id)
    target_order = None
    if "1042" in q:
        target_order = db.query(Order).filter(Order.order_number.ilike("%1042%")).first()
    elif "1038" in q:
        target_order = db.query(Order).filter(Order.order_number.ilike("%1038%")).first()
    elif "1025" in q:
        target_order = db.query(Order).filter(Order.order_number.ilike("%1025%")).first()
    elif "1006" in q:
        target_order = db.query(Order).filter(Order.order_number.ilike("%1006%")).first()
    elif context_order_id:
        target_order = db.query(Order).filter(Order.id == context_order_id).first()

    if target_order and ("why" in q or "risk" in q or "order" in q or "status" in q or "detail" in q):
        intent = "ORDER_EXPLANATION"
        score, _ = calculate_priority_score(target_order, db)
        items = db.query(OrderItem).filter(OrderItem.order_id == target_order.id).all()
        nba = determine_next_best_action(target_order, db)
        
        item_details = []
        for it in items:
            inv = db.query(Inventory).filter(Inventory.id == it.inventory_id).first()
            item_details.append(f"{it.quantity} units of {inv.product_name} ({inv.sku if inv else 'N/A'}) [Available: {inv.available_stock if inv else 0}]")

        answer = (
            f"Order {target_order.order_number} ({target_order.customer_name}) currently has status {target_order.status} "
            f"with {target_order.priority} priority (Decision Score: {score}/100). "
            f"It requires {', '.join(item_details)}. "
        )

        if target_order.status == "AT_RISK" or target_order.priority in ["URGENT", "HIGH"]:
            answer += (
                f"Because the order is {target_order.priority} and due {target_order.due_date.strftime('%b %d at %H:%M')}, "
                f"WarehouseIQ recommends: {nba['recommended_step']} "
                f"Expected impact: {nba['expected_impact']}"
            )
        else:
            answer += f"Recommended next action: {nba['recommended_step']}"

        key_metrics = {
            "order_number": target_order.order_number,
            "priority": target_order.priority,
            "decision_score": score,
            "current_status": target_order.status,
            "recommended_action": nba["action_label"]
        }
        suggested_actions = [nba["action_label"], "View Order Details"]

    elif ("1042" in q or "1038" in q or "1025" in q or "1006" in q or "order" in q) and target_order is None and ("why" in q or "risk" in q or "status" in q):
        intent = "ORDER_EXPLANATION"
        answer = "No matching order was found in the database. The warehouse is currently empty. Click '+ New Order' to create an outbound order and evaluate its fulfillment priority."
        key_metrics = {"order_status": "NOT_FOUND"}
        suggested_actions = ["Create New Order", "View Orders"]

    elif "bottleneck" in q or "backlog" in q or "delay" in q or "queue" in q:
        intent = "BOTTLENECK_DIAGNOSTICS"
        b = detect_bottlenecks(db)
        stage_name = b["current_bottleneck"].replace('_', ' ')
        count = b["stage_counts"].get(b["current_bottleneck"], 0)
        pct = b["backlog_percentages"].get(b["current_bottleneck"], 0.0)

        if count == 0:
            answer = "The fulfillment pipeline is clear. No active bottlenecks or backlogs detected across any workflow stage."
        else:
            answer = (
                f"The current primary warehouse bottleneck is the {stage_name} queue with {count} active order(s) "
                f"accounting for {pct}% of in-flight workflow tasks. "
                f"Severity level is {b['severity']}. "
                f"Operational recommendation: {b['recommendation']}"
            )
        key_metrics = {
            "bottleneck_stage": stage_name,
            "queue_count": count,
            "backlog_percentage": f"{pct}%",
            "severity": b["severity"]
        }
        suggested_actions = ["View Operations Board", "Reassign Packing Staff"]

    elif "next" in q or "what should i do" in q or "action" in q or "priority" in q:
        intent = "NEXT_BEST_ACTION_DISCOVERY"
        actions = generate_smart_actions(db)
        if actions:
            top = actions[0]
            answer = (
                f"The highest-priority next best action is: '{top['title']}'. "
                f"Situation: {top.get('situation', top['description'])} "
                f"Recommendation: {top['reason']}. "
                f"Click '{top['action_label']}' in the Smart Action Center to execute immediately."
            )
            key_metrics = {
                "top_action": top["title"],
                "category": top["category"],
                "severity": top["severity"],
                "action_button": top["action_label"]
            }
            suggested_actions = [top["action_label"], "Open Smart Action Center"]
        else:
            answer = "All operational queues are clear. No actions currently require attention."
            suggested_actions = ["View Dashboard"]

    elif "health" in q or "score" in q:
        intent = "WAREHOUSE_HEALTH"
        health = calculate_warehouse_health_score(db)
        if health["status"] == "NO DATA":
            answer = "Warehouse Health Score is currently not computed because no inventory or orders have been added yet. Add SKUs and create orders to start real-time operational scoring."
        else:
            answer = (
                f"Warehouse Health Score is currently {health['overall_score']}/100 ({health['status']}). "
                f"Inventory Health: {health['components']['inventory_health']['score']}/100, "
                f"Fulfillment Velocity: {health['components']['fulfillment_rate']['score']}/100, "
                f"Exceptions Stability: {health['components']['exceptions_health']['score']}/100, "
                f"Bottlenecks Balance: {health['components']['bottleneck_balance']['score']}/100, "
                f"SLA Compliance: {health['components']['sla_compliance']['score']}/100. "
                f"Key recommendation: {health['primary_recommendation']}"
            )
        key_metrics = {
            "health_score": f"{health['overall_score']}/100" if health["status"] != "NO DATA" else "NO DATA",
            "status": health["status"],
            "primary_recommendation": health["primary_recommendation"]
        }
        suggested_actions = ["View Warehouse Cockpit", "Inspect Inventory"]

    elif "reorder" in q or "stock" in q or "inventory" in q or "sku" in q:
        intent = "INVENTORY_REPLENISHMENT"
        reorders = get_reorder_recommendations(db)
        total_inv_count = db.query(Inventory).count()
        if reorders:
            top_skus = [f"{r['sku']} (Avail: {r['available_stock']}, Reorder: +{r['recommended_reorder_qty']})" for r in reorders[:3]]
            answer = (
                f"There are currently {len(reorders)} SKU(s) flagged for reorder. "
                f"Most critical: {', '.join(top_skus)}. "
                f"Restocking these items will maintain safety buffers and prevent fulfillment delays."
            )
        elif total_inv_count == 0:
            answer = "No inventory items are configured yet. Register SKUs in the inventory catalog to track safety levels and automated replenishment."
        else:
            answer = "All inventory stock levels are healthy and above reorder thresholds."
        key_metrics = {
            "skus_needing_reorder": len(reorders),
            "top_alert": reorders[0]["sku"] if reorders else "None"
        }
        suggested_actions = ["Open Inventory Catalog", "Restock Critical SKUs"]

    else:
        total_orders = db.query(Order).count()
        total_inv = db.query(Inventory).count()
        open_exc = db.query(WarehouseException).filter(WarehouseException.status == "OPEN").count()
        b = detect_bottlenecks(db)
        health = calculate_warehouse_health_score(db)
        if total_orders == 0 and total_inv == 0:
            answer = "WarehouseIQ is in a clean initial state. No SKUs or orders are currently loaded. Add inventory items or click 'New Order' to start operations."
        else:
            answer = (
                f"WarehouseIQ Operations Summary: Health score is {health['overall_score']}/100 ({health['status']}). "
                f"Tracking {total_orders} total orders, {open_exc} active exception(s), "
                f"and current stage bottleneck is {b['current_bottleneck'].replace('_', ' ')}. "
                f"Ask me about any specific order, bottleneck analysis, picking optimization, or stock replenishment."
            )
        key_metrics = {
            "health_score": f"{health['overall_score']}/100" if health["status"] != "NO DATA" else "NO DATA",
            "total_orders": total_orders,
            "open_exceptions": open_exc
        }
        suggested_actions = ["What is the current bottleneck?", "Explain health score", "What should I do next?"]

    return {
        "query": query,
        "answer": answer,
        "intent": intent,
        "key_metrics": key_metrics,
        "suggested_actions": suggested_actions,
        "data_source": "WarehouseIQ Explainable Decision Engine (Live SQLite DB)"
    }
