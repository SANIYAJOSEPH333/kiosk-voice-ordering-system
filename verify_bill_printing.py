import sys
import os
import json
import re
from fastapi.testclient import TestClient
from backend.main import app
from backend.database.seed import seed_database

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def run_verification():
    print("==================================================")
    print("   RESTAURANT KIOSK BILL PRINTING VERIFICATION    ")
    print("==================================================")

    # 1. Backend Order Creation & Bill Generation
    print("\n1. Seeding database & initializing test client...")
    seed_database()
    client = TestClient(app)

    print("2. Verifying Menu Products...")
    prods = client.get("/api/menu/products").json()
    assert len(prods) > 0, "No products loaded"
    pazham_pori = next(p for p in prods if "Pazham Pori" in p["name"])
    tea = next(p for p in prods if "Tea" in p["name"] or "Chai" in p["name"])
    coffee = next(p for p in prods if "Coffee" in p["name"])

    print(f"   - Selected: {pazham_pori['name']} (₹{pazham_pori['price']})")
    print(f"   - Selected: {tea['name']} (₹{tea['price']})")
    print(f"   - Selected: {coffee['name']} (₹{coffee['price']})")

    print("\n3. Simulating Customer Order Creation...")
    order_payload = {
        "items": [
            {"product_id": pazham_pori["id"], "quantity": 3},
            {"product_id": tea["id"], "quantity": 2},
            {"product_id": coffee["id"], "quantity": 4},
        ]
    }
    r = client.post("/api/orders", json=order_payload)
    assert r.status_code in [200, 201], f"Order creation failed: {r.text}"
    order_data = r.json()
    order_id = order_data["id"]
    print(f"   [OK] Order Created successfully: ID={order_id}, Order No={order_data['order_number']}")
    print(f"   - Subtotal: ₹{order_data['subtotal']}")
    print(f"   - Tax: ₹{order_data['tax']}")
    print(f"   - Total: ₹{order_data['total']}")

    print("\n4. Fetching Bill for the Order...")
    bill_resp = client.get(f"/api/bills/{order_id}")
    assert bill_resp.status_code == 200, f"Bill fetch failed: {bill_resp.text}"
    bill = bill_resp.json()
    print(f"   [OK] Bill Generated: Bill No={bill['bill_number']}")
    print(f"   - Restaurant Name: {bill.get('restaurant_name')}")
    print(f"   - Total Items: {len(bill['items'])}")
    for itm in bill["items"]:
        print(f"     * {itm['product_name']} x {itm['quantity']} = ₹{itm['item_total']}")
    print(f"   - QR Code Data Length: {len(bill['qr_code'])} chars (Data URI: {bill['qr_code'][:30]}...)")
    assert bill["qr_code"].startswith("data:image/png;base64,"), "Invalid QR code format"

    # 2. Frontend Component & Print Style Verification
    print("\n5. Verifying Frontend BillScreen.tsx Implementation...")
    fe_bill_screen_path = os.path.join(os.path.dirname(__file__), "frontend", "src", "components", "BillScreen.tsx")
    with open(fe_bill_screen_path, "r", encoding="utf-8") as f:
        bill_screen_code = f.read()

    # Check key requirements in BillScreen.tsx
    assert "PRINT BILL" in bill_screen_code, "Missing 'PRINT BILL' button label"
    assert "Printer" in bill_screen_code, "Missing Printer icon import or usage"
    assert "window.print()" in bill_screen_code, "Missing window.print() execution"
    assert "Preparing bill..." in bill_screen_code, "Missing 'Preparing bill...' visual state"
    assert "Unable to open the print dialog. Please try again." in bill_screen_code, "Missing print error handling"
    assert 'id="printable-receipt"' in bill_screen_code, "Missing printable-receipt container"
    assert "currentBill.bill_number" in bill_screen_code, "Missing bill_number rendering"
    assert "currentBill.order_number" in bill_screen_code, "Missing order_number rendering"
    assert "currentBill.subtotal" in bill_screen_code, "Missing subtotal rendering"
    assert "currentBill.tax" in bill_screen_code, "Missing tax rendering"
    assert "currentBill.total" in bill_screen_code, "Missing total rendering"
    assert "currentBill.qr_code" in bill_screen_code, "Missing qr_code image rendering"
    assert "Scan to pay externally" in bill_screen_code, "Missing 'Scan to pay externally' print text"
    assert "Thank you! Visit again!" in bill_screen_code, "Missing 'Thank you! Visit again!' footer"

    # Verify no auto-print on mount
    assert "useEffect(() => {\n    window.print" not in bill_screen_code and "useEffect(() => {\n      window.print" not in bill_screen_code, "window.print should NOT trigger automatically in useEffect"

    print("   [OK] BillScreen.tsx contains all required UI elements, button states, and printable layout.")

    print("\n6. Verifying Print Stylesheet (@media print)...")
    fe_index_css_path = os.path.join(os.path.dirname(__file__), "frontend", "src", "index.css")
    with open(fe_index_css_path, "r", encoding="utf-8") as f:
        index_css_code = f.read()

    assert "@media print" in index_css_code, "Missing @media print in index.css"
    assert "#printable-receipt" in index_css_code, "Missing #printable-receipt print rules"
    assert ".no-print" in index_css_code, "Missing .no-print hiding rules"
    assert "receipt-qr-code-img" in index_css_code or "print-color-adjust" in index_css_code, "Missing QR print optimization rules"

    print("   [OK] Dedicated @media print stylesheet is correctly configured.")

    print("\n7. Verifying Frontend Production Build...")
    dist_index_path = os.path.join(os.path.dirname(__file__), "frontend", "dist", "index.html")
    assert os.path.exists(dist_index_path), "Frontend dist/index.html not found. Run 'npm run build' first."
    print("   [OK] Frontend build artifacts verified.")

    print("\n==================================================")
    print("   ALL BILL PRINTING VERIFICATION CHECKS PASSED   ")
    print("==================================================")


if __name__ == "__main__":
    run_verification()
