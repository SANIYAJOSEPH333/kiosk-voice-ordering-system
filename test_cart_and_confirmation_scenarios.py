from fastapi.testclient import TestClient
from backend.main import app
from backend.database.database import get_db
from backend.models.models import Product

client = TestClient(app)

def run_tests():
    print("=" * 75)
    print("TESTING VIEW CART & NATURAL ORDER CONFIRMATION SCENARIOS")
    print("=" * 75)

    db = next(get_db())
    products = db.query(Product).all()
    p_map = {p.name: p.id for p in products}

    # Cart Setup: Pazham Pori × 2 (₹12 each = 24), Tea × 1 (₹10 = 10), Coffee × 2 (₹15 each = 30) -> Total = 64
    cart_items = [
        {"product_id": p_map["Pazham Pori"], "product_name": "Pazham Pori", "quantity": 2, "unit_price": 12.0, "unit": "piece"},
        {"product_id": p_map["Tea"], "product_name": "Tea", "quantity": 1, "unit_price": 10.0, "unit": "cup"},
        {"product_id": p_map["Coffee"], "product_name": "Coffee", "quantity": 2, "unit_price": 15.0, "unit": "cup"}
    ]

    expected_view_cart_speech = "നിങ്ങൾ രണ്ട് പഴംപൊരിയും ഒരു ചായയും രണ്ട് കാപ്പിയും ആണ് ഓർഡർ ചെയ്തിരിക്കുന്നത്."

    # ==========================================================
    # GROUP 1: VIEW CART TESTS
    # ==========================================================
    print("\n--- GROUP 1: VIEW CART SUMMARY TESTS ---")

    # 1. "entokkeyanu order cheythath?"
    r1 = client.post("/api/voice/process", json={
        "transcript": "entokkeyanu order cheythath?",
        "current_state": "MENU",
        "cart_items": cart_items
    }).json()
    print(f"\n1. 'entokkeyanu order cheythath?'")
    print(f"   Intent: {r1.get('intent')} | Action: {r1.get('action')}")
    print(f"   Spoken: {r1.get('spoken_response')}")
    assert r1.get('intent') == "view_cart"
    assert r1.get('action') == "STAY"
    assert r1.get('spoken_response') == expected_view_cart_speech
    print("   -> [PASS]")

    # 2. "എന്തൊക്കെയാണ് ഓർഡർ ചെയ്തത്?"
    r2 = client.post("/api/voice/process", json={
        "transcript": "എന്തൊക്കെയാണ് ഓർഡർ ചെയ്തത്?",
        "current_state": "MENU",
        "cart_items": cart_items
    }).json()
    print(f"\n2. 'എന്തൊക്കെയാണ് ഓർഡർ ചെയ്തത്?'")
    print(f"   Intent: {r2.get('intent')} | Action: {r2.get('action')}")
    print(f"   Spoken: {r2.get('spoken_response')}")
    assert r2.get('intent') == "view_cart"
    assert r2.get('action') == "STAY"
    assert r2.get('spoken_response') == expected_view_cart_speech
    print("   -> [PASS]")

    # 3. "What did I order?"
    r3 = client.post("/api/voice/process", json={
        "transcript": "What did I order?",
        "current_state": "MENU",
        "cart_items": cart_items
    }).json()
    print(f"\n3. 'What did I order?'")
    print(f"   Intent: {r3.get('intent')} | Action: {r3.get('action')}")
    print(f"   Spoken: {r3.get('spoken_response')}")
    assert r3.get('intent') == "view_cart"
    assert r3.get('action') == "STAY"
    assert r3.get('spoken_response') == expected_view_cart_speech
    print("   -> [PASS]")

    # 4. "ente cart il enthokkeyanu?"
    r4 = client.post("/api/voice/process", json={
        "transcript": "ente cart il enthokkeyanu?",
        "current_state": "MENU",
        "cart_items": cart_items
    }).json()
    print(f"\n4. 'ente cart il enthokkeyanu?'")
    print(f"   Intent: {r4.get('intent')} | Action: {r4.get('action')}")
    print(f"   Spoken: {r4.get('spoken_response')}")
    assert r4.get('intent') == "view_cart"
    assert r4.get('action') == "STAY"
    assert r4.get('spoken_response') == expected_view_cart_speech
    print("   -> [PASS]")

    # 5. "order onnu parayamo?"
    r5 = client.post("/api/voice/process", json={
        "transcript": "order onnu parayamo?",
        "current_state": "MENU",
        "cart_items": cart_items
    }).json()
    print(f"\n5. 'order onnu parayamo?'")
    print(f"   Intent: {r5.get('intent')} | Action: {r5.get('action')}")
    print(f"   Spoken: {r5.get('spoken_response')}")
    assert r5.get('intent') == "view_cart"
    assert r5.get('action') == "STAY"
    assert r5.get('spoken_response') == expected_view_cart_speech
    print("   -> [PASS]")

    # Empty Cart test
    r_empty = client.post("/api/voice/process", json={
        "transcript": "entokkeyanu order cheythath?",
        "current_state": "MENU",
        "cart_items": []
    }).json()
    print(f"\n5b. Empty Cart test: 'entokkeyanu order cheythath?'")
    print(f"   Intent: {r_empty.get('intent')} | Action: {r_empty.get('action')}")
    print(f"   Spoken: {r_empty.get('spoken_response')}")
    assert r_empty.get('intent') == "view_cart"
    assert r_empty.get('spoken_response') == "നിങ്ങളുടെ കാർട്ട് ഇപ്പോൾ കാലിയാണ്."
    print("   -> [PASS]")

    # 6. "ആകെ എത്രയാണ്?" -> Total only
    r6 = client.post("/api/voice/process", json={
        "transcript": "ആകെ എത്രയാണ്?",
        "current_state": "MENU",
        "cart_items": cart_items
    }).json()
    print(f"\n6. 'ആകെ എത്രയാണ്?' (Total request)")
    print(f"   Intent: {r6.get('intent')} | Action: {r6.get('action')}")
    print(f"   Spoken: {r6.get('spoken_response')}")
    assert r6.get('intent') == "ask_cart_info"
    assert "ആകെ തുക" in r6.get('spoken_response') or "രൂപയാണ്" in r6.get('spoken_response')
    assert "നിങ്ങൾ രണ്ട് പഴംപൊരിയും" not in r6.get('spoken_response')
    print("   -> [PASS]")

    # ==========================================================
    # GROUP 2: CONFIRMATION TESTS AT ASKING_ORDER_CONFIRMATION / CART
    # ==========================================================
    print("\n--- GROUP 2: NATURAL ORDER CONFIRMATION TESTS ---")

    confirmation_phrases = [
        (7, "aah mathi"),
        (8, "order cheyyuka"),
        (9, "order cheytho"),
        (10, "mathi ithrayum"),
        (11, "ശരി"),
        (12, "Okay"),
        (13, "Go ahead"),
        (13.1, "Sure"),
        (13.2, "Yes please"),
        (13.3, "Place the order"),
        (13.4, "ഓർഡർ ചെയ്തോളൂ"),
        (13.5, "ആ മതി")
    ]

    for num, phrase in confirmation_phrases:
        res = client.post("/api/voice/process", json={
            "transcript": phrase,
            "current_state": "CART",
            "cart_items": cart_items
        }).json()
        print(f"\n{num}. Confirmation in CART: '{phrase}'")
        print(f"   Intent: {res.get('intent')} | Next State: {res.get('next_state')} | Action: {res.get('action')}")
        print(f"   Spoken: {res.get('spoken_response')[:50]}...")
        assert res.get('intent') == "confirm_order"
        assert res.get('next_state') == "BILL"
        assert res.get('action') == "CONFIRM_ORDER"
        print("   -> [PASS]")

    # ==========================================================
    # GROUP 3: STATE-AWARE "MATHI" TESTS
    # ==========================================================
    print("\n--- GROUP 3: STATE-AWARE 'MATHI' TESTS ---")

    # 14. "mathi" at ASKING_ANYTHING_ELSE -> finish_ordering -> CART (NOT confirm_order/BILL)
    r14 = client.post("/api/voice/process", json={
        "transcript": "mathi",
        "current_state": "ASKING_ANYTHING_ELSE",
        "cart_items": cart_items
    }).json()
    print(f"\n14. 'mathi' at ASKING_ANYTHING_ELSE")
    print(f"   Intent: {r14.get('intent')} | Next State: {r14.get('next_state')} | Action: {r14.get('action')}")
    assert r14.get('intent') == "finish_ordering"
    assert r14.get('next_state') == "CART"
    assert r14.get('action') == "PROCEED_CART"
    print("   -> [PASS] (Correctly transitioned to CART, not BILL)")

    # 15. "mathi" at ASKING_ORDER_CONFIRMATION / CART -> confirm_order -> BILL
    r15 = client.post("/api/voice/process", json={
        "transcript": "mathi",
        "current_state": "CART",
        "cart_items": cart_items
    }).json()
    print(f"\n15. 'mathi' at CART")
    print(f"   Intent: {r15.get('intent')} | Next State: {r15.get('next_state')} | Action: {r15.get('action')}")
    assert r15.get('intent') == "confirm_order"
    assert r15.get('next_state') == "BILL"
    assert r15.get('action') == "CONFIRM_ORDER"
    print("   -> [PASS] (Correctly transitioned to BILL & confirmed order)")

    # 16. "aah mathi" at ASKING_ORDER_CONFIRMATION -> confirm_order
    r16 = client.post("/api/voice/process", json={
        "transcript": "aah mathi",
        "current_state": "CART",
        "cart_items": cart_items
    }).json()
    print(f"\n16. 'aah mathi' at CART")
    print(f"   Intent: {r16.get('intent')} | Next State: {r16.get('next_state')} | Action: {r16.get('action')}")
    assert r16.get('intent') == "confirm_order"
    assert r16.get('next_state') == "BILL"
    assert r16.get('action') == "CONFIRM_ORDER"
    print("   -> [PASS]")

    # 17. "order cheyyuka" at ASKING_ORDER_CONFIRMATION -> confirm_order
    r17 = client.post("/api/voice/process", json={
        "transcript": "order cheyyuka",
        "current_state": "CART",
        "cart_items": cart_items
    }).json()
    print(f"\n17. 'order cheyyuka' at CART")
    print(f"   Intent: {r17.get('intent')} | Next State: {r17.get('next_state')} | Action: {r17.get('action')}")
    assert r17.get('intent') == "confirm_order"
    assert r17.get('next_state') == "BILL"
    assert r17.get('action') == "CONFIRM_ORDER"
    print("   -> [PASS]")

    # 18. "order cheytho" at ASKING_ORDER_CONFIRMATION -> confirm_order
    r18 = client.post("/api/voice/process", json={
        "transcript": "order cheytho",
        "current_state": "CART",
        "cart_items": cart_items
    }).json()
    print(f"\n18. 'order cheytho' at CART")
    print(f"   Intent: {r18.get('intent')} | Next State: {r18.get('next_state')} | Action: {r18.get('action')}")
    assert r18.get('intent') == "confirm_order"
    assert r18.get('next_state') == "BILL"
    assert r18.get('action') == "CONFIRM_ORDER"
    print("   -> [PASS]")

    print("\n" + "=" * 75)
    print("ALL 18+ VIEW CART & NATURAL CONFIRMATION SCENARIOS PASSED PERFECTLY!")
    print("=" * 75)

if __name__ == "__main__":
    run_tests()
