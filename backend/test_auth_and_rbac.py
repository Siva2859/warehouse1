"""
WarehouseIQ Auth, RBAC, Multi-Item Orders & Transaction Audit Test Suite
Verifies all 17 Pre-Deployment Security Invariants.
"""

from fastapi.testclient import TestClient
from .main import app
from .database import SessionLocal
from .models import User, Inventory
from .seed_data import clear_database
from .auth import seed_default_admin

client = TestClient(app)


def run_tests():
    print("==================================================================")
    print("=== Testing WarehouseIQ Authentication, RBAC & Security Matrix ===")
    print("==================================================================")

    # Initial Setup
    db = SessionLocal()
    clear_database(db)
    seed_default_admin(db)
    db.close()

    # 1. Anonymous GET health -> 200
    res = client.get("/health")
    assert res.status_code == 200, f"Invariant 1 failed: {res.text}"
    assert res.json().get("status") == "ok"
    print("[PASS] Security Invariant 1: Anonymous GET /health -> 200")

    # 2. Anonymous POST reset-demo -> 401
    res = client.post("/api/system/reset-demo")
    assert res.status_code == 401, f"Invariant 2 failed: Expected 401, got {res.status_code}"
    print("[PASS] Security Invariant 2: Anonymous POST /api/system/reset-demo -> 401")

    # 3. Anonymous POST inventory -> 401
    res = client.post("/api/inventory", json={"sku": "SKU-ANON", "product_name": "Anon Item", "category": "Test", "location": "A-01", "price": 10.0, "stock": 5})
    assert res.status_code == 401, f"Invariant 3 failed: Expected 401, got {res.status_code}"
    print("[PASS] Security Invariant 3: Anonymous POST /api/inventory -> 401")

    # 4. Anonymous POST orders -> 401
    res = client.post("/api/orders", json={"order_number": "ORD-ANON", "customer_name": "Anon", "priority": "NORMAL", "due_date": "2026-12-31T00:00:00", "items": [{"inventory_id": 1, "quantity": 1}]})
    assert res.status_code == 401, f"Invariant 4 failed: Expected 401, got {res.status_code}"
    print("[PASS] Security Invariant 4: Anonymous POST /api/orders -> 401")

    # 5. Anonymous POST allocate -> 401
    res = client.post("/api/orders/1/allocate")
    assert res.status_code == 401, f"Invariant 5 failed: Expected 401, got {res.status_code}"
    print("[PASS] Security Invariant 5: Anonymous POST /api/orders/1/allocate -> 401")

    # 6. Anonymous POST advance-stage -> 401
    res = client.post("/api/operations/advance-stage/1")
    assert res.status_code == 401, f"Invariant 6 failed: Expected 401, got {res.status_code}"
    print("[PASS] Security Invariant 6: Anonymous POST /api/operations/advance-stage/1 -> 401")

    # 7. Anonymous POST exception -> 401
    res = client.post("/api/exceptions", json={"order_id": 1, "type": "DAMAGED_ITEM", "description": "Broken"})
    assert res.status_code == 401, f"Invariant 7 failed: Expected 401, got {res.status_code}"
    print("[PASS] Security Invariant 7: Anonymous POST /api/exceptions -> 401")

    # 8. Anonymous POST simulation -> 401
    res = client.post("/api/simulation/surge")
    assert res.status_code == 401, f"Invariant 8 failed: Expected 401, got {res.status_code}"
    print("[PASS] Security Invariant 8: Anonymous POST /api/simulation/surge -> 401")

    # Setup Authenticated Users (ADMIN, MANAGER, OPERATOR, VIEWER)
    admin_login = client.post("/api/auth/login", json={
        "username_or_email": "admin@warehouseiq.internal",
        "password": "admin12345"
    })
    assert admin_login.status_code == 200, f"Admin login failed: {admin_login.text}"
    admin_token = admin_login.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # Create Manager, Operator, Viewer using Admin
    client.post("/api/auth/users", json={
        "username": "manager_user",
        "email": "manager@warehouseiq.internal",
        "password": "password123",
        "role": "MANAGER",
        "first_name": "Manny",
        "last_name": "Manager"
    }, headers=admin_headers)

    client.post("/api/auth/users", json={
        "username": "operator_user",
        "email": "operator@warehouseiq.internal",
        "password": "password123",
        "role": "OPERATOR",
        "first_name": "Ollie",
        "last_name": "Operator"
    }, headers=admin_headers)

    client.post("/api/auth/users", json={
        "username": "viewer_user",
        "email": "viewer@warehouseiq.internal",
        "password": "password123",
        "role": "VIEWER",
        "first_name": "Vicky",
        "last_name": "Viewer"
    }, headers=admin_headers)

    # Log in each user
    mgr_token = client.post("/api/auth/login", json={"username_or_email": "manager_user", "password": "password123"}).json()["access_token"]
    mgr_headers = {"Authorization": f"Bearer {mgr_token}"}

    op_token = client.post("/api/auth/login", json={"username_or_email": "operator_user", "password": "password123"}).json()["access_token"]
    op_headers = {"Authorization": f"Bearer {op_token}"}

    view_token = client.post("/api/auth/login", json={"username_or_email": "viewer_user", "password": "password123"}).json()["access_token"]
    view_headers = {"Authorization": f"Bearer {view_token}"}

    # Create a test SKU for order testing
    test_sku = client.post("/api/inventory", json={
        "sku": "SKU-SEC-TEST",
        "product_name": "Security Test Item",
        "category": "Test",
        "location": "A-01",
        "price": 50.0,
        "stock": 20,
        "reserved": 0,
        "reorder_level": 5,
        "reorder_quantity": 10
    }, headers=admin_headers).json()

    # 9. VIEWER create order -> 403
    res = client.post("/api/orders", json={
        "order_number": "ORD-VIEW-FAIL",
        "customer_name": "Viewer Cust",
        "priority": "NORMAL",
        "due_date": "2026-12-31T00:00:00",
        "items": [{"inventory_id": test_sku["id"], "quantity": 1}]
    }, headers=view_headers)
    assert res.status_code == 403, f"Invariant 9 failed: Expected 403, got {res.status_code}"
    print("[PASS] Security Invariant 9: VIEWER create order -> 403")

    # Create an order with operator for allocation testing
    test_order = client.post("/api/orders", json={
        "order_number": "ORD-SEC-001",
        "customer_name": "Valid Customer",
        "priority": "HIGH",
        "due_date": "2026-12-31T00:00:00",
        "items": [{"inventory_id": test_sku["id"], "quantity": 2}]
    }, headers=op_headers).json()

    # 10. VIEWER allocate -> 403
    res = client.post(f"/api/orders/{test_order['id']}/allocate", headers=view_headers)
    assert res.status_code == 403, f"Invariant 10 failed: Expected 403, got {res.status_code}"
    print("[PASS] Security Invariant 10: VIEWER allocate -> 403")

    # 11. VIEWER reset -> 403
    res = client.post("/api/system/reset-demo", headers=view_headers)
    assert res.status_code == 403, f"Invariant 11 failed: Expected 403, got {res.status_code}"
    print("[PASS] Security Invariant 11: VIEWER reset -> 403")

    # 12. OPERATOR reset -> 403
    res = client.post("/api/system/reset-demo", headers=op_headers)
    assert res.status_code == 403, f"Invariant 12 failed: Expected 403, got {res.status_code}"
    print("[PASS] Security Invariant 12: OPERATOR reset -> 403")

    # 13. MANAGER reset -> 403
    res = client.post("/api/system/reset-demo", headers=mgr_headers)
    assert res.status_code == 403, f"Invariant 13 failed: Expected 403, got {res.status_code}"
    print("[PASS] Security Invariant 13: MANAGER reset -> 403")

    # 14. ADMIN reset -> 200
    res = client.post("/api/system/reset-demo", headers=admin_headers)
    assert res.status_code == 200, f"Invariant 14 failed: Expected 200, got {res.status_code}"
    print("[PASS] Security Invariant 14: ADMIN reset -> 200")

    # Re-create admin token and test item after reset
    admin_login = client.post("/api/auth/login", json={
        "username_or_email": "admin@warehouseiq.internal",
        "password": "admin12345"
    })
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    # 15. ADMIN simulation -> 200
    res = client.post("/api/simulation/surge", headers=admin_headers)
    assert res.status_code == 200, f"Invariant 15 failed: Expected 200, got {res.status_code}"
    print("[PASS] Security Invariant 15: ADMIN simulation -> 200")

    # 16. ADMIN user creation -> 201
    res = client.post("/api/auth/users", json={
        "username": "new_admin_created",
        "email": "newadmin@warehouseiq.internal",
        "password": "password123",
        "role": "OPERATOR",
        "first_name": "New",
        "last_name": "User"
    }, headers=admin_headers)
    assert res.status_code == 201, f"Invariant 16 failed: Expected 201, got {res.status_code}"
    print("[PASS] Security Invariant 16: ADMIN user creation -> 201")

    # 17. Non-admin user creation -> 403
    # Create operator session
    op_login = client.post("/api/auth/login", json={"username_or_email": "new_admin_created", "password": "password123"}).json()
    op_headers = {"Authorization": f"Bearer {op_login['access_token']}"}

    res = client.post("/api/auth/users", json={
        "username": "illegal_user",
        "email": "illegal@warehouseiq.internal",
        "password": "password123",
        "role": "ADMIN",
        "first_name": "Hacker",
        "last_name": "Attempt"
    }, headers=op_headers)
    assert res.status_code == 403, f"Invariant 17 failed: Expected 403, got {res.status_code}"
    print("[PASS] Security Invariant 17: Non-admin user creation -> 403")

    # Clean database back to clean state
    client.post("/api/system/reset-demo", headers=admin_headers)

    print("\n==================================================================")
    print("ALL 17 PRE-DEPLOYMENT SECURITY INVARIANTS PASSED 100%!")
    print("==================================================================")


if __name__ == "__main__":
    run_tests()
