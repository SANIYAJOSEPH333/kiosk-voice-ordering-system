import sys
from fastapi.testclient import TestClient
from backend.main import app
from backend.database.seed import seed_database
from backend.voice.nlu import match_product, extract_product_and_quantity

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def test_full_live_kiosk_journey():
    seed_database()
    client = TestClient(app)
    
    print("1. Checking API health...")
    r = client.get("/api/health")
    assert r.status_code == 200, f"Health check failed: {r.text}"
    print("   [OK] Health check:", r.json())

    print("\n2. Fetching categories and products...")
    cats = client.get("/api/menu/categories").json()
    prods = client.get("/api/menu/products").json()
    assert len(cats) == 3, f"Expected 3 categories, got {len(cats)}"
    assert len(prods) == 10, f"Expected 10 products, got {len(prods)}"
    print(f"   [OK] Loaded {len(cats)} categories and {len(prods)} products.")
    
    prod_map = {p["name"]: p for p in prods}
    print("   - Pazham Pori: Rs.", prod_map["Pazham Pori"]["price"], prod_map["Pazham Pori"]["unit"])
    print("   - Tea: Rs.", prod_map["Tea"]["price"], prod_map["Tea"]["unit"])
    print("   - Coffee: Rs.", prod_map["Coffee"]["price"], prod_map["Coffee"]["unit"])
    print("   - Paal Kappa & Fish Curry: Rs.", prod_map["Paal Kappa & Fish Curry"]["price"], prod_map["Paal Kappa & Fish Curry"]["unit"])

    print("\n3. Testing Realistic Voice Recognition & Matcher Test Cases:")
    available = [p["name"] for p in prods]
    test_cases = [
        # English
        ("I want pazham pori", "Pazham Pori"),
        ("Can I have two teas?", "Tea"),
        ("Give me one coffee", "Coffee"),
        ("Three chicken cutlets please", "Chicken Cutlet"),
        ("banana fritter", "Pazham Pori"),
        ("onion vada", "Ulli Vada"),
        ("dal vada", "Parippu Vada"),
        ("tapioca and fish curry", "Paal Kappa & Fish Curry"),
        # Manglish / Malayalam
        ("Enikku randu tea venam", "Tea"),
        ("Randu chaaya", "Tea"),
        ("Oru coffee", "Coffee"),
        ("Moonu chicken cutlet", "Chicken Cutlet"),
        ("Enikku pazham pori venam", "Pazham Pori"),
        ("പഴംപൊരി", "Pazham Pori"),
        ("ഒരു ചായ", "Tea"),
        ("കാപ്പി", "Coffee"),
        # Imperfect pronunciation / transcription
        ("pazham puri", "Pazham Pori"),
        ("pazham poli", "Pazham Pori"),
        ("chaaya", "Tea"),
        ("chaya", "Tea"),
        ("kaapi", "Coffee"),
        ("uzhunnu vada", "Medhu Vada"),
        ("kappa meen curry", "Paal Kappa & Fish Curry"),
        ("mutta bajji", "Egg Bajji"),
        ("mirchi bajji", "Mulaku Bajji"),
    ]

    for utterance, expected_prod in test_cases:
        res = match_product(utterance, available)
        assert res.product_name == expected_prod, f"Failed matching '{utterance}': got {res.product_name}, expected {expected_prod}"
        assert res.confidence >= 0.85, f"Low confidence for '{utterance}': {res.confidence}"
        print(f"   [OK] \"{utterance}\" -> {res.product_name} (Confidence: {res.confidence:.2f}, Signal: {res.match_type})")

    print("\n4. Testing Voice Flow Step 1: START / GREETING...")
    r_greet = client.post("/api/voice/process", json={
        "transcript": "Hello",
        "current_state": "WELCOME",
        "cart_items": []
    }).json()
    print("   Machine says:", r_greet["spoken_response"])
    assert r_greet["next_state"] == "MENU"
    assert len(r_greet["spoken_response"]) > 0

    print("\n5. Testing Voice Flow Step 2: Customer selects with imperfect speech 'pazham puri'...")
    r_item1 = client.post("/api/voice/process", json={
        "transcript": "Can I have some pazham puri?",
        "current_state": "MENU",
        "cart_items": []
    }).json()
    print("   Machine says:", r_item1["spoken_response"])
    assert r_item1["next_state"] == "ASKING_QUANTITY"
    assert r_item1["matched_product"]["name"] == "Pazham Pori"
    assert len(r_item1["spoken_response"]) > 0
    prod1_id = r_item1["matched_product"]["id"]

    print("\n6. Testing Voice Flow Step 3: Customer specifies quantity 'Two'...")
    r_qty1 = client.post("/api/voice/process", json={
        "transcript": "Two",
        "current_state": "ASKING_QUANTITY",
        "selected_product_id": prod1_id,
        "cart_items": []
    }).json()
    print("   Machine says:", r_qty1["spoken_response"])
    assert r_qty1["next_state"] == "ASKING_ANYTHING_ELSE"
    assert r_qty1["quantity"] == 2
    assert len(r_qty1["spoken_response"]) > 0

    # Cart after Item 1
    cart = [
        {"product_id": prod1_id, "product_name": "Pazham Pori", "quantity": 2, "unit_price": 10.0, "unit": "piece"}
    ]

    print("\n7. Testing Voice Flow Step 4: Customer answers 'Yes' to add another item...")
    r_more = client.post("/api/voice/process", json={
        "transcript": "Yes",
        "current_state": "ASKING_ANYTHING_ELSE",
        "cart_items": cart
    }).json()
    print("   Machine says:", r_more["spoken_response"])
    assert r_more["next_state"] == "MENU"

    print("\n8. Testing Voice Flow Step 5: Customer orders in Manglish 'Randu chaaya' (joint product + quantity)...")
    r_item2 = client.post("/api/voice/process", json={
        "transcript": "Randu chaaya",
        "current_state": "MENU",
        "cart_items": cart
    }).json()
    print("   Machine says:", r_item2["spoken_response"])
    assert r_item2["next_state"] == "ASKING_ANYTHING_ELSE"
    assert r_item2["matched_product"]["name"] == "Tea"
    assert r_item2["quantity"] == 2
    prod2_id = r_item2["matched_product"]["id"]

    # Cart after Item 2
    cart.append(
        {"product_id": prod2_id, "product_name": "Tea", "quantity": 2, "unit_price": 10.0, "unit": "cup"}
    )

    print("\n9. Testing Voice Flow Step 6: Customer answers 'No' to 'Would you like anything else?'...")
    # Rule 12: "No" to "Would you like anything else?" proceeds directly to CART
    r_finish = client.post("/api/voice/process", json={
        "transcript": "No that's all",
        "current_state": "ASKING_ANYTHING_ELSE",
        "cart_items": cart
    }).json()
    print("   Machine says:", r_finish["spoken_response"])
    assert r_finish["next_state"] == "CART"
    assert len(r_finish["spoken_response"]) > 0

    print("\n10. Testing Voice Flow Step 7: Customer confirms order ('Okay')...")
    # Rule 12: "Okay" / "Yes" to "Can I proceed?" confirms order and transitions to BILL
    r_confirm = client.post("/api/voice/process", json={
        "transcript": "Okay",
        "current_state": "CART",
        "cart_items": cart
    }).json()
    print("   Machine says:", r_confirm["spoken_response"])
    assert r_confirm["next_state"] == "BILL"
    assert len(r_confirm["spoken_response"]) > 0

    print("\n11. Creating order & generating official Bill + QR Code...")
    order_res = client.post("/api/orders", json={
        "items": [
            {"product_id": prod1_id, "quantity": 2},
            {"product_id": prod2_id, "quantity": 2}
        ]
    })
    assert order_res.status_code == 201
    order_data = order_res.json()
    print(f"   [OK] Order Created: {order_data['order_number']}")
    print(f"        Subtotal: Rs. {order_data['subtotal']:.2f}, GST: Rs. {order_data['tax']:.2f}, Total: Rs. {order_data['total']:.2f}")
    assert order_data["subtotal"] == 40.0
    assert order_data["tax"] == 2.0
    assert order_data["total"] == 42.0

    bill_res = client.get(f"/api/bills/{order_data['id']}")
    assert bill_res.status_code == 200
    bill_data = bill_res.json()
    print(f"   [OK] Bill Generated: {bill_data['bill_number']}")
    print(f"        QR Code: {bill_data['qr_code'][:40]}... (Base64 PNG verified)")
    assert "data:image/png;base64," in bill_data["qr_code"]

    print("\n12. Testing Out-of-Scope and Mixed Utterance Handling...")
    r_oos = client.post("/api/voice/process", json={
        "transcript": "What is Python?",
        "current_state": "MENU",
        "cart_items": []
    }).json()
    assert r_oos["intent"] == "out_of_scope"
    assert len(r_oos["spoken_response"]) > 0
    print("   [OK] Out-of-scope question rejected politely.")

    r_mixed = client.post("/api/voice/process", json={
        "transcript": "I want two teas and tell me a joke",
        "current_state": "MENU",
        "cart_items": []
    }).json()
    assert r_mixed["intent"] == "select_product"
    assert r_mixed["matched_product"]["name"] == "Tea"
    assert r_mixed["quantity"] == 2
    assert len(r_mixed["spoken_response"]) > 0
    print("   [OK] Mixed utterance correctly extracts ordering intent and ignores joke.")

    print("\n13. Testing Global CANCEL ORDER...")
    r_cancel = client.post("/api/voice/process", json={
        "transcript": "cancel order",
        "current_state": "ASKING_QUANTITY",
        "cart_items": cart
    }).json()
    assert r_cancel["next_state"] == "WELCOME"
    assert r_cancel["action"] == "CANCEL_ORDER"
    print("\n14. Testing Audio STT Endpoints with Audio Buffer...")
    import io, wave
    buf = io.BytesIO()
    with wave.open(buf, 'wb') as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(b'\x00' * 32000)
    audio_bytes = buf.getvalue()

    r_stt = client.post(
        "/api/voice/transcribe",
        files={"file": ("test.wav", audio_bytes, "audio/wav")},
        data={"language_code": "en-IN"}
    )
    assert r_stt.status_code == 200, f"Transcribe endpoint failed: {r_stt.text}"
    print(f"   [OK] Direct transcribe response: success={r_stt.json()['success']}, error={r_stt.json().get('error')}")

    print("\n15. Testing Multi-Item Voice Order ('2 teas and 1 pazham pori')...")
    r_multi = client.post("/api/voice/process", json={
        "transcript": "2 teas and 1 pazham pori",
        "current_state": "MENU",
        "cart_items": []
    }).json()
    assert r_multi["action"] == "ADD_ITEM"
    assert r_multi["next_state"] == "ASKING_ANYTHING_ELSE"
    assert r_multi["matched_items"] is not None and len(r_multi["matched_items"]) == 2
    multi_tuples = [(it["product"]["name"], it["quantity"]) for it in r_multi["matched_items"]]
    assert ("Tea", 2) in multi_tuples and ("Pazham Pori", 1) in multi_tuples
    print(f"   [OK] Multi-item addition parsed: {multi_tuples}")

    print("\n16. Testing Pairing & Related Recommendations Inquiry ('what pairs with pazham pori')...")
    r_pair = client.post("/api/voice/process", json={
        "transcript": "what pairs with pazham pori",
        "current_state": "MENU",
        "cart_items": []
    }).json()
    assert r_pair["action"] == "RECOMMEND_PAIRING"
    assert r_pair["related_products"] is not None and len(r_pair["related_products"]) > 0
    rel_names = [p["name"] for p in r_pair["related_products"]]
    print(f"   [OK] Pairing recommendations for Pazham Pori: {rel_names}")

    print("\n=======================================================")
    print("[SUCCESS] ALL LIVE KIOSK INTEGRATION TESTS PASSED PERFECTLY!")
    print("=======================================================\n")

if __name__ == "__main__":
    test_full_live_kiosk_journey()
