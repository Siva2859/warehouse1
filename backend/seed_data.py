from datetime import datetime, timedelta
import random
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
    Seeds the database with a realistic, high-impact warehouse demonstration dataset.
    Populates comprehensive inventory (38 SKUs), active operational workflows,
    realistic exceptions, and rich historical order transactions.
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

        # ---------------------------------------------------------------------
        # 1. SEED INVENTORY (38 Realistic SKUs across 5 storage zones)
        # ---------------------------------------------------------------------
        inventory_data = [
            # Primary Zone A: Peripherals & Displays (Bins A-01 .. A-04)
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

            # Primary Zone B: Cables & Docking Accessories (Bins B-01 .. B-04)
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

            # Primary Zone C: Storage, Wearables & Lights (Bins C-01 .. C-03)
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
                reorder_level=15,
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

            # Primary Zone D: Hardware & Barcode Scanners (Bins D-01 .. D-03)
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

            # Primary Zone E: Thermal Printers & Shipping Supplies (Bins E-01 .. E-02)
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
            ),

            # Secondary Storage Racks & Extended Warehouse Catalog (22 additional SKUs)
            Inventory(
                sku="SKU-MN05",
                product_name="34-inch Curved UltraWide Monitor",
                category="Displays",
                location="A-03-B",
                stock=15,
                reserved=0,
                reorder_level=4,
                reorder_quantity=10,
                price=549.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-MN06",
                product_name="24-inch FHD IPS Desktop Display",
                category="Displays",
                location="A-03-C",
                stock=24,
                reserved=1,
                reorder_level=6,
                reorder_quantity=20,
                price=189.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-KB03",
                product_name="Tenkeyless Wireless RGB Keyboard",
                category="Peripherals",
                location="A-01-B",
                stock=32,
                reserved=0,
                reorder_level=8,
                reorder_quantity=25,
                price=79.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-MS02",
                product_name="Wireless Silent Click Bluetooth Mouse",
                category="Peripherals",
                location="A-02-B",
                stock=55,
                reserved=0,
                reorder_level=12,
                reorder_quantity=40,
                price=34.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-HP10",
                product_name="USB-C Conference Call Headset",
                category="Audio",
                location="A-04-B",
                stock=40,
                reserved=0,
                reorder_level=10,
                reorder_quantity=30,
                price=69.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-SP01",
                product_name="Desktop Bluetooth Stereo Soundbar",
                category="Audio",
                location="A-04-C",
                stock=22,
                reserved=0,
                reorder_level=6,
                reorder_quantity=15,
                price=89.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-CB02",
                product_name="Cat6A Shielded Gigabit Ethernet Cable (10m)",
                category="Cables",
                location="B-01-B",
                stock=150,
                reserved=0,
                reorder_level=30,
                reorder_quantity=100,
                price=14.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-CB03",
                product_name="HDMI 2.1 Ultra High Speed 8K Cable (3m)",
                category="Cables",
                location="B-01-C",
                stock=88,
                reserved=0,
                reorder_level=20,
                reorder_quantity=60,
                price=24.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-DK04",
                product_name="Triple-Display Universal USB-C Dock",
                category="Accessories",
                location="B-02-B",
                stock=18,
                reserved=0,
                reorder_level=5,
                reorder_quantity=15,
                price=199.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-ST04",
                product_name="Adjustable Aluminum Laptop Riser Stand",
                category="Accessories",
                location="B-02-C",
                stock=34,
                reserved=0,
                reorder_level=8,
                reorder_quantity=25,
                price=44.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-WB06",
                product_name="4K Ultra-HD Conference Auto-Framing Camera",
                category="Video",
                location="B-03-B",
                stock=12,
                reserved=0,
                reorder_level=4,
                reorder_quantity=10,
                price=179.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-PW02",
                product_name="1000W Modular Titanium Power Supply",
                category="Power",
                location="B-04-B",
                stock=0,
                reserved=0,
                reorder_level=4,
                reorder_quantity=12,
                price=189.99,
                status="OUT_OF_STOCK"
            ),
            Inventory(
                sku="SKU-SS03",
                product_name="2TB High-Performance NVMe M.2 SSD",
                category="Storage",
                location="C-01-B",
                stock=28,
                reserved=0,
                reorder_level=8,
                reorder_quantity=20,
                price=169.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-SS04",
                product_name="4TB Enterprise External Backup Drive",
                category="Storage",
                location="C-01-C",
                stock=16,
                reserved=0,
                reorder_level=4,
                reorder_quantity=10,
                price=229.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-SW09",
                product_name="GPS Rugged Multisport Smartwatch",
                category="Wearables",
                location="C-02-B",
                stock=19,
                reserved=0,
                reorder_level=5,
                reorder_quantity=15,
                price=249.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-LP02",
                product_name="Monitor Screenbar Clip-on LED Lamp",
                category="Office",
                location="C-03-B",
                stock=42,
                reserved=0,
                reorder_level=10,
                reorder_quantity=30,
                price=49.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-CH08",
                product_name="Ergonomic Lumbar Support Mesh Cushion",
                category="Furniture",
                location="D-01-B",
                stock=26,
                reserved=0,
                reorder_level=6,
                reorder_quantity=20,
                price=39.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-PK01",
                product_name="Eco-Friendly Biodegradable Bubble Wrap (50m)",
                category="Packaging",
                location="D-02-B",
                stock=60,
                reserved=0,
                reorder_level=15,
                reorder_quantity=40,
                price=29.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-PK02",
                product_name="Heavy-Duty Corrugated Cartons - Medium (25pk)",
                category="Packaging",
                location="D-02-C",
                stock=110,
                reserved=0,
                reorder_level=25,
                reorder_quantity=80,
                price=38.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-NW01",
                product_name="8-Port Gigabit Managed PoE+ Switch",
                category="Equipment",
                location="D-03-B",
                stock=5,
                reserved=1,
                reorder_level=8,
                reorder_quantity=20,
                price=139.99,
                status="LOW_STOCK"
            ),
            Inventory(
                sku="SKU-TR03",
                product_name="Industrial Heavy-Duty Pallet Wrapper",
                category="Equipment",
                location="E-01-B",
                stock=8,
                reserved=0,
                reorder_level=2,
                reorder_quantity=5,
                price=899.99,
                status="HEALTHY"
            ),
            Inventory(
                sku="SKU-LB02",
                product_name="Fragile / Handle With Care Warning Labels (1000ct)",
                category="Packaging",
                location="E-02-B",
                stock=180,
                reserved=0,
                reorder_level=40,
                reorder_quantity=150,
                price=12.99,
                status="HEALTHY"
            )
        ]
        db.add_all(inventory_data)
        db.commit()

        # Fetch inventory map by SKU
        inv_map = {inv.sku: inv for inv in db.query(Inventory).all()}

        # ---------------------------------------------------------------------
        # 2. SEED ACTIVE OPERATIONAL ORDERS (21 in-flight & pending orders)
        # ---------------------------------------------------------------------
        # 2.1 CREATED Orders (Unallocated / Shortage Evaluation Scenarios)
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

        # 2.2 ALLOCATED Orders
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

        # 2.3 PICKING Orders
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

        # 2.4 PACKING Orders (6 orders -> Primary Operational Bottleneck!)
        packing_orders = [
            ("ORD-1004", "Nordic Supplies", "HIGH", 179.97, now + timedelta(hours=3), "SKU-CB01", 2),
            ("ORD-1005", "Vanguard Systems", "NORMAL", 239.98, now + timedelta(hours=6), "SKU-CB01", 2),
            ("ORD-1006", "Cascade Logistics", "HIGH", 89.99, now + timedelta(hours=2), "SKU-CB01", 2),
            ("ORD-1007", "Solaria Energy", "NORMAL", 149.99, now + timedelta(hours=8), "SKU-CB01", 2),
            ("ORD-1008", "Orion Robotics", "URGENT", 469.97, now + timedelta(hours=1), "SKU-CB01", 2),
            ("ORD-1009", "AeroSpace Dynamics", "HIGH", 114.98, now + timedelta(hours=4), "SKU-HP10", 1)
        ]
        for num, cust, prio, amt, due, sku, qty in packing_orders:
            ord_p = Order(
                order_number=num,
                customer_name=cust,
                priority=prio,
                status="PACKING",
                due_date=due,
                total_amount=amt,
                notes=f"Active packing station queue for {cust}."
            )
            db.add(ord_p)
            db.commit()
            if sku in inv_map:
                db.add(OrderItem(order_id=ord_p.id, inventory_id=inv_map[sku].id, quantity=qty, allocated_quantity=qty))

        # 2.5 QUALITY CHECK Orders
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

        # 2.6 READY FOR DISPATCH Orders (4 orders)
        ready_orders = [
            ("ORD-1001", "Metro Freight Hub", "HIGH", 249.99, now + timedelta(hours=1), "SKU-DK03", 1),
            ("ORD-0999", "BlueWave Technologies", "NORMAL", 119.97, now + timedelta(hours=2), "SKU-MS02", 2),
            ("ORD-0998", "Atlas Heavy Industries", "HIGH", 246.96, now + timedelta(hours=3), "SKU-TR02", 1),
            ("ORD-0997", "Helix Diagnostics", "NORMAL", 459.98, now + timedelta(hours=4), "SKU-SS04", 2)
        ]
        for num, cust, prio, amt, due, sku, qty in ready_orders:
            ord_r = Order(
                order_number=num,
                customer_name=cust,
                priority=prio,
                status="READY_FOR_DISPATCH",
                due_date=due,
                total_amount=amt
            )
            db.add(ord_r)
            db.commit()
            if sku in inv_map:
                db.add(OrderItem(order_id=ord_r.id, inventory_id=inv_map[sku].id, quantity=qty, allocated_quantity=qty))

        # 2.7 AT_RISK Orders (5 orders with stockout, partial shortage, or pending exception)
        at_risk_orders = [
            ("ORD-1020", "Pinnacle Semiconductor", "URGENT", 699.98, now + timedelta(hours=2), "SKU-MN04", 2, 0, "Blocked on OUT_OF_STOCK display unit."),
            ("ORD-1021", "Cobalt Cloud Systems", "HIGH", 189.99, now + timedelta(hours=3), "SKU-PW02", 1, 0, "Waiting on supplier replenishment wave."),
            ("ORD-1022", "Nexus Biometrics", "URGENT", 899.90, now + timedelta(hours=1), "SKU-KB02", 10, 0, "Partial allocation needed on pro keyboards."),
            ("ORD-1023", "Zenith Medical Devices", "HIGH", 419.94, now + timedelta(hours=4), "SKU-WB05", 6, 0, "Inventory shortage flagged."),
            ("ORD-1024", "Alpha Network Solutions", "NORMAL", 1119.92, now + timedelta(hours=5), "SKU-NW01", 8, 0, "POE switch buffer constrained.")
        ]
        for num, cust, prio, amt, due, sku, qty, alloc_qty, note in at_risk_orders:
            ord_ar = Order(
                order_number=num,
                customer_name=cust,
                priority=prio,
                status="AT_RISK",
                due_date=due,
                total_amount=amt,
                notes=note
            )
            db.add(ord_ar)
            db.commit()
            if sku in inv_map:
                db.add(OrderItem(order_id=ord_ar.id, inventory_id=inv_map[sku].id, quantity=qty, allocated_quantity=alloc_qty))

        # ---------------------------------------------------------------------
        # 3. SEED HISTORICAL DISPATCHED ORDERS (104 completed orders -> ~83% fulfillment rate)
        # ---------------------------------------------------------------------
        # Primary test orders:
        ord13 = Order(
            order_number="ORD-0995",
            customer_name="Summit Corp",
            priority="NORMAL",
            status="DISPATCHED",
            due_date=now - timedelta(hours=2),
            total_amount=89.99,
            notes="Delivered via FedEx Priority."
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
            total_amount=39.98,
            notes="Delivered via DHL Standard Ground."
        )
        db.add(ord14)
        db.commit()
        db.add(OrderItem(order_id=ord14.id, inventory_id=inv_map["SKU-CB01"].id, quantity=2, allocated_quantity=2))

        # 102 additional completed historical orders
        customer_pool = [
            "Acme Global Logistics", "Tesla Energy Systems", "Apex Robotics Corp", "Pinnacle Data Solutions",
            "Novartis Pharmaceuticals", "Northrop Automation", "SolarWinds Networks", "CloudFlare CDN Hub",
            "Palantir Enterprise", "Stripe Payment Services", "Datadog Cloud Ops", "Splunk Analytics Inc",
            "Atlassian Agile Labs", "Snowflake Data Systems", "Twilio Messaging", "Shopify Merchant Hub",
            "Square Terminal Services", "Broadcom Silicon Corp", "Intel Micro Labs", "AMD Radeon Tech",
            "Nvidia Tensor Compute", "Qualcomm Wireless Systems", "Cisco Core Infrastructure", "Juniper Networks",
            "VMware Cloud Services", "RedHat Enterprise Labs", "Oracle Database Corp", "Salesforce CRM Systems"
        ]

        skus_list = list(inv_map.keys())
        random.seed(42)  # Deterministic seed for reproducible testing

        hist_orders_to_add = []
        for idx in range(102):
            ord_num = f"ORD-{888 + idx:04d}"
            cust_name = customer_pool[idx % len(customer_pool)]
            prio = ["URGENT", "HIGH", "NORMAL", "LOW"][idx % 4]
            days_ago = (102 - idx) * 0.12 + 0.5  # Distributed between ~12 days ago and 0.5 days ago
            due = now - timedelta(days=days_ago)
            created_time = due - timedelta(hours=random.randint(6, 18))

            # 94% on-time delivery for high SLA compliance
            if idx % 17 == 0:
                dispatch_time = due + timedelta(hours=random.randint(1, 3))  # Minor delayed delivery
            else:
                dispatch_time = due - timedelta(hours=random.randint(1, 4))  # On-time delivery

            sku_choice = skus_list[idx % len(skus_list)]
            inv_item = inv_map[sku_choice]
            qty = (idx % 3) + 1
            amt = round(inv_item.price * qty, 2)

            ord_hist = Order(
                order_number=ord_num,
                customer_name=cust_name,
                priority=prio,
                status="DISPATCHED",
                due_date=due,
                total_amount=amt,
                created_at=created_time,
                updated_at=dispatch_time,
                notes=f"Carrier dispatched. SLA compliance tracked."
            )
            hist_orders_to_add.append((ord_hist, inv_item.id, qty, created_time, dispatch_time))

        for o_hist, inv_id, qty, c_time, d_time in hist_orders_to_add:
            db.add(o_hist)
            db.commit()
            db.add(OrderItem(
                order_id=o_hist.id,
                inventory_id=inv_id,
                quantity=qty,
                allocated_quantity=qty
            ))

        # Compute priority scores for all orders
        all_orders = db.query(Order).all()
        for o in all_orders:
            score, reason = calculate_priority_score(o, db)
            o.priority_score = score
            o.priority_reason = reason
        db.commit()

        # Fix historical created_at and updated_at dispatch timestamps after batch score update
        for o_hist, _, _, c_time, d_time in hist_orders_to_add:
            db.query(Order).filter(Order.id == o_hist.id).update({
                "created_at": c_time,
                "updated_at": d_time
            }, synchronize_session=False)
        db.query(Order).filter(Order.id == ord13.id).update({
            "created_at": now - timedelta(hours=8),
            "updated_at": now - timedelta(hours=2, minutes=30)
        }, synchronize_session=False)
        db.query(Order).filter(Order.id == ord14.id).update({
            "created_at": now - timedelta(days=1, hours=8),
            "updated_at": now - timedelta(days=1, hours=1)
        }, synchronize_session=False)
        db.commit()

        # ---------------------------------------------------------------------
        # 4. SEED REALISTIC WAREHOUSE EXCEPTIONS (3 exceptions: 2 OPEN, 1 RESOLVED)
        # ---------------------------------------------------------------------
        # Exception 1: Active Damaged Item on ORD-1006 (Preserved for judge scenarios & test audits)
        ord_exc = db.query(Order).filter(Order.order_number == "ORD-1006").first()
        exc1 = WarehouseException(
            order_id=ord_exc.id if ord_exc else None,
            inventory_id=inv_map["SKU-KB02"].id,
            type="DAMAGED_ITEM",
            description="Item unit for SKU-KB02 arrived at Packing station with cracked chassis. Damage occurred during picking at shelf A-01.",
            severity="HIGH",
            recommended_action="Replace damaged unit immediately using 1 unit from buffer stock at Location B-04 (SKU-KB02-ALT) and resume packing.",
            status="OPEN"
        )
        db.add(exc1)

        # Exception 2: Active Supplier Shortage Exception
        ord_exc2 = db.query(Order).filter(Order.order_number == "ORD-1020").first()
        exc2 = WarehouseException(
            order_id=ord_exc2.id if ord_exc2 else None,
            inventory_id=inv_map["SKU-MN04"].id,
            type="SHORTAGE",
            description="Inbound freight supplier short-shipped 15 units of SKU-MN04 (27-inch 4K Monitor). Floor stock depleted.",
            severity="CRITICAL",
            recommended_action="Expedite purchase order replenishment from secondary supplier or substitute with SKU-MN06.",
            status="OPEN"
        )
        db.add(exc2)

        # Exception 3: Historical Resolved Location Mismatch Exception
        ord_exc3 = db.query(Order).filter(Order.order_number == "ORD-0995").first()
        exc3 = WarehouseException(
            order_id=ord_exc3.id if ord_exc3 else None,
            inventory_id=inv_map["SKU-CB01"].id,
            type="LOCATION_MISMATCH",
            description="Item SKU-CB01 physically found in overflow bin B-02 instead of assigned primary slot B-01.",
            severity="LOW",
            recommended_action="Relocated 20 units back to primary slot B-01 and updated bin inventory map.",
            status="RESOLVED",
            resolution_notes="Physical bin audit completed. Location B-01 verified with barcode scanner.",
            created_at=now - timedelta(days=2),
            resolved_at=now - timedelta(days=2, hours=-1)
        )
        db.add(exc3)
        db.commit()

        # ---------------------------------------------------------------------
        # 5. SEED ACTIVITY LOGS & INVENTORY TRANSACTIONS
        # ---------------------------------------------------------------------
        logs = [
            ActivityLog(action_type="SYSTEM_BOOT", description="WarehouseIQ initialized with 38 SKUs across 5 storage zones."),
            ActivityLog(action_type="ORDER_CREATED", description="Order ORD-1042 created with URGENT priority (Apex Logistics Corp).", order_id=ord1.id),
            ActivityLog(action_type="ALLOCATION", description="Order ORD-1011 fully allocated (4 units). Released to picking queue.", order_id=ord4.id),
            ActivityLog(action_type="STATUS_CHANGE", description="Order ORD-1015 advanced to PICKING stage.", order_id=ord5.id),
            ActivityLog(action_type="EXCEPTION_RAISED", description="Damaged item reported for ORD-1006 at Packing Station 2.", order_id=ord_exc.id if ord_exc else None),
            ActivityLog(action_type="DISPATCH", description="Carrier FedEx Freight picked up order ORD-0995.", order_id=ord13.id),
            ActivityLog(action_type="REPLENISHMENT", description="Received 200 units of SKU-LB01 (Thermal Shipping Labels) at Dock E-02.", inventory_id=inv_map["SKU-LB01"].id),
            ActivityLog(action_type="STATUS_CHANGE", description="Order ORD-1001 staged at Outbound Bay (READY_FOR_DISPATCH).", order_id=db.query(Order).filter(Order.order_number == "ORD-1001").first().id)
        ]
        db.add_all(logs)

        # Seed initial inventory transaction audit history
        txs = [
            InventoryTransaction(
                inventory_id=inv_map["SKU-KB02"].id,
                sku="SKU-KB02",
                transaction_type="STOCK_IN",
                quantity_change=10,
                stock_before=0,
                stock_after=10,
                reason="Initial inventory warehouse staging"
            ),
            InventoryTransaction(
                inventory_id=inv_map["SKU-CB01"].id,
                sku="SKU-CB01",
                transaction_type="STOCK_IN",
                quantity_change=150,
                stock_before=0,
                stock_after=150,
                reason="Bulk vendor shipment received"
            ),
            InventoryTransaction(
                inventory_id=inv_map["SKU-LP01"].id,
                sku="SKU-LP01",
                transaction_type="DISPATCHED",
                quantity_change=-1,
                stock_before=29,
                stock_after=28,
                order_id=ord13.id,
                reason="Order ORD-0995 dispatched to FedEx carrier"
            )
        ]
        db.add_all(txs)
        db.commit()

    finally:
        if close_at_end:
            db.close()


if __name__ == "__main__":
    seed_database()
    print("Database successfully seeded with comprehensive demonstration dataset!")
