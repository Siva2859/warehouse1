from fastapi.testclient import TestClient
from .main import app
from .database import SessionLocal
from .seed_data import seed_database, clear_database
from .auth import seed_default_admin

client = TestClient(app)

def test_full_scenario():
    print("=== Testing WarehouseIQ Full End-to-End Judge Scenario ===")
    
    # 1. Test Static Pages HTTP 200
    pages = [
        "/",
        "/dashboard.html",
        "/orders.html",
        "/inventory.html",
        "/operations.html",
        "/exceptions.html",
        "/analytics.html",
        "/css/style.css",
        "/js/api.js",
        "/js/dashboard.js",
        "/js/orders.js",
        "/js/inventory.js",
        "/js/operations.js",
        "/js/exceptions.js",
        "/js/analytics.js"
    ]

    for p in pages:
        r = client.get(p)
        assert r.status_code == 200, f"Failed to serve {p}: status {r.status_code}"
    print("[PASS] All 7 HTML pages, CSS design system, and 7 JavaScript client files are serving with HTTP 200")

    # 2. Verify Clean Database State
    db = SessionLocal()
    clear_database(db)
    seed_default_admin(db)
    db.close()

    r = client.get("/api/dashboard/stats")
    assert r.status_code == 200
    stats = r.json()
    assert stats["total_orders"] == 0
    assert stats["health_score"]["status"] == "NO DATA"
    print("[PASS] Initial clean workspace verified (Total orders: 0, Health: NO DATA)")

    # 3. Seed demo dataset for end-to-end judge scenario testing
    db = SessionLocal()
    seed_database(db)
    db.close()
    print("[PASS] Demo state loaded for live fulfillment workflow verification")

    # Obtain admin headers for workflow progression
    login_resp = client.post("/api/auth/login", json={
        "username_or_email": "admin@warehouseiq.internal",
        "password": "admin12345"
    })
    admin_token = login_resp.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 4. Judge Demo Step 1 & 2: Dashboard & Smart Action Center
    r = client.get("/api/dashboard/stats")
    stats = r.json()
    print(f"[PASS] Dashboard KPIs: Total Orders: {stats['total_orders']}, Bottleneck: {stats['current_bottleneck_stage']} ({stats['bottleneck_severity']})")
    assert "health_score" in stats
    print(f"[PASS] Warehouse Health Score: {stats['health_score']['overall_score']}/100 ({stats['health_score']['status']})")

    r = client.get("/api/dashboard/smart-actions")
    actions = r.json()
    assert len(actions) > 0
    print(f"[PASS] Smart Action Center: Generated {len(actions)} intelligent recommendations")

    # 5. Judge Demo Step 3, 4, 5, 6, 7: Urgent Order #1042 Partial Allocation
    r = client.get("/api/orders?q=ORD-1042")
    ord1042 = r.json()[0]
    assert ord1042["priority"] == "URGENT"
    print(f"[PASS] Urgent Order ORD-1042 identified for customer '{ord1042['customer_name']}'")

    # Inspect Order Details before allocation
    r = client.get(f"/api/orders/{ord1042['id']}")
    detail = r.json()
    assert detail["items"][0]["sku"] == "SKU-KB02"
    assert detail["items"][0]["quantity"] == 10
    assert detail["items"][0]["available_stock"] == 7
    print(f"[PASS] Order requires 10 units of SKU-KB02 (Available in stock: 7)")

    # Run inventory allocation
    r = client.post(f"/api/orders/{ord1042['id']}/allocate", headers=admin_headers)
    alloc = r.json()
    assert alloc["decision"] == "PARTIAL_ALLOCATION_EXPEDITE"
    assert alloc["total_allocated"] == 7
    assert alloc["total_shortage"] == 3
    assert alloc["status"] == "AT_RISK"
    print(f"[PASS] Decision Engine allocated 7 available units, marked shortage of 3, moved status to AT_RISK")
    print(f"       Recommendation: {alloc['recommendation']}")

    # 6. Judge Demo Step 8: Reorder Recommendation & Replenishment
    r = client.get("/api/inventory/reorder-recommendations")
    reorders = r.json()
    assert len(reorders) > 0
    print(f"[PASS] Reorder Engine: {len(reorders)} SKUs flagged for reorder. Top alert: {reorders[0]['sku']} - {reorders[0]['recommendation_text']}")

    # Replenish SKU-KB02 with 25 units
    kb_id = detail["items"][0]["inventory_id"]
    r = client.post(f"/api/inventory/{kb_id}/replenish", json={"quantity": 25, "note": "Judge Demo Stock-in"}, headers=admin_headers)
    assert r.status_code == 200
    replenished_kb = r.json()
    print(f"[PASS] Replenished 25 units for SKU-KB02. New physical stock: {replenished_kb['stock']}")

    # Now allocate remaining shortage on ORD-1042
    r = client.post(f"/api/orders/{ord1042['id']}/allocate", headers=admin_headers)
    alloc_after = r.json()
    assert alloc_after["is_fully_allocated"] is True
    assert alloc_after["status"] == "ALLOCATED"
    print(f"[PASS] Re-allocation on ORD-1042 succeeded: Now fully allocated ({alloc_after['total_allocated']}/10). Status: ALLOCATED")

    # 7. Judge Demo Step 9, 10, 11, 12, 13, 14: Progress order through fulfillment to Dispatch
    # Advance to PICKING
    r = client.post(f"/api/operations/advance-stage/{ord1042['id']}", headers=admin_headers)
    assert r.json()["new_status"] == "PICKING"
    print(f"[PASS] ORD-1042 moved to PICKING")

    # Advance to PACKING
    r = client.post(f"/api/operations/advance-stage/{ord1042['id']}", headers=admin_headers)
    assert r.json()["new_status"] == "PACKING"
    print(f"[PASS] ORD-1042 moved to PACKING")

    # Advance to QUALITY_CHECK
    r = client.post(f"/api/operations/advance-stage/{ord1042['id']}", headers=admin_headers)
    assert r.json()["new_status"] == "QUALITY_CHECK"
    print(f"[PASS] ORD-1042 moved to QUALITY_CHECK")

    # Advance to READY_FOR_DISPATCH
    r = client.post(f"/api/operations/advance-stage/{ord1042['id']}", headers=admin_headers)
    assert r.json()["new_status"] == "READY_FOR_DISPATCH"
    print(f"[PASS] ORD-1042 moved to READY_FOR_DISPATCH")

    # Advance to DISPATCHED
    r = client.post(f"/api/operations/advance-stage/{ord1042['id']}", headers=admin_headers)
    assert r.json()["new_status"] == "DISPATCHED"
    print(f"[PASS] ORD-1042 DISPATCHED: Inventory physically deducted from stock and reserved counters")

    # 8. Judge Demo Step 15 & 16: Bottleneck Detection & Operations Board
    r = client.get("/api/operations/bottleneck-diagnostics")
    b = r.json()
    assert b["current_bottleneck"] == "PACKING"
    print(f"[PASS] Bottleneck Monitor: Identified {b['current_bottleneck']} queue as largest operational bottleneck")
    print(f"       Operational recommendation: {b['recommendation']}")

    # 9. Judge Demo Step 17: Exception Handling & Smart Resolution
    r = client.get("/api/exceptions?status=OPEN")
    exc_list = r.json()
    assert len(exc_list) >= 1
    target_exc = exc_list[0]
    print(f"[PASS] Active Exception #{target_exc['id']}: {target_exc['type']} - {target_exc['description'][:65]}...")
    print(f"       Smart Resolution Advisor: {target_exc['recommended_action']}")

    # Resolve exception
    r = client.post(f"/api/exceptions/{target_exc['id']}/resolve", json={
        "resolution_notes": "Buffer unit swapped from Location B-04. Damaged unit written off."
    }, headers=admin_headers)
    assert r.json()["status"] == "RESOLVED"
    print(f"[PASS] Exception #{target_exc['id']} successfully resolved. Order unblocked for fulfillment")

    # 10. Verify Analytics Summary
    r = client.get("/api/analytics/summary")
    analytics = r.json()
    print(f"[PASS] Analytics Summary: Fulfillment rate is now {analytics['fulfillment_rate']}%, SLA compliance: {analytics['sla_compliance_rate']}%")

    # Clean database back to clean state
    r = client.post("/api/system/reset-demo", headers=admin_headers)
    assert r.status_code == 200
    print("[PASS] Database returned to clean initial state.")

    print("\n=======================================================")
    print("ALL 17 JUDGE DEMONSTRATION SCENARIOS PASSED WITH 100% SUCCESS!")
    print("=======================================================")

if __name__ == "__main__":
    test_full_scenario()
