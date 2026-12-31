from fastapi.testclient import TestClient
from backend.main import app
from backend.database.database import get_db
from backend.models.models import Product

client = TestClient(app)

FALLBACK_MSG = "ക്ഷമിക്കണം, എനിക്ക് നിങ്ങളുടെ ഓർഡറുമായി ബന്ധപ്പെട്ട ചോദ്യങ്ങൾക്ക് മാത്രമേ സഹായിക്കാനാകൂ."

def run_tests():
    print("=" * 75)
    print("TESTING 10 ORDER-ONLY CONSTRAINT VERIFICATION SCENARIOS")
    print("=" * 75)

    db = next(get_db())
    products = db.query(Product).all()
    p_map = {p.name: p.id for p in products}
    pazham_id = p_map.get("Pazham Pori", 1)

    # 1. "What burgers do you have?" → answer normally (unknown food on menu)
    r1 = client.post("/api/voice/process", json={
        "transcript": "What burgers do you have?",
        "current_state": "MENU",
        "cart_items": []
    }).json()
    print(f"\n1. 'What burgers do you have?'")
    print(f"   Intent: {r1.get('intent')} | State: {r1.get('next_state')} | Action: {r1.get('action')}")
    print(f"   Spoken: {r1.get('spoken_response')}")
    assert r1.get('spoken_response') == "ക്ഷമിക്കണം, ആ വിഭവം ഞങ്ങളുടെ മെനുവിൽ ഇല്ല. വേറെ എന്തെങ്കിലും തിരഞ്ഞെടുക്കാമോ?"
    print("   -> [PASS]")

    # 2. "How much is Tea?" → answer normally (price inquiry)
    r2 = client.post("/api/voice/process", json={
        "transcript": "How much is Tea?",
        "current_state": "MENU",
        "cart_items": []
    }).json()
    print(f"\n2. 'How much is Tea?'")
    print(f"   Intent: {r2.get('intent')} | State: {r2.get('next_state')} | Action: {r2.get('action')}")
    print(f"   Spoken: {r2.get('spoken_response')}")
    assert "10 രൂപയാണ്" in r2.get('spoken_response')
    print("   -> [PASS]")

    # 3. "What is the capital of India?" → Malayalam fallback
    r3 = client.post("/api/voice/process", json={
        "transcript": "What is the capital of India?",
        "current_state": "MENU",
        "cart_items": []
    }).json()
    print(f"\n3. 'What is the capital of India?'")
    print(f"   Intent: {r3.get('intent')} | State: {r3.get('next_state')} | Action: {r3.get('action')}")
    print(f"   Spoken: {r3.get('spoken_response')}")
    assert r3.get('intent') == "out_of_scope"
    assert r3.get('spoken_response') == FALLBACK_MSG
    assert r3.get('next_state') == "MENU"
    assert r3.get('action') == "STAY"
    print("   -> [PASS]")

    # 4. "What is the weather today?" → Malayalam fallback
    r4 = client.post("/api/voice/process", json={
        "transcript": "What is the weather today?",
        "current_state": "MENU",
        "cart_items": []
    }).json()
    print(f"\n4. 'What is the weather today?'")
    print(f"   Intent: {r4.get('intent')} | State: {r4.get('next_state')} | Action: {r4.get('action')}")
    print(f"   Spoken: {r4.get('spoken_response')}")
    assert r4.get('intent') == "out_of_scope"
    assert r4.get('spoken_response') == FALLBACK_MSG
    assert r4.get('next_state') == "MENU"
    assert r4.get('action') == "STAY"
    print("   -> [PASS]")

    # 5. "Tell me a joke." → Malayalam fallback
    r5 = client.post("/api/voice/process", json={
        "transcript": "Tell me a joke.",
        "current_state": "MENU",
        "cart_items": []
    }).json()
    print(f"\n5. 'Tell me a joke.'")
    print(f"   Intent: {r5.get('intent')} | State: {r5.get('next_state')} | Action: {r5.get('action')}")
    print(f"   Spoken: {r5.get('spoken_response')}")
    assert r5.get('intent') == "out_of_scope"
    assert r5.get('spoken_response') == FALLBACK_MSG
    assert r5.get('next_state') == "MENU"
    assert r5.get('action') == "STAY"
    print("   -> [PASS]")

    # 6. "Who is the Prime Minister of India?" → Malayalam fallback
    r6 = client.post("/api/voice/process", json={
        "transcript": "Who is the Prime Minister of India?",
        "current_state": "MENU",
        "cart_items": []
    }).json()
    print(f"\n6. 'Who is the Prime Minister of India?'")
    print(f"   Intent: {r6.get('intent')} | State: {r6.get('next_state')} | Action: {r6.get('action')}")
    print(f"   Spoken: {r6.get('spoken_response')}")
    assert r6.get('intent') == "out_of_scope"
    assert r6.get('spoken_response') == FALLBACK_MSG
    assert r6.get('next_state') == "MENU"
    assert r6.get('action') == "STAY"
    print("   -> [PASS]")

    # 7. Unrelated question during quantity state → fallback + remain in quantity state
    r7 = client.post("/api/voice/process", json={
        "transcript": "Who won yesterday's cricket match?",
        "current_state": "ASKING_QUANTITY",
        "selected_product_id": pazham_id,
        "cart_items": []
    }).json()
    print(f"\n7. Unrelated question during quantity state ('Who won yesterday's cricket match?')")
    print(f"   Intent: {r7.get('intent')} | Next State: {r7.get('next_state')} | Action: {r7.get('action')}")
    print(f"   Selected Product Preserved: {r7.get('matched_product') is not None and r7.get('matched_product').get('name') == 'Pazham Pori'}")
    print(f"   Spoken: {r7.get('spoken_response')}")
    assert r7.get('intent') == "out_of_scope"
    assert r7.get('next_state') == "ASKING_QUANTITY"
    assert r7.get('matched_product', {}).get('name') == "Pazham Pori"
    assert r7.get('action') == "STAY"
    assert r7.get('spoken_response') == FALLBACK_MSG
    print("   -> [PASS]")

    # 8. Unrelated question during "Would you like anything else?" → fallback + remain in that state
    cart_with_item = [{"product_id": pazham_id, "product_name": "Pazham Pori", "quantity": 2, "unit_price": 12.0, "unit": "piece"}]
    r8 = client.post("/api/voice/process", json={
        "transcript": "What is the square root of 144?",
        "current_state": "ASKING_ANYTHING_ELSE",
        "cart_items": cart_with_item
    }).json()
    print(f"\n8. Unrelated question during ASKING_ANYTHING_ELSE ('What is the square root of 144?')")
    print(f"   Intent: {r8.get('intent')} | Next State: {r8.get('next_state')} | Action: {r8.get('action')}")
    print(f"   Spoken: {r8.get('spoken_response')}")
    assert r8.get('intent') == "out_of_scope"
    assert r8.get('next_state') == "ASKING_ANYTHING_ELSE"
    assert r8.get('action') == "STAY"
    assert r8.get('spoken_response') == FALLBACK_MSG
    print("   -> [PASS]")

    # 9. Unrelated question during confirmation → fallback + do NOT create order
    r9 = client.post("/api/voice/process", json={
        "transcript": "Can you write a python script for me?",
        "current_state": "CART",
        "cart_items": cart_with_item
    }).json()
    print(f"\n9. Unrelated question during confirmation ('Can you write a python script for me?')")
    print(f"   Intent: {r9.get('intent')} | Next State: {r9.get('next_state')} | Action: {r9.get('action')}")
    print(f"   Spoken: {r9.get('spoken_response')}")
    assert r9.get('intent') == "out_of_scope"
    assert r9.get('next_state') == "CART"
    assert r9.get('action') == "STAY"
    assert r9.get('spoken_response') == FALLBACK_MSG
    print("   -> [PASS]")

    # 10. Normal ordering must still work: Pazham Pori → quantity → anything else → cart → confirmation → bill + QR
    print(f"\n10. Normal ordering: Pazham Pori -> quantity -> anything else -> cart -> confirmation -> bill + QR")
    # Step 10a: Select Pazham Pori
    s1 = client.post("/api/voice/process", json={
        "transcript": "പഴംപൊരി വേണം",
        "current_state": "MENU",
        "cart_items": []
    }).json()
    print(f"    Step A: 'പഴംപൊരി വേണം' -> State: {s1.get('next_state')}, Prod: {s1.get('matched_product', {}).get('name')}, Action: {s1.get('action')}")
    assert s1.get('next_state') == "ASKING_QUANTITY"
    assert s1.get('matched_product', {}).get('name') == "Pazham Pori"
    assert s1.get('action') == "SELECT_PRODUCT"

    # Step 10b: Quantity 2
    s2 = client.post("/api/voice/process", json={
        "transcript": "രണ്ട്",
        "current_state": "ASKING_QUANTITY",
        "selected_product_id": pazham_id,
        "cart_items": []
    }).json()
    print(f"    Step B: 'രണ്ട്' -> State: {s2.get('next_state')}, Action: {s2.get('action')}, Qty: {s2.get('quantity')}")
    assert s2.get('next_state') == "ASKING_ANYTHING_ELSE"
    assert s2.get('quantity') == 2
    assert s2.get('action') == "ADD_ITEM"

    # Step 10c: Finish ordering ("വേണ്ട")
    s3 = client.post("/api/voice/process", json={
        "transcript": "വേണ്ട",
        "current_state": "ASKING_ANYTHING_ELSE",
        "cart_items": cart_with_item
    }).json()
    print(f"    Step C: 'വേണ്ട' -> State: {s3.get('next_state')}, Action: {s3.get('action')}")
    assert s3.get('next_state') == "CART"
    assert s3.get('action') == "PROCEED_CART"

    # Step 10d: Confirm order ("ശരി")
    s4 = client.post("/api/voice/process", json={
        "transcript": "ശരി",
        "current_state": "CART",
        "cart_items": cart_with_item
    }).json()
    print(f"    Step D: 'ശരി' -> State: {s4.get('next_state')}, Action: {s4.get('action')}")
    assert s4.get('next_state') == "BILL"
    assert s4.get('action') == "CONFIRM_ORDER"
    print("   -> [PASS]")

    print("\n" + "=" * 75)
    print("ALL 10 SCENARIOS PASSED WITH EXACT ORDER-ONLY CONSTRAINTS!")
    print("=" * 75)

if __name__ == "__main__":
    run_tests()
