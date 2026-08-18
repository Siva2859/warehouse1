from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from .database import engine, Base, SessionLocal
from .models import Inventory, Order, OrderItem, WarehouseException, ActivityLog, User, InventoryTransaction
from .decision_engine import calculate_priority_score
from .auth import seed_default_admin


def clear_database(db: Session = None) -> None:
    """
    Cleans the database completely, removing all orders, items, inventory,
    exceptions, and activity logs. Leaves a clean, empty warehouse.
    Re-seeds default administrator.
    """
    close_at_end = False
    if db is None:
        db = SessionLocal()
        close_at_end = True

    try:
        # Drop and recreate all tables for a fresh clean state
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        seed_default_admin()
    finally:
        if close_at_end:
            db.close()


def seed_database(db: Session = None) -> None:
    """
    Seeds the database with realistic, high-impact warehouse data.
    Used for automated tests and explicit demonstration scenarios.
    """
    close_at_end = False
    if db is None:
        db = SessionLocal()
        close_at_end = True

    try:
        # Re-create tables
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        seed_default_admin()

        now = datetime.utcnow()

        # 1. Seed Inventory (16 realistic SKUs)
        inventory_data = [
            # Low stock SKU for partial allocation demo
            Inventory(
                sku="SKU-KB02",
                product_name="Wireless Mechanical Pro Keyboard",
                category="Peripherals",
                location="A-01",
                stock=7,
                reserved=0,
                reorder_level=10,
                reorder_quantity=25,
                price=89.99,
                status="LOW_STOCK"
            ),
            Inventory(
                sku="SKU-MS01",
                product_name="Ergonomic Laser Precision Mouse",
                category="Peripherals",
                location="A-02",
                stock=45,
                reserved=5,
                reorder_level=15,
                reorder_quantity=50,
                price=49.99,
                status="HEALTHY"
            ),
            # Out of Stock SKU
            Inventory(
                sku="SKU-MN04",
                product_name="27-inch Ultra-HD 4K Monitor",
                category="Displays",
                location="A-03",
                stock=0,
                reserved=0,
                reorder_level=5,
                reorder_quantity=15,
                price=349.99,
                status="OUT_OF_STOCK"
            ),
            # Alternative replacement bin SKU
            Inventory(
                sku="SKU-KB02-ALT",
                product_name="Wireless Mechanical Keyboard (Buffer Stock)",
                category="Peripherals",
                location="B-04",
                stock=6,
                reserved=0,
                reorder_level=2,
                reorder_quantity=10,
                price=89.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-HP09",
                product_name="Noise-Cancelling Studio Headset",
                category="Audio",
                location="A-04",
                stock=18,
                reserved=2,
                reorder_level=8,
                reorder_quantity=20,
                price=129.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-CB01",
                product_name="Thunderbolt 4 High-Speed Cable (2m)",
                category="Cables",
                location="B-01",
                stock=120,
                reserved=4,
                reorder_level=30,
                reorder_quantity=100,
                price=19.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-DK03",
                product_name="Aluminum 10-in-1 Laptop Dock",
                category="Accessories",
                location="B-02",
                stock=22,
                reserved=1,
                reorder_level=10,
                reorder_quantity=30,
                price=149.99,
                status="HEALTHY"
            ),
            # Low Stock SKU
            Inventory(
                sku="SKU-WB05",
                product_name="1080p 60fps Pro Streaming Webcam",
                category="Video",
                location="B-03",
                stock=4,
                reserved=0,
                reorder_level=10,
                reorder_quantity=25,
                price=69.99,
                status="LOW_STOCK"
            ),
            Inventory(
                sku="SKU-SS02",
                product_name="1TB Rugged Portable NVMe SSD",
                category="Storage",
                location="C-01",
                stock=35,
                reserved=2,
                reorder_level=10,
                reorder_quantity=40,
                price=119.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-SW08",
                product_name="Smart Wellness & Activity Tracker",
                category="Wearables",
                location="C-02",
                stock=14,
                reserved=1,
                reorder_level=10,
                reorder_quantity=30,
                price=79.99,
                status="LOW_STOCK"
            ),
            Inventory(
                sku="SKU-LP01",
                product_name="Smart LED Desk Task Light",
                category="Office",
                location="C-03",
                stock=28,
                reserved=1,
                reorder_level=8,
                reorder_quantity=20,
                price=39.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-CH07",
                product_name="3D Adjustable Ergonomic Armrests",
                category="Furniture",
                location="D-01",
                stock=12,
                reserved=0,
                reorder_level=5,
                reorder_quantity=15,
                price=59.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-ST03",
                product_name="Reinforced Heavy Shipping Tape (6pk)",
                category="Packaging",
                location="D-02",
                stock=85,
                reserved=0,
                reorder_level=20,
                reorder_quantity=50,
                price=14.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-SC09",
                product_name="Industrial Wireless 2D Barcode Scanner",
                category="Equipment",
                location="D-03",
                stock=9,
                reserved=0,
                reorder_level=5,
                reorder_quantity=15,
                price=189.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-TR02",
                product_name="Direct Thermal High-Speed Label Printer",
                category="Equipment",
                location="E-01",
                stock=16,
                reserved=0,
                reorder_level=6,
                reorder_quantity=12,
                price=219.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-LB01",
                product_name="4x6 Direct Thermal Shipping Labels (500ct)",
                category="Packaging",
                location="E-02",
                stock=240,
                reserved=0,
                reorder_level=50,
                reorder_quantity=200,
                price=8.99,
                status="HEALTHY"
            )
        ]
        db.add_all(inventory_data)
        db.commit()

        # Fetch inventory dict by SKU
        inv_map = {inv.sku: inv for inv in db.query(Inventory).all()}

        # 2. Seed Orders
        # Order 1: URGENT order with 10 units required of SKU-KB02 (only 7 available -> partial allocation demo!)
        ord1 = Order(
            order_number="ORD-1042",
            customer_name="Apex Logistics Corp",
            priority="URGENT",
            status="CREATED",
            due_date=now + timedelta(hours=2),
            total_amount=899.90,
            notes="Critical customer delivery required before 2:00 PM."
        )
        db.add(ord1)
        db.commit()
        db.add(OrderItem(order_id=ord1.id, inventory_id=inv_map["SKU-KB02"].id, quantity=10, allocated_quantity=0))

        # Order 2: HIGH order with full stock ready for allocation
        ord2 = Order(
            order_number="ORD-1038",
            customer_name="Global Tech Solutions",
            priority="HIGH",
            status="CREATED",
            due_date=now + timedelta(hours=4),
            total_amount=289.95,
            notes="Standard corporate hardware batch."
        )
        db.add(ord2)
        db.commit()
        db.add(OrderItem(order_id=ord2.id, inventory_id=inv_map["SKU-MS01"].id, quantity=2, allocated_quantity=0))
        db.add(OrderItem(order_id=ord2.id, inventory_id=inv_map["SKU-DK03"].id, quantity=1, allocated_quantity=0))
        db.add(OrderItem(order_id=ord2.id, inventory_id=inv_map["SKU-CB01"].id, quantity=2, allocated_quantity=0))

        # Order 3: NORMAL order with shortage (demonstrates Scarcity Protection Policy -> ON_HOLD)
        ord3 = Order(
            order_number="ORD-1025",
            customer_name="Zenith Retailers",
            priority="NORMAL",
            status="CREATED",
            due_date=now + timedelta(days=1),
            total_amount=559.92,
            notes="Bulk webcams request."
        )
        db.add(ord3)
        db.commit()
        db.add(OrderItem(order_id=ord3.id, inventory_id=inv_map["SKU-WB05"].id, quantity=8, allocated_quantity=0))

        # Order 4: ALLOCATED order ready for picking
        ord4 = Order(
            order_number="ORD-1011",
            customer_name="BioHealth Labs",
            priority="URGENT",
            status="ALLOCATED",
            due_date=now + timedelta(hours=3),
            total_amount=499.96,
            notes="Priority research workstation bundle."
        )
        db.add(ord4)
        db.commit()
        db.add(OrderItem(order_id=ord4.id, inventory_id=inv_map["SKU-HP09"].id, quantity=2, allocated_quantity=2))
        db.add(OrderItem(order_id=ord4.id, inventory_id=inv_map["SKU-SS02"].id, quantity=2, allocated_quantity=2))

        # Order 5: PICKING order in progress
        ord5 = Order(
            order_number="ORD-1015",
            customer_name="Pacific Enterprises",
            priority="HIGH",
            status="PICKING",
            due_date=now + timedelta(hours=5),
            total_amount=189.96,
            notes="Station 4 active pick wave."
        )
        db.add(ord5)
        db.commit()
        db.add(OrderItem(order_id=ord5.id, inventory_id=inv_map["SKU-MS01"].id, quantity=3, allocated_quantity=3))
        db.add(OrderItem(order_id=ord5.id, inventory_id=inv_map["SKU-LP01"].id, quantity=1, allocated_quantity=1))

        # Orders 6, 7, 8, 9, 10: In PACKING stage (creates real PACKING BOTTLENECK!)
        packing_orders = [
            ("ORD-1004", "Nordic Supplies", "HIGH", 179.97, now + timedelta(hours=3)),
            ("ORD-1005", "Vanguard Systems", "NORMAL", 239.98, now + timedelta(hours=6)),
            ("ORD-1006", "Cascade Logistics", "HIGH", 89.99, now + timedelta(hours=2)),
            ("ORD-1007", "Solaria Energy", "NORMAL", 149.99, now + timedelta(hours=8)),
            ("ORD-1008", "Orion Robotics", "URGENT", 469.97, now + timedelta(hours=1))
        ]
        for num, cust, prio, amt, due in packing_orders:
            ord_p = Order(
                order_number=num,
                customer_name=cust,
                priority=prio,
                status="PACKING",
                due_date=due,
                total_amount=amt
            )
            db.add(ord_p)
            db.commit()
            db.add(OrderItem(order_id=ord_p.id, inventory_id=inv_map["SKU-CB01"].id, quantity=2, allocated_quantity=2))

        # Order 11: QUALITY CHECK stage
        ord11 = Order(
            order_number="ORD-1002",
            customer_name="Starlight Media",
            priority="NORMAL",
            status="QUALITY_CHECK",
            due_date=now + timedelta(hours=7),
            total_amount=159.98
        )
        db.add(ord11)
        db.commit()
        db.add(OrderItem(order_id=ord11.id, inventory_id=inv_map["SKU-SW08"].id, quantity=1, allocated_quantity=1))

        # Order 12: READY FOR DISPATCH stage
        ord12 = Order(
            order_number="ORD-1001",
            customer_name="Metro Freight Hub",
            priority="HIGH",
            status="READY_FOR_DISPATCH",
            due_date=now + timedelta(hours=1),
            total_amount=249.99
        )
        db.add(ord12)
        db.commit()
        db.add(OrderItem(order_id=ord12.id, inventory_id=inv_map["SKU-DK03"].id, quantity=1, allocated_quantity=1))

        # Order 13 & 14: DISPATCHED / COMPLETED
        ord13 = Order(
            order_number="ORD-0995",
            customer_name="Summit Corp",
            priority="NORMAL",
            status="DISPATCHED",
            due_date=now - timedelta(hours=2),
            total_amount=89.99
        )
        db.add(ord13)
        db.commit()
        db.add(OrderItem(order_id=ord13.id, inventory_id=inv_map["SKU-LP01"].id, quantity=1, allocated_quantity=1))

        ord14 = Order(
            order_number="ORD-0990",
            customer_name="Omega Tech",
            priority="LOW",
            status="DISPATCHED",
            due_date=now - timedelta(days=1),
            total_amount=39.98
        )
        db.add(ord14)
        db.commit()
        db.add(OrderItem(order_id=ord14.id, inventory_id=inv_map["SKU-CB01"].id, quantity=2, allocated_quantity=2))

        # Compute priority scores for all orders
        all_orders = db.query(Order).all()
        for o in all_orders:
            score, reason = calculate_priority_score(o, db)
            o.priority_score = score
            o.priority_reason = reason
        db.commit()

        # 3. Seed Pre-configured Active Exception
        ord_exc = db.query(Order).filter(Order.order_number == "ORD-1006").first()
        exc = WarehouseException(
            order_id=ord_exc.id if ord_exc else None,
            inventory_id=inv_map["SKU-KB02"].id,
            type="DAMAGED_ITEM",
            description="Item unit for SKU-KB02 arrived at Packing station with cracked chassis. Damage occurred during picking at shelf A-01.",
            severity="HIGH",
            recommended_action="Replace damaged unit immediately using 1 unit from buffer stock at Location B-04 (SKU-KB02-ALT) and resume packing.",
            status="OPEN"
        )
        db.add(exc)
        db.commit()

        # 4. Activity Logs
        logs = [
            ActivityLog(action_type="SYSTEM_BOOT", description="WarehouseIQ initialized with 16 SKUs across 5 storage zones."),
            ActivityLog(action_type="ORDER_CREATED", description="Order ORD-1042 created with URGENT priority (Apex Logistics Corp).", order_id=ord1.id),
            ActivityLog(action_type="ALLOCATION", description="Order ORD-1011 fully allocated (4 units). Released to picking queue.", order_id=ord4.id),
            ActivityLog(action_type="STATUS_CHANGE", description="Order ORD-1015 advanced to PICKING stage.", order_id=ord5.id),
            ActivityLog(action_type="EXCEPTION_RAISED", description="Damaged item reported for ORD-1006 at Packing Station 2.", order_id=ord_exc.id if ord_exc else None),
            ActivityLog(action_type="DISPATCH", description="Carrier FedEX Freight picked up order ORD-0995.", order_id=ord13.id)
        ]
        db.add_all(logs)
        db.commit()

    finally:
        if close_at_end:
            db.close()


if __name__ == "__main__":
    clear_database()
    print("Database cleared to clean initial state!")
