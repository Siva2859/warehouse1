import sys
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import SessionLocal
from backend.seed_data import clear_database, seed_database
from backend.auth import seed_default_admin

def test_all():
    print("=== Testing WarehouseIQ Backend API & Decision Engine ===")
    
    # 1. Test Clean Initial State
    db = SessionLocal()
    clear_database(db)
    seed_default_admin(db)
    db.close()
    print("[PASS] Database cleared to clean initial state")

    client = TestClient(app)

    # Login to obtain admin headers for test operations
    login_resp = client.post("/api/auth/login", json={
        "username_or_email": "admin@warehouseiq.internal",
        "password": "admin12345"
    })
    assert login_resp.status_code == 200
    admin_token = login_resp.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # Test System Health
    resp = client.get("/api/system/health")
    assert resp.status_code == 200, f"Health check failed: {resp.text}"
    print("[PASS] Healthcheck endpoint passed")

    # Test Dashboard Stats in Clean State
    resp = client.get("/api/dashboard/stats")
    assert resp.status_code == 200
    stats = resp.json()
    assert stats["total_orders"] == 0
    assert stats["pending_orders"] == 0
    assert stats["health_score"]["status"] == "NO DATA"
    assert stats["health_score"]["overall_score"] == 0
    print(f"[PASS] Clean state verified: {stats['total_orders']} orders, Health: {stats['health_score']['status']}")

    # Test Smart Actions in Clean State (should be empty list)
    resp = client.get("/api/dashboard/smart-actions")
    assert resp.status_code == 200
    actions = resp.json()
    assert len(actions) == 0
    print("[PASS] Smart Action Center returned 0 actions in clean state")

    # 2. Test Dynamic Creation: Add SKU & New Order
    sku_payload = {
        "sku": "SKU-KB02",
        "product_name": "Wireless Mechanical Pro Keyboard",
        "category": "Peripherals",
        "location": "A-01",
        "stock": 7,
        "reserved": 0,
        "reorder_level": 10,
        "reorder_quantity": 25,
        "price": 89.99
    }
    resp = client.post("/api/inventory", json=sku_payload, headers=admin_headers)
    assert resp.status_code in [200, 201], f"Create SKU failed: {resp.text}"
    created_sku = resp.json()
    print(f"[PASS] Successfully created SKU-KB02 dynamically (ID: {created_sku['id']})")

    order_payload = {
        "order_number": "ORD-LIVE-001",
        "customer_name": "Apex Logistics Corp",
        "priority": "URGENT",
        "due_date": "2026-12-31T14:00:00",
        "notes": "Live test urgent order",
        "items": [
            {"inventory_id": created_sku["id"], "quantity": 10}
        ]
    }
    resp = client.post("/api/orders", json=order_payload, headers=admin_headers)
    assert resp.status_code in [200, 201], f"Create order failed: {resp.text}"
    created_order = resp.json()
    print(f"[PASS] Successfully created order {created_order['order_number']} (Priority Score: {created_order['priority_score']})")

    # Test Allocation on new order
    resp = client.post(f"/api/orders/{created_order['id']}/allocate", headers=admin_headers)
    assert resp.status_code == 200
    alloc_res = resp.json()
    assert alloc_res["decision"] == "PARTIAL_ALLOCATION_EXPEDITE"
    assert alloc_res["total_allocated"] == 7
    assert alloc_res["total_shortage"] == 3
    print(f"[PASS] Dynamic partial allocation verified: {alloc_res['decision']}, Allocated: 7/10")

    # 3. Test Full Demo Dataset Decision Scenarios
    db = SessionLocal()
    seed_database(db)
    db.close()
    print("[PASS] Seeded demo dataset for advanced scenario testing")

    # Re-authenticate after re-seed
    login_resp = client.post("/api/auth/login", json={
        "username_or_email": "admin@warehouseiq.internal",
        "password": "admin12345"
    })
    admin_token = login_resp.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    resp = client.get("/api/dashboard/stats")
    assert resp.status_code == 200
    stats = resp.json()
    assert stats["total_orders"] >= 10
    assert stats["current_bottleneck_stage"] == "PACKING"
    print(f"[PASS] Demo scenario stats: {stats['total_orders']} orders, Bottleneck: {stats['current_bottleneck_stage']}")

    # Test Scarcity Policy (ORD-1025)
    resp = client.get("/api/orders?q=ORD-1025")
    assert resp.status_code == 200
    ord1025_id = resp.json()[0]["id"]
    resp = client.post(f"/api/orders/{ord1025_id}/allocate", headers=admin_headers)
    assert resp.status_code == 200
    alloc_norm = resp.json()
    assert alloc_norm["decision"] == "HOLD_FOR_REPLENISHMENT"
    print(f"[PASS] Scarcity protection policy verified on normal order: {alloc_norm['decision']}")

    # Test Exceptions
    resp = client.get("/api/exceptions")
    assert resp.status_code == 200
    exceptions = resp.json()
    assert len(exceptions) >= 1
    exc_id = exceptions[0]["id"]
    resp = client.post(f"/api/exceptions/{exc_id}/resolve", json={"resolution_notes": "Replaced with buffer stock unit."}, headers=admin_headers)
    assert resp.status_code == 200
    print(f"[PASS] Exception #{exc_id} resolved successfully")

    # 4. Test Reset Workspace / Clean Data Endpoint
    resp = client.post("/api/system/reset-demo", headers=admin_headers)
    assert resp.status_code == 200
    
    resp = client.get("/api/dashboard/stats")
    assert resp.status_code == 200
    assert resp.json()["total_orders"] == 0
    print("[PASS] System reset endpoint successfully restored clean empty state")

    print("\nALL BACKEND & DECISION ENGINE TESTS PASSED!")

if __name__ == "__main__":
    test_all()
