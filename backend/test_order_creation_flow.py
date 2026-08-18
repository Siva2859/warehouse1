import sys
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import SessionLocal
from backend.seed_data import clear_database
from backend.auth import seed_default_admin
from backend.models import Inventory, Order

def test_clean_order_creation_flow():
    print("==================================================================")
    print("=== Testing Clean Start Order Creation & Evaluation Workflow ===")
    print("==================================================================")

    client = TestClient(app)

    # ---------------------------------------------------------
    # TEST 1: Empty inventory initial state & Auth Setup
    # ---------------------------------------------------------
    print("\n--- TEST 1: Empty Inventory Initial State & Auth ---")
    db = SessionLocal()
    clear_database(db)
    seed_default_admin(db)
    db.close()

    # Obtain admin token
    login_resp = client.post("/api/auth/login", json={
        "username_or_email": "admin@warehouseiq.internal",
        "password": "admin12345"
    })
    assert login_resp.status_code == 200
    admin_token = login_resp.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    resp = client.get("/api/inventory")
    assert resp.status_code == 200
    inv_list = resp.json()
    assert len(inv_list) == 0, "Inventory should be completely empty initially"
    print("[PASS] Inventory verified empty (0 items). Product dropdown will show 'No inventory items available'.")

    # Verify error formatting does not produce [object Object]
    resp = client.post("/api/orders", json={
        "order_number": "ORD-INVALID",
        "customer_name": "Test",
        "priority": "URGENT",
        "due_date": "2026-12-31T00:00:00",
        "items": [{"inventory_id": 9999, "quantity": 5}]
    }, headers=admin_headers)
    assert resp.status_code == 400
    err_json = resp.json()
    assert "Invalid inventory item ID" in err_json["detail"]
    assert "[object Object]" not in str(err_json)
    print(f"[PASS] Backend error handling verified clean: '{err_json['detail']}'")

    # ---------------------------------------------------------
    # TEST 2: Add SKU with 20 units
    # ---------------------------------------------------------
    print("\n--- TEST 2: Add SKU with 20 Units ---")
    sku_payload = {
        "sku": "SKU-PROD-A",
        "product_name": "Ultra-Precision Ergonomic Mouse",
        "category": "Peripherals",
        "location": "A-01",
        "price": 49.99,
        "stock": 20,
        "reserved": 0,
        "reorder_level": 5,
        "reorder_quantity": 25
    }
    resp = client.post("/api/inventory", json=sku_payload, headers=admin_headers)
    assert resp.status_code in [200, 201]
    created_sku = resp.json()
    sku_id = created_sku["id"]
    assert created_sku["sku"] == "SKU-PROD-A"
    assert created_sku["stock"] == 20
    assert created_sku["available_stock"] == 20
    assert created_sku["status"] == "HEALTHY"
    print(f"[PASS] Added SKU-PROD-A (ID: {sku_id}) with 20 units in Bin A-01. Status: {created_sku['status']}")

    # Verify inventory listing reflects SKU
    resp = client.get("/api/inventory")
    assert len(resp.json()) == 1
    print("[PASS] SKU-PROD-A selectable in inventory API")

    # ---------------------------------------------------------
    # TEST 3: Create order for 5 units (Full Stock Case)
    # ---------------------------------------------------------
    print("\n--- TEST 3: Create Order for 5 Units (Full Stock Case) ---")
    ord1_payload = {
        "order_number": "ORD-1001",
        "customer_name": "Acme Retailers",
        "priority": "HIGH",
        "due_date": "2026-12-31T18:00:00",
        "notes": "Standard high-priority shipment",
        "items": [
            {"inventory_id": sku_id, "quantity": 5}
        ]
    }
    resp = client.post("/api/orders", json=ord1_payload, headers=admin_headers)
    assert resp.status_code in [200, 201]
    ord1 = resp.json()
    assert ord1["status"] == "ALLOCATED"
    assert ord1["smart_decision"] == "FULL_ALLOCATION"
    assert ord1["allocated_item_count"] == 5
    assert ord1["is_fully_allocated"] is True
    print(f"[PASS] Order ORD-1001 created and evaluated: Status: {ord1['status']}, Decision: {ord1['smart_decision']}, Allocated: 5/5")
    print(f"       Recommendation: {ord1['smart_recommendation']}")

    # Verify SKU stock: Physical: 20, Reserved: 5, Available: 15
    resp = client.get(f"/api/inventory/{sku_id}")
    sku_state = resp.json()
    assert sku_state["stock"] == 20
    assert sku_state["reserved"] == 5
    assert sku_state["available_stock"] == 15
    print(f"[PASS] Inventory stock integrity: Stock: {sku_state['stock']}, Reserved: {sku_state['reserved']}, Available: {sku_state['available_stock']}")

    # ---------------------------------------------------------
    # TEST 4: Create order for 25 units when only 15 available (Partial Stock Case)
    # ---------------------------------------------------------
    print("\n--- TEST 4: Create Order for 25 Units when only 15 Available (Partial Stock Case) ---")
    ord2_payload = {
        "order_number": "ORD-1002",
        "customer_name": "Apex Enterprise Corp",
        "priority": "URGENT",
        "due_date": "2026-12-31T14:00:00",
        "notes": "Critical rush batch",
        "items": [
            {"inventory_id": sku_id, "quantity": 25}
        ]
    }
    resp = client.post("/api/orders", json=ord2_payload, headers=admin_headers)
    assert resp.status_code in [200, 201]
    ord2 = resp.json()
    assert ord2["status"] == "AT_RISK"
    assert ord2["smart_decision"] == "PARTIAL_ALLOCATION_EXPEDITE"
    assert ord2["allocated_item_count"] == 15
    assert ord2["items"][0]["quantity"] == 25
    assert ord2["items"][0]["allocated_quantity"] == 15
    print(f"[PASS] Order ORD-1002 evaluated: Status: {ord2['status']}, Decision: {ord2['smart_decision']}")
    print(f"       Allocated: {ord2['allocated_item_count']}/25, Shortage: 10 units")
    print(f"       Recommendation: {ord2['smart_recommendation']}")

    # Verify inventory is now fully reserved (20/20) and 0 available
    resp = client.get(f"/api/inventory/{sku_id}")
    sku_state2 = resp.json()
    assert sku_state2["stock"] == 20
    assert sku_state2["reserved"] == 20
    assert sku_state2["available_stock"] == 0
    print(f"[PASS] SKU-PROD-A fully reserved: Stock: 20, Reserved: 20, Available: 0")

    # ---------------------------------------------------------
    # TEST 5: Create order for SKU with 0 stock (Out of Stock Case)
    # ---------------------------------------------------------
    print("\n--- TEST 5: Create Order for SKU with 0 Stock (Out of Stock Case) ---")
    ord3_payload = {
        "order_number": "ORD-1003",
        "customer_name": "Zenith Corp",
        "priority": "NORMAL",
        "due_date": "2026-12-31T20:00:00",
        "notes": "Normal priority with 0 stock available",
        "items": [
            {"inventory_id": sku_id, "quantity": 10}
        ]
    }
    resp = client.post("/api/orders", json=ord3_payload, headers=admin_headers)
    assert resp.status_code in [200, 201]
    ord3 = resp.json()
    assert ord3["status"] in ["ON_HOLD", "AT_RISK"]
    assert ord3["smart_decision"] in ["HOLD_FOR_REPLENISHMENT", "STOCKOUT_HOLD"]
    assert ord3["allocated_item_count"] == 0
    print(f"[PASS] Order ORD-1003 evaluated without crash: Status: {ord3['status']}, Decision: {ord3['smart_decision']}")
    print(f"       Recommendation: {ord3['smart_recommendation']}")

    # ---------------------------------------------------------
    # TEST 6: Persistence & Database Consistency
    # ---------------------------------------------------------
    print("\n--- TEST 6: Database Persistence & Consistency ---")
    resp = client.get("/api/orders")
    all_orders = resp.json()
    assert len(all_orders) == 3
    order_numbers = [o["order_number"] for o in all_orders]
    assert "ORD-1001" in order_numbers
    assert "ORD-1002" in order_numbers
    assert "ORD-1003" in order_numbers
    print(f"[PASS] All 3 orders persisted in database: {', '.join(order_numbers)}")

    # ---------------------------------------------------------
    # TEST 7: Dashboard Metrics & Reorders Reflection
    # ---------------------------------------------------------
    print("\n--- TEST 7: Dashboard Metrics & Reorders Reflection ---")
    resp = client.get("/api/dashboard/stats")
    stats = resp.json()
    assert stats["total_orders"] == 3
    assert stats["orders_at_risk"] >= 1
    assert stats["health_score"]["status"] != "NO DATA"
    print(f"[PASS] Dashboard KPIs dynamically updated:")
    print(f"       * Total Orders: {stats['total_orders']}")
    print(f"       * Orders At Risk: {stats['orders_at_risk']}")
    print(f"       * Warehouse Health Score: {stats['health_score']['overall_score']}/100 ({stats['health_score']['status']})")

    resp = client.get("/api/inventory/reorder-recommendations")
    reorders = resp.json()
    assert len(reorders) >= 1
    print(f"[PASS] Reorder Recommendations generated: {len(reorders)} SKU alert(s)")
    print(f"       Top alert: {reorders[0]['sku']} - {reorders[0]['recommendation_text']}")

    # Reset back to clean state
    resp = client.post("/api/system/reset-demo", headers=admin_headers)
    assert resp.status_code == 200
    print("\n[PASS] Database reset to clean state.")

    print("\n==================================================================")
    print("ALL 7 ORDER CREATION & DECISION EVALUATION TESTS PASSED 100%!")
    print("==================================================================")

if __name__ == "__main__":
    test_clean_order_creation_flow()
