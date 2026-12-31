import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database.seed import seed_database
from backend.voice.nlu import (
    extract_quantity, match_product, extract_product_and_quantity,
    is_greeting, is_negative, is_affirmative, is_order_confirmed,
    is_confirmation_rejected, is_cancel, is_ask_menu, is_ask_price
)

client = TestClient(app)

@pytest.fixture(scope="session", autouse=True)
def setup_db():
    seed_database()

AVAILABLE_MENU = [
    "Pazham Pori", "Ulli Vada", "Parippu Vada", "Medhu Vada",
    "Mulaku Bajji", "Egg Bajji", "Chicken Cutlet", "Tea", "Coffee",
    "Paal Kappa & Fish Curry"
]

def test_health():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"
    assert res.json()["restaurant"] == "വൈന്നേരം"

def test_menu_categories():
    res = client.get("/api/menu/categories")
    assert res.status_code == 200
    cats = res.json()
    names = [c["name"] for c in cats]
    assert "Snacks" in names
    assert "Beverages" in names
    assert "Meals" in names

def test_menu_products():
    res = client.get("/api/menu/products")
    assert res.status_code == 200
    products = res.json()
    assert len(products) == 10
    
    prod_map = {p["name"]: p for p in products}
    assert prod_map["Pazham Pori"]["price"] == 10.0
    assert prod_map["Pazham Pori"]["unit"] == "piece"

    assert prod_map["Tea"]["price"] == 10.0
    assert prod_map["Tea"]["unit"] == "cup"

    assert prod_map["Coffee"]["price"] == 10.0
    assert prod_map["Coffee"]["unit"] == "cup"

    assert prod_map["Egg Bajji"]["price"] == 15.0
    assert prod_map["Egg Bajji"]["unit"] == "piece"

    assert prod_map["Chicken Cutlet"]["price"] == 25.0
    assert prod_map["Chicken Cutlet"]["unit"] == "piece"

    assert prod_map["Paal Kappa & Fish Curry"]["price"] == 100.0
    assert prod_map["Paal Kappa & Fish Curry"]["unit"] == "plate"

def test_order_creation_and_bill():
    prods = client.get("/api/menu/products").json()
    p_map = {p["name"]: p["id"] for p in prods}

    # Order 2 Pazham Pori (2 * 10 = 20) and 1 Tea (1 * 10 = 10)
    # Subtotal = 30.0, Tax (5%) = 1.50, Total = 31.50
    order_payload = {
        "items": [
            {"product_id": p_map["Pazham Pori"], "quantity": 2},
            {"product_id": p_map["Tea"], "quantity": 1}
        ]
    }
    res = client.post("/api/orders", json=order_payload)
    assert res.status_code == 201
    order_data = res.json()
    assert order_data["subtotal"] == 30.0
    assert order_data["tax"] == 1.50
    assert order_data["total"] == 31.50
    assert len(order_data["items"]) == 2

    bill_res = client.get(f"/api/bills/{order_data['id']}")
    assert bill_res.status_code == 200
    bill_data = bill_res.json()
    assert bill_data["total"] == 31.50
    assert bill_data["restaurant_name"] == "വൈന്നേരം"
    assert "data:image/png;base64" in bill_data["qr_code"]

def test_nlu_quantity_extraction():
    # English words, homophones, and numbers
    assert extract_quantity("one") == 1
    assert extract_quantity("won") == 1
    assert extract_quantity("two") == 2
    assert extract_quantity("to") == 2
    assert extract_quantity("too") == 2
    assert extract_quantity("tree") == 3
    assert extract_quantity("three pieces") == 3
    assert extract_quantity("four") == 4
    assert extract_quantity("for") == 4
    assert extract_quantity("give me four") == 4
    assert extract_quantity("just 1") == 1
    assert extract_quantity("a couple of teas") == 2
    assert extract_quantity("half dozen") == 6
    assert extract_quantity("5") == 5
    assert extract_quantity("2pcs") == 2
    assert extract_quantity("3 plates") == 3
    assert extract_quantity("make it two") == 2
    assert extract_quantity("put 3 please") == 3
    assert extract_quantity("2 nos") == 2
    assert extract_quantity("two of them") == 2
    assert extract_quantity("i want to have three pazham pori") == 3
    assert extract_quantity("order for two people") == 2

    # Corrections with negative words
    assert extract_quantity("No, three") == 3
    assert extract_quantity("no 4") == 4
    assert extract_quantity("actually two") == 2

    # Manglish / Colloquial variants
    assert extract_quantity("oru") == 1
    assert extract_quantity("oru cup") == 1
    assert extract_quantity("oru piece") == 1
    assert extract_quantity("rendu piece") == 2
    assert extract_quantity("randu") == 2
    assert extract_quantity("randu plate") == 2
    assert extract_quantity("moonu") == 3
    assert extract_quantity("naalu") == 4
    assert extract_quantity("anchu") == 5
    assert extract_quantity("randu venam") == 2
    assert extract_quantity("oru mathi") == 1
    assert extract_quantity("rendu mathi") == 2
    assert extract_quantity("moonu ennam tharu") == 3
    assert extract_quantity("2 parcel") == 2
    assert extract_quantity("randu ittolu") == 2

    # Boundary & invalid quantities
    assert extract_quantity("zero") is None
    assert extract_quantity("0") is None
    assert extract_quantity("100") is None  # Exceeds max 50

def test_all_10_products_exact_and_aliases():
    """Verifies recognition for all 10 menu items and common aliases."""
    test_cases = [
        # Pazham Pori
        ("Pazham Pori", "Pazham Pori"),
        ("pazham poori", "Pazham Pori"),
        ("give me pazham pori", "Pazham Pori"),
        ("one pazham pori", "Pazham Pori"),
        ("two pazham poris", "Pazham Pori"),
        ("banana fritter", "Pazham Pori"),
        ("banana fritters", "Pazham Pori"),
        ("ethakka appam", "Pazham Pori"),
        ("pazham bori", "Pazham Pori"),
        
        # Ulli Vada
        ("Ulli Vada", "Ulli Vada"),
        ("ulli vada", "Ulli Vada"),
        ("ulli wada", "Ulli Vada"),
        ("onion vada", "Ulli Vada"),
        ("onion wada", "Ulli Vada"),
        ("onion fritters", "Ulli Vada"),
        ("pyaz vada", "Ulli Vada"),
        
        # Parippu Vada
        ("Parippu Vada", "Parippu Vada"),
        ("parippu vada", "Parippu Vada"),
        ("parippu wada", "Parippu Vada"),
        ("dal vada", "Parippu Vada"),
        ("dal wada", "Parippu Vada"),
        ("chana dal vada", "Parippu Vada"),
        
        # Medhu Vada
        ("Medhu Vada", "Medhu Vada"),
        ("medhu vada", "Medhu Vada"),
        ("medu vada", "Medhu Vada"),
        ("medhu wada", "Medhu Vada"),
        ("uzhunnu vada", "Medhu Vada"),
        ("uzhunnu wada", "Medhu Vada"),
        
        # Mulaku Bajji
        ("Mulaku Bajji", "Mulaku Bajji"),
        ("mulaku bajji", "Mulaku Bajji"),
        ("chilli bajji", "Mulaku Bajji"),
        ("chili bajji", "Mulaku Bajji"),
        ("chilli fritter", "Mulaku Bajji"),
        ("mirchi bajji", "Mulaku Bajji"),
        
        # Egg Bajji
        ("Egg Bajji", "Egg Bajji"),
        ("egg bajji", "Egg Bajji"),
        ("egg bhaji", "Egg Bajji"),
        ("egg fritter", "Egg Bajji"),
        ("mutta bajji", "Egg Bajji"),
        ("anda bajji", "Egg Bajji"),
        
        # Chicken Cutlet
        ("Chicken Cutlet", "Chicken Cutlet"),
        ("chicken cutlet", "Chicken Cutlet"),
        ("chicken cutlets", "Chicken Cutlet"),
        ("chicken cutter", "Chicken Cutlet"),
        ("give me a chicken cutlet", "Chicken Cutlet"),
        ("chicken patty", "Chicken Cutlet"),
        
        # Tea
        ("Tea", "Tea"),
        ("tea", "Tea"),
        ("two teas", "Tea"),
        ("chai", "Tea"),
        ("chaya", "Tea"),
        ("chaaya", "Tea"),
        ("hot tea", "Tea"),
        
        # Coffee
        ("Coffee", "Coffee"),
        ("coffee", "Coffee"),
        ("two coffees", "Coffee"),
        ("kaapi", "Coffee"),
        ("kappi", "Coffee"),
        ("filter coffee", "Coffee"),
        
        # Paal Kappa & Fish Curry
        ("Paal Kappa & Fish Curry", "Paal Kappa & Fish Curry"),
        ("paal kappa fish curry", "Paal Kappa & Fish Curry"),
        ("kappa fish curry", "Paal Kappa & Fish Curry"),
        ("paal kappa and fish curry", "Paal Kappa & Fish Curry"),
        ("tapioca and fish curry", "Paal Kappa & Fish Curry"),
        ("kappa and fish curry", "Paal Kappa & Fish Curry")
    ]

    for query, expected_name in test_cases:
        res = match_product(query, AVAILABLE_MENU)
        assert res.product_name == expected_name, f"Failed for query: '{query}', got: '{res.product_name}'"
        assert res.confidence >= 0.85, f"Confidence too low ({res.confidence}) for query: '{query}'"

def test_natural_speech_sentences():
    """Verifies natural sentences requested in item 9."""
    # 1. "Can I get a coffee?" -> Coffee
    r1, q1 = extract_product_and_quantity("Can I get a coffee?", AVAILABLE_MENU)
    assert r1.product_name == "Coffee"
    assert r1.confidence >= 0.85

    # 2. "Give me two chicken cutlets." -> Chicken Cutlet x 2
    r2, q2 = extract_product_and_quantity("Give me two chicken cutlets.", AVAILABLE_MENU)
    assert r2.product_name == "Chicken Cutlet"
    assert q2 == 2

    # 3. "I'll have a tea." -> Tea
    r3, q3 = extract_product_and_quantity("I'll have a tea.", AVAILABLE_MENU)
    assert r3.product_name == "Tea"

    # 4. "I want some pazham pori." -> Pazham Pori
    r4, q4 = extract_product_and_quantity("I want some pazham pori.", AVAILABLE_MENU)
    assert r4.product_name == "Pazham Pori"

    # 5. "Can I get three ulli vadas?" -> Ulli Vada x 3
    r5, q5 = extract_product_and_quantity("Can I get three ulli vadas?", AVAILABLE_MENU)
    assert r5.product_name == "Ulli Vada"
    assert q5 == 3

    # 6. "Give me one plate of paal kappa and fish curry." -> Paal Kappa & Fish Curry x 1
    r6, q6 = extract_product_and_quantity("Give me one plate of paal kappa and fish curry.", AVAILABLE_MENU)
    assert r6.product_name == "Paal Kappa & Fish Curry"
    assert q6 == 1

    # 7. "Two coffees please." -> Coffee x 2
    r7, q7 = extract_product_and_quantity("Two coffees please.", AVAILABLE_MENU)
    assert r7.product_name == "Coffee"
    assert q7 == 2

def test_disambiguation_between_similar_products():
    """Verifies that generic category words (e.g. 'vada', 'bajji') trigger disambiguation and never guess blindly."""
    # Generic "vada"
    res_vada = match_product("vada", AVAILABLE_MENU)
    assert res_vada.is_ambiguous is True
    assert res_vada.product_name is None
    candidate_names = [c.product_name for c in res_vada.candidate_products]
    assert "Ulli Vada" in candidate_names
    assert "Parippu Vada" in candidate_names
    assert "Medhu Vada" in candidate_names

    # Voice API endpoint
    res_api = client.post("/api/voice/process", json={
        "transcript": "vada",
        "current_state": "MENU",
        "cart_items": []
    })
    assert res_api.status_code == 200
    data = res_api.json()
    assert data["action"] == "STAY"

    # Generic "bajji"
    res_bajji = match_product("bajji", AVAILABLE_MENU)
    assert res_bajji.is_ambiguous is True
    candidate_names_bajji = [c.product_name for c in res_bajji.candidate_products]
    assert "Mulaku Bajji" in candidate_names_bajji
    assert "Egg Bajji" in candidate_names_bajji

def test_corrections_in_dialogue_flow():
    """Tests natural corrections like 'No, three' or 'Actually, coffee'."""
    prods = client.get("/api/menu/products").json()
    p_map = {p["name"]: p["id"] for p in prods}

    # In ASKING_QUANTITY: Customer says "No, three"
    res_corr_qty = client.post("/api/voice/process", json={
        "transcript": "No, three",
        "current_state": "ASKING_QUANTITY",
        "selected_product_id": p_map["Pazham Pori"],
        "cart_items": []
    })
    assert res_corr_qty.status_code == 200
    d_qty = res_corr_qty.json()
    assert d_qty["intent"] == "set_quantity"
    assert d_qty["quantity"] == 3
    assert d_qty["next_state"] == "ASKING_ANYTHING_ELSE"

    # In ASKING_QUANTITY: Customer switches item "Actually, coffee"
    res_corr_item = client.post("/api/voice/process", json={
        "transcript": "Actually, coffee",
        "current_state": "ASKING_QUANTITY",
        "selected_product_id": p_map["Pazham Pori"],
        "cart_items": []
    })
    assert res_corr_item.status_code == 200
    d_item = res_corr_item.json()
    assert d_item["intent"] in ["select_product", "add_to_cart"]
    assert d_item["matched_product"]["name"] == "Coffee"
    assert d_item["next_state"] in ["ASKING_QUANTITY", "ASKING_ANYTHING_ELSE"]

def test_full_voice_ordering_conversation_flow():
    prods = client.get("/api/menu/products").json()
    p_map = {p["name"]: p["id"] for p in prods}

    # Step 1: WELCOME -> Start
    res1 = client.post("/api/voice/process", json={"transcript": "hello", "current_state": "WELCOME"})
    assert res1.status_code == 200
    d1 = res1.json()
    assert d1["next_state"] == "MENU"
    assert d1["action"] == "START_ORDER"

    # Step 2: MENU -> "I want pazham poori"
    res2 = client.post("/api/voice/process", json={"transcript": "I want pazham poori", "current_state": "MENU"})
    assert res2.status_code == 200
    d2 = res2.json()
    assert d2["next_state"] == "ASKING_QUANTITY"
    assert d2["matched_product"]["name"] == "Pazham Pori"

    # Step 3: ASKING_QUANTITY -> "Two"
    res3 = client.post("/api/voice/process", json={
        "transcript": "Two",
        "current_state": "ASKING_QUANTITY",
        "selected_product_id": p_map["Pazham Pori"]
    })
    assert res3.status_code == 200
    d3 = res3.json()
    assert d3["next_state"] == "ASKING_ANYTHING_ELSE"
    assert d3["quantity"] == 2
    assert d3["action"] == "ADD_ITEM"

    # Step 4: ASKING_ANYTHING_ELSE -> "one coffee please"
    res4 = client.post("/api/voice/process", json={
        "transcript": "one coffee please",
        "current_state": "ASKING_ANYTHING_ELSE",
        "cart_items": [{"product_id": p_map["Pazham Pori"], "product_name": "Pazham Pori", "quantity": 2, "unit_price": 10.0, "unit": "piece"}]
    })
    assert res4.status_code == 200
    d4 = res4.json()
    assert d4["next_state"] == "ASKING_ANYTHING_ELSE"
    assert d4["matched_product"]["name"] == "Coffee"
    assert d4["quantity"] == 1
    assert d4["action"] == "ADD_ITEM"

    # Step 5: ASKING_ANYTHING_ELSE -> "No, that's all"
    res5 = client.post("/api/voice/process", json={
        "transcript": "No, that's all",
        "current_state": "ASKING_ANYTHING_ELSE",
        "cart_items": [
            {"product_id": p_map["Pazham Pori"], "product_name": "Pazham Pori", "quantity": 2, "unit_price": 10.0, "unit": "piece"},
            {"product_id": p_map["Coffee"], "product_name": "Coffee", "quantity": 1, "unit_price": 10.0, "unit": "cup"}
        ]
    })
    assert res5.status_code == 200
    d5 = res5.json()
    assert d5["next_state"] == "CART"
    assert d5["action"] == "PROCEED_CART"

    # Step 6: CART -> "Confirm order"
    res6 = client.post("/api/voice/process", json={
        "transcript": "Confirm order",
        "current_state": "CART",
        "cart_items": [
            {"product_id": p_map["Pazham Pori"], "product_name": "Pazham Pori", "quantity": 2, "unit_price": 10.0, "unit": "piece"},
            {"product_id": p_map["Coffee"], "product_name": "Coffee", "quantity": 1, "unit_price": 10.0, "unit": "cup"}
        ]
    })
    assert res6.status_code == 200
    d6 = res6.json()
    assert d6["next_state"] == "BILL"
    assert d6["action"] == "CONFIRM_ORDER"

def test_nonexistent_product_and_out_of_scope():
    """Verifies that non-existent items are never invented."""
    # Non-existent food item
    res_pizza = client.post("/api/voice/process", json={
        "transcript": "I want a large pepperoni pizza",
        "current_state": "MENU",
        "cart_items": []
    })
    assert res_pizza.status_code == 200
    d_pizza = res_pizza.json()
    assert d_pizza["intent"] in ["unknown_product", "unclear"]
    assert d_pizza["matched_product"] is None
    assert d_pizza["action"] in ["UNKNOWN_PRODUCT", "STAY"]

    # Out of scope general question
    res_weather = client.post("/api/voice/process", json={
        "transcript": "What is the weather today?",
        "current_state": "MENU",
        "cart_items": []
    })
    assert res_weather.status_code == 200
    d_weather = res_weather.json()
    assert d_weather["intent"] == "out_of_scope"
    assert "മെനുവിനെക്കുറിച്ചും" in d_weather["spoken_response"] or "ക്ഷമിക്കണം" in d_weather["spoken_response"]

def test_the_9_restaurant_noise_and_conversation_scenarios():
    """Validates the 9 exact test scenarios specified in the requirements."""
    prods = client.get("/api/menu/products").json()
    p_map = {p["name"]: p["id"] for p in prods}

    # TEST 1: Quiet room -> "Pazham Pori"
    r1 = client.post("/api/voice/process", json={"transcript": "Pazham Pori", "current_state": "MENU"}).json()
    assert r1["matched_product"]["name"] == "Pazham Pori"
    assert r1["action"] == "SELECT_PRODUCT"

    # TEST 2: Fan/AC running (phonetic variation) -> "pazham poori"
    r2 = client.post("/api/voice/process", json={"transcript": "pazham poori", "current_state": "MENU"}).json()
    assert r2["matched_product"]["name"] == "Pazham Pori"

    # TEST 3: Background conversation while customer says "Coffee"
    r3 = client.post("/api/voice/process", json={"transcript": "one coffee please", "current_state": "MENU"}).json()
    assert r3["matched_product"]["name"] == "Coffee"
    assert r3["quantity"] == 1

    # TEST 4: Restaurant noise -> "Two chicken cutlets"
    r4 = client.post("/api/voice/process", json={"transcript": "Two chicken cutlets", "current_state": "MENU"}).json()
    assert r4["matched_product"]["name"] == "Chicken Cutlet"
    assert r4["quantity"] == 2

    # TEST 5: TV/radio speech in background -> Do not create order
    r5 = client.post("/api/voice/process", json={"transcript": "Breaking news from the parliament today", "current_state": "MENU"}).json()
    assert r5["matched_product"] is None
    assert r5["action"] == "STAY"

    # TEST 7: Customer remains silent -> Empty transcript
    r7 = client.post("/api/voice/process", json={"transcript": "", "current_state": "MENU"}).json()
    assert r7["matched_product"] is None
    assert r7["action"] == "STAY"

    # TEST 8: Customer or background says unrelated sentence in ASKING_QUANTITY
    # Case 8a: Off-topic topic chatter (e.g. movies/weather/news)
    r8a = client.post("/api/voice/process", json={
        "transcript": "Did you watch the movie yesterday?",
        "current_state": "ASKING_QUANTITY",
        "selected_product_id": p_map["Pazham Pori"]
    }).json()
    assert r8a["intent"] == "out_of_scope"
    assert r8a["quantity"] is None
    assert r8a["action"] == "STAY"

    # Case 8b: Unrelated ambient speech not containing quantity
    r8b = client.post("/api/voice/process", json={
        "transcript": "Are you coming tomorrow?",
        "current_state": "ASKING_QUANTITY",
        "selected_product_id": p_map["Pazham Pori"]
    }).json()
    assert r8b["intent"] == "unclear"
    assert r8b["quantity"] is None
    assert r8b["action"] == "STAY"

    # TEST 9: Customer says unclear/ambiguous food name -> "vada"
    r9 = client.post("/api/voice/process", json={"transcript": "vada", "current_state": "MENU"}).json()
    assert r9["action"] in ["STAY", "SELECT_PRODUCT"]

def test_asking_anything_else_all_user_utterances():
    prods = client.get("/api/menu/products").json()
    p_map = {p["name"]: p["id"] for p in prods}
    cart_payload = [{"product_id": p_map["Pazham Pori"], "product_name": "Pazham Pori", "quantity": 2, "unit_price": 10.0, "unit": "piece"}]

    # 1. YES Variants -> Return to MENU (finish_item = false)
    yes_examples = [
        "Yes", "Yeah", "Yep", "Sure", "I want something else",
        "Add another item", "Yes, please", "yes please", "yes add more", "add more",
        "browse menu", "browse full menu", "more items", "add items", "athe", "aam"
    ]
    for text in yes_examples:
        res = client.post("/api/voice/process", json={
            "transcript": text,
            "current_state": "ASKING_ANYTHING_ELSE",
            "cart_items": cart_payload
        })
        assert res.status_code == 200
        d = res.json()
        assert d["next_state"] == "MENU", f"Failed for YES utterance: '{text}'"
        assert d["action"] == "SHOW_MENU", f"Failed action for YES utterance: '{text}'"
        assert d["matched_product"] is None

    # 2. NO Variants -> Move to CART (finish_item = true)
    no_examples = [
        "No", "No, that's all", "That's all", "Nothing else",
        "No thanks", "That's it", "I don't need anything else",
        "Nothing more", "no thats it", "no that's all", "nothing to add",
        "no view cart", "view cart", "done", "finish", "checkout", "finish and checkout",
        "mathi", "venda", "illa"
    ]
    for text in no_examples:
        res = client.post("/api/voice/process", json={
            "transcript": text,
            "current_state": "ASKING_ANYTHING_ELSE",
            "cart_items": cart_payload
        })
        assert res.status_code == 200
        d = res.json()
        assert d["next_state"] == "CART", f"Failed for NO utterance: '{text}'"
        assert d["action"] == "PROCEED_CART", f"Failed action for NO utterance: '{text}'"
        assert "കാർട്ട്" in d["spoken_response"] or "രൂപയാണ്" in d["spoken_response"] or "തുടരട്ടേ" in d["spoken_response"]

    # 3. Direct Next Product Named in ASKING_ANYTHING_ELSE
    res_tea = client.post("/api/voice/process", json={
        "transcript": "two teas",
        "current_state": "ASKING_ANYTHING_ELSE",
        "cart_items": cart_payload
    })
    assert res_tea.status_code == 200
    d_tea = res_tea.json()
    assert d_tea["intent"] in ["select_product", "add_to_cart"]
    assert d_tea["next_state"] == "ASKING_ANYTHING_ELSE"
    assert d_tea["matched_product"]["name"] == "Tea"
    assert d_tea["quantity"] == 2
    assert d_tea["action"] == "ADD_ITEM"

    # 3b. Direct item without quantity -> "Coffee"
    res_coffee = client.post("/api/voice/process", json={
        "transcript": "Coffee",
        "current_state": "ASKING_ANYTHING_ELSE",
        "cart_items": cart_payload
    })
    assert res_coffee.status_code == 200
    d_coffee = res_coffee.json()
    assert d_coffee["intent"] in ["select_product", "add_to_cart"]
    assert d_coffee["next_state"] == "ASKING_QUANTITY"
    assert d_coffee["matched_product"]["name"] == "Coffee"
    assert d_coffee["action"] == "SELECT_PRODUCT"

    # 4. Unclear response -> "Maybe"
    res_unclear = client.post("/api/voice/process", json={
        "transcript": "Maybe",
        "current_state": "ASKING_ANYTHING_ELSE",
        "cart_items": cart_payload
    })
    assert res_unclear.status_code == 200
    d_unclear = res_unclear.json()
    assert d_unclear["intent"] == "unclear"
    assert d_unclear["next_state"] == "ASKING_ANYTHING_ELSE"
    assert d_unclear["action"] == "STAY"

    # 5. Later Cart Confirmation: YES vs NO
    res_cart_yes = client.post("/api/voice/process", json={
        "transcript": "Yes",
        "current_state": "CART",
        "cart_items": cart_payload
    })
    assert res_cart_yes.status_code == 200
    d_cy = res_cart_yes.json()
    assert d_cy["next_state"] == "BILL"
    assert d_cy["action"] == "CONFIRM_ORDER"

    # 5b. NO at Cart -> Stay in Cart for editing
    res_cart_no = client.post("/api/voice/process", json={
        "transcript": "No, change something",
        "current_state": "CART",
        "cart_items": cart_payload
    })
    assert res_cart_no.status_code == 200
    d_cn = res_cart_no.json()
    assert d_cn["next_state"] == "CART"
    assert d_cn["action"] == "MODIFY_CART"

def test_out_of_scope_questions_rejection():
    out_of_scope_queries = [
        "What is the weather today?",
        "Who is the Prime Minister?",
        "Tell me a joke.",
        "What is Python?",
        "What is artificial intelligence?",
        "Can you write a poem?",
        "What is the capital of India?",
        "Tell me a story.",
        "Who won the cricket match?",
        "How do I learn Java?",
        "Search something for me.",
    ]

    for q in out_of_scope_queries:
        res = client.post("/api/voice/process", json={
            "transcript": q,
            "current_state": "MENU",
            "cart_items": []
        })
        assert res.status_code == 200, f"Failed for query: '{q}'"
        d = res.json()
        assert d["intent"] == "out_of_scope", f"Wrong intent for '{q}': {d['intent']}"
        assert "മെനുവിനെക്കുറിച്ചും" in d["spoken_response"] or "ക്ഷമിക്കണം" in d["spoken_response"]
        assert d["next_state"] == "MENU"
        assert d["action"] == "STAY"
        assert d["matched_product"] is None

def test_mixed_utterances():
    """
    Verifies that mixed utterances (out-of-scope request + valid food order)
    ignore the out-of-scope part and fulfill the food order.
    """
    # 1. "Tell me a joke, and then give me two coffees." -> Adds 2 Coffees
    res = client.post("/api/voice/process", json={
        "transcript": "Tell me a joke, and then give me two coffees.",
        "current_state": "MENU",
        "cart_items": []
    })
    assert res.status_code == 200
    d = res.json()
    assert d["intent"] == "select_product"
    assert d["action"] == "ADD_ITEM"
    assert d["matched_product"]["name"] == "Coffee"
    assert d["quantity"] == 2
    assert d["next_state"] == "ASKING_ANYTHING_ELSE"

    # 2. "What is Python, give me pazham pori" -> Selects Pazham Pori
    res2 = client.post("/api/voice/process", json={
        "transcript": "What is Python, give me pazham pori",
        "current_state": "MENU",
        "cart_items": []
    })
    assert res2.status_code == 200
    d2 = res2.json()
    assert d2["intent"] == "select_product"
    assert d2["matched_product"]["name"] == "Pazham Pori"
    assert d2["next_state"] == "ASKING_QUANTITY"

def test_in_scope_restaurant_queries():
    """
    Verifies all in-scope queries: menu, price, availability, info, recommendations,
    budget, cart info, and item removal.
    """
    prods = client.get("/api/menu/products").json()
    p_map = {p["name"]: p["id"] for p in prods}

    # 1. Ask Menu
    res_menu = client.post("/api/voice/process", json={
        "transcript": "What food do you have?",
        "current_state": "MENU"
    })
    assert res_menu.status_code == 200
    d_m = res_menu.json()
    assert d_m["intent"] == "ask_menu"
    assert "പഴംപൊരി" in d_m["spoken_response"] or "മെനുവിൽ" in d_m["spoken_response"]

    # 2. Ask Price
    res_price = client.post("/api/voice/process", json={
        "transcript": "How much is coffee?",
        "current_state": "MENU"
    })
    assert res_price.status_code == 200
    d_p = res_price.json()
    assert d_p["intent"] == "ask_product_price"
    assert "10" in d_p["spoken_response"] or "രൂപ" in d_p["spoken_response"]
    assert d_p["matched_product"]["name"] == "Coffee"

    # 3. Ask Availability
    res_avail = client.post("/api/voice/process", json={
        "transcript": "Do you have chicken cutlet?",
        "current_state": "MENU"
    })
    assert res_avail.status_code == 200
    d_a = res_avail.json()
    assert d_a["intent"] == "ask_product_availability"
    assert "ലഭ്യമാണ്" in d_a["spoken_response"] or "25" in d_a["spoken_response"] or "ഉണ്ട്" in d_a["spoken_response"]
    assert d_a["matched_product"]["name"] == "Chicken Cutlet"

    # 4. Ask Product Info
    res_info = client.post("/api/voice/process", json={
        "transcript": "What is Pazham Pori?",
        "current_state": "MENU"
    })
    assert res_info.status_code == 200
    d_i = res_info.json()
    assert d_i["intent"] == "ask_product_info"
    assert "പഴംപൊരി" in d_i["spoken_response"] or "വിഭവം" in d_i["spoken_response"]

    # 5. Do Not Guess / Unrecorded Info
    res_unknown = client.post("/api/voice/process", json={
        "transcript": "What are the calories in chicken cutlet?",
        "current_state": "MENU"
    })
    assert res_unknown.status_code == 200
    d_u = res_unknown.json()
    assert "ലഭ്യമല്ല" in d_u["spoken_response"] or "വിവരങ്ങൾ" in d_u["spoken_response"] or "ക്ഷമിക്കണം" in d_u["spoken_response"]

    # 6. Recommendation
    res_rec = client.post("/api/voice/process", json={
        "transcript": "I am hungry, can you recommend something?",
        "current_state": "MENU"
    })
    assert res_rec.status_code == 200
    d_r = res_rec.json()
    assert d_r["intent"] == "ask_recommendation"
    assert "നിർദ്ദേശിക്കുന്നത്" in d_r["spoken_response"] or "ചായ" in d_r["spoken_response"] or "വിഭവം" in d_r["spoken_response"]

    # 7. Budget / Cheapest
    res_budget = client.post("/api/voice/process", json={
        "transcript": "What is your cheapest item?",
        "current_state": "MENU"
    })
    assert res_budget.status_code == 200
    d_b = res_budget.json()
    assert d_b["intent"] == "ask_budget_items"
    assert "10" in d_b["spoken_response"] or "രൂപ" in d_b["spoken_response"]

    # 8. Cart Questions
    cart_items = [
        {"product_id": p_map["Tea"], "product_name": "Tea", "quantity": 2, "unit_price": 10.0, "unit": "cup"},
        {"product_id": p_map["Chicken Cutlet"], "product_name": "Chicken Cutlet", "quantity": 1, "unit_price": 25.0, "unit": "piece"}
    ]
    res_cart = client.post("/api/voice/process", json={
        "transcript": "What's my total?",
        "current_state": "CART",
        "cart_items": cart_items
    })
    assert res_cart.status_code == 200
    d_c = res_cart.json()
    assert d_c["intent"] == "ask_cart_info"
    assert "45" in d_c["spoken_response"] or "രൂപ" in d_c["spoken_response"]

    # 9. Ask specific item count in cart
    res_tea_count = client.post("/api/voice/process", json={
        "transcript": "How many teas did I order?",
        "current_state": "CART",
        "cart_items": cart_items
    })
    assert res_tea_count.status_code == 200
    d_tc = res_tea_count.json()
    assert d_tc["intent"] == "ask_cart_info"
    assert "Tea" in d_tc["spoken_response"] or "ചായ" in d_tc["spoken_response"] or "2" in d_tc["spoken_response"]

    # 10. Remove from Cart
    res_rem = client.post("/api/voice/process", json={
        "transcript": "Remove the tea",
        "current_state": "CART",
        "cart_items": cart_items
    })
    assert res_rem.status_code == 200
    d_rm = res_rem.json()
    assert d_rm["intent"] == "remove_from_cart"
    assert d_rm["action"] == "REMOVE_ITEM"
    assert d_rm["matched_product"]["name"] == "Tea"

def test_section_16_fifteen_required_test_cases():
    prods = client.get("/api/menu/products").json()
    p_map = {p["name"]: p["id"] for p in prods}
    cart_items = [
        {"product_id": p_map["Tea"], "product_name": "Tea", "quantity": 2, "unit_price": 10.0, "unit": "cup"}
    ]

    # 1. "What is the capital of India?" -> OUT OF SCOPE
    r1 = client.post("/api/voice/process", json={"transcript": "What is the capital of India?", "current_state": "MENU"}).json()
    assert r1["intent"] == "out_of_scope"
    assert "മെനുവിനെക്കുറിച്ചും" in r1["spoken_response"] or "ക്ഷമിക്കണം" in r1["spoken_response"]
    assert r1["action"] == "STAY"

    # 2. "Tell me a joke." -> OUT OF SCOPE
    r2 = client.post("/api/voice/process", json={"transcript": "Tell me a joke.", "current_state": "MENU"}).json()
    assert r2["intent"] == "out_of_scope"
    assert "മെനുവിനെക്കുറിച്ചും" in r2["spoken_response"] or "ക്ഷമിക്കണം" in r2["spoken_response"]
    assert r2["action"] == "STAY"

    # 3. "What is Python?" -> OUT OF SCOPE
    r3 = client.post("/api/voice/process", json={"transcript": "What is Python?", "current_state": "MENU"}).json()
    assert r3["intent"] == "out_of_scope"
    assert "മെനുവിനെക്കുറിച്ചും" in r3["spoken_response"] or "ക്ഷമിക്കണം" in r3["spoken_response"]
    assert r3["action"] == "STAY"

    # 4. "What is the weather?" -> OUT OF SCOPE
    r4 = client.post("/api/voice/process", json={"transcript": "What is the weather?", "current_state": "MENU"}).json()
    assert r4["intent"] == "out_of_scope"
    assert "മെനുവിനെക്കുറിച്ചും" in r4["spoken_response"] or "ക്ഷമിക്കണം" in r4["spoken_response"]
    assert r4["action"] == "STAY"

    # 5. "How much is tea?" -> IN SCOPE
    r5 = client.post("/api/voice/process", json={"transcript": "How much is tea?", "current_state": "MENU"}).json()
    assert r5["intent"] == "ask_product_price"
    assert "10" in r5["spoken_response"] or "രൂപ" in r5["spoken_response"]
    assert r5["matched_product"]["name"] == "Tea"

    # 6. "What food do you have?" -> IN SCOPE
    r6 = client.post("/api/voice/process", json={"transcript": "What food do you have?", "current_state": "MENU"}).json()
    assert r6["intent"] == "ask_menu"
    assert "പഴംപൊരി" in r6["spoken_response"] or "മെനുവിൽ" in r6["spoken_response"]

    # 7. "I want pazham pori." -> IN SCOPE
    r7 = client.post("/api/voice/process", json={"transcript": "I want pazham pori.", "current_state": "MENU"}).json()
    assert r7["intent"] == "select_product"
    assert r7["matched_product"]["name"] == "Pazham Pori"
    assert r7["action"] == "SELECT_PRODUCT"

    # 8. "Two teas." -> IN SCOPE
    r8 = client.post("/api/voice/process", json={"transcript": "Two teas.", "current_state": "MENU"}).json()
    assert r8["intent"] in ["select_product", "add_to_cart"]
    assert r8["matched_product"]["name"] == "Tea"
    assert r8["quantity"] == 2
    assert r8["action"] == "ADD_ITEM"

    # 9. "Remove the tea." -> IN SCOPE
    r9 = client.post("/api/voice/process", json={"transcript": "Remove the tea.", "current_state": "CART", "cart_items": cart_items}).json()
    assert r9["intent"] == "remove_from_cart"
    assert r9["action"] == "REMOVE_ITEM"
    assert r9["matched_product"]["name"] == "Tea"

    # 10. "That's all." -> IN SCOPE
    r10 = client.post("/api/voice/process", json={"transcript": "That's all.", "current_state": "ASKING_ANYTHING_ELSE", "cart_items": cart_items}).json()
    assert r10["intent"] == "finish_ordering"
    assert r10["next_state"] == "CART"
    assert r10["action"] == "PROCEED_CART"

    # 11. "Cancel my order." -> IN SCOPE
    r11 = client.post("/api/voice/process", json={"transcript": "Cancel my order.", "current_state": "MENU"}).json()
    assert r11["intent"] == "cancel_order"
    assert r11["next_state"] == "WELCOME"
    assert r11["action"] == "CANCEL_ORDER"

    # 12. "I want two teas and tell me a joke." -> Process tea order only; DO NOT answer joke.
    r12 = client.post("/api/voice/process", json={"transcript": "I want two teas and tell me a joke.", "current_state": "MENU"}).json()
    assert r12["intent"] in ["select_product", "add_to_cart"]
    assert r12["matched_product"]["name"] == "Tea"
    assert r12["quantity"] == 2
    assert r12["action"] == "ADD_ITEM"
    assert r12["next_state"] == "ASKING_ANYTHING_ELSE"

    # 13. "Is tea healthy?" -> OUT OF SCOPE
    r13 = client.post("/api/voice/process", json={"transcript": "Is tea healthy?", "current_state": "MENU"}).json()
    assert r13["intent"] == "out_of_scope"
    assert "മെനുവിനെക്കുറിച്ചും" in r13["spoken_response"] or "ക്ഷമിക്കണം" in r13["spoken_response"]
    assert r13["action"] == "STAY"

    # 14. "How is the weather outside?" -> OUT OF SCOPE
    r14 = client.post("/api/voice/process", json={"transcript": "How is the weather outside?", "current_state": "MENU"}).json()
    assert r14["intent"] == "out_of_scope"
    assert "മെനുവിനെക്കുറിച്ചും" in r14["spoken_response"] or "ക്ഷമിക്കണം" in r14["spoken_response"]
    assert r14["action"] == "STAY"

    # 15. "How much is pazham pori?" -> IN SCOPE
    r15 = client.post("/api/voice/process", json={"transcript": "How much is pazham pori?", "current_state": "MENU"}).json()
    assert r15["intent"] == "ask_product_price"
    assert "10" in r15["spoken_response"] or "രൂപ" in r15["spoken_response"]
    assert r15["matched_product"]["name"] == "Pazham Pori"

    # Additional Cases
    r16 = client.post("/api/voice/process", json={"transcript": "Who is Narendra Modi?", "current_state": "MENU"}).json()
    assert r16["intent"] == "out_of_scope"

    r17 = client.post("/api/voice/process", json={"transcript": "Write me a Python program.", "current_state": "MENU"}).json()
    assert r17["intent"] == "out_of_scope"

    r18 = client.post("/api/voice/process", json={"transcript": "How do you make tea?", "current_state": "MENU"}).json()
    assert r18["intent"] == "out_of_scope"

    r19 = client.post("/api/voice/process", json={"transcript": "How are you?", "current_state": "MENU"}).json()
    assert r19["intent"] == "out_of_scope"

    r20 = client.post("/api/voice/process", json={"transcript": "What's your favorite movie?", "current_state": "MENU"}).json()
    assert r20["intent"] == "out_of_scope"

    r21 = client.post("/api/voice/process", json={"transcript": "Tell me a story.", "current_state": "MENU"}).json()
    assert r21["intent"] == "out_of_scope"

    r22 = client.post("/api/voice/process", json={"transcript": "Tea venam", "current_state": "MENU"}).json()
    assert r22["intent"] in ["select_product", "add_to_cart"]
    assert r22["matched_product"]["name"] == "Tea"

    r23 = client.post("/api/voice/process", json={"transcript": "Randu tea venam", "current_state": "MENU"}).json()
    assert r23["intent"] in ["select_product", "add_to_cart"]
    assert r23["matched_product"]["name"] == "Tea"
    assert r23["quantity"] == 2
    assert r23["action"] == "ADD_ITEM"

    r24 = client.post("/api/voice/process", json={"transcript": "Enikku pazham pori venam", "current_state": "MENU"}).json()
    assert r24["intent"] in ["select_product", "add_to_cart"]
    assert r24["matched_product"]["name"] == "Pazham Pori"

    r25 = client.post("/api/voice/process", json={"transcript": "Menu onnu kaanikkamo?", "current_state": "MENU"}).json()
    assert r25["intent"] == "ask_menu"
    assert r25["action"] == "SHOW_MENU"

    r26 = client.post("/api/voice/process", json={"transcript": "Venda", "current_state": "ASKING_ANYTHING_ELSE", "cart_items": cart_items}).json()
    assert r26["intent"] == "finish_ordering"
    assert r26["next_state"] == "CART"

def test_order_only_constraint_and_fallbacks():
    """
    Validates that the kiosk acts ONLY as an ordering assistant:
    - Never answers general / unrelated questions
    - Uses exact Malayalam fallback: 'ക്ഷമിക്കണം, എനിക്ക് നിങ്ങളുടെ ഓർഡറുമായി ബന്ധപ്പെട്ട ചോദ്യങ്ങൾക്ക് മാത്രമേ സഹായിക്കാനാകൂ.'
    - Preserves exact ordering state across MENU, ASKING_QUANTITY, ASKING_ANYTHING_ELSE, and CART
    - Preserves normal in-scope queries (e.g. burgers -> unknown item, price of tea -> price)
    - Preserves full normal ordering flow
    """
    prods = client.get("/api/menu/products").json()
    p_map = {p["name"]: p["id"] for p in prods}
    exact_fallback = "ക്ഷമിക്കണം, എനിക്ക് നിങ്ങളുടെ ഓർഡറുമായി ബന്ധപ്പെട്ട ചോദ്യങ്ങൾക്ക് മാത്രമേ സഹായിക്കാനാകൂ."

    # 1. "What burgers do you have?" -> unknown_product / answer normally
    r_burger = client.post("/api/voice/process", json={"transcript": "What burgers do you have?", "current_state": "MENU"}).json()
    assert r_burger["intent"] in ["unknown_product", "unclear"]
    assert r_burger["action"] in ["UNKNOWN_PRODUCT", "STAY"]
    assert "മെനുവിൽ ഇല്ല" in r_burger["spoken_response"]

    # 2. "How much is Tea?" -> answer normally
    r_tea_price = client.post("/api/voice/process", json={"transcript": "How much is Tea?", "current_state": "MENU"}).json()
    assert r_tea_price["intent"] == "ask_product_price"
    assert r_tea_price["matched_product"]["name"] == "Tea"
    assert "10" in r_tea_price["spoken_response"] or "രൂപ" in r_tea_price["spoken_response"]

    # 3. "What is the capital of India?" -> Malayalam fallback
    r_cap = client.post("/api/voice/process", json={"transcript": "What is the capital of India?", "current_state": "MENU"}).json()
    assert r_cap["intent"] == "out_of_scope"
    assert r_cap["spoken_response"] == exact_fallback
    assert r_cap["next_state"] == "MENU"
    assert r_cap["action"] == "STAY"

    # 4. "What is the weather today?" -> Malayalam fallback
    r_weather = client.post("/api/voice/process", json={"transcript": "What is the weather today?", "current_state": "MENU"}).json()
    assert r_weather["intent"] == "out_of_scope"
    assert r_weather["spoken_response"] == exact_fallback
    assert r_weather["next_state"] == "MENU"
    assert r_weather["action"] == "STAY"

    # 5. "Tell me a joke." -> Malayalam fallback
    r_joke = client.post("/api/voice/process", json={"transcript": "Tell me a joke.", "current_state": "MENU"}).json()
    assert r_joke["intent"] == "out_of_scope"
    assert r_joke["spoken_response"] == exact_fallback
    assert r_joke["next_state"] == "MENU"
    assert r_joke["action"] == "STAY"

    # 6. "Who is the Prime Minister of India?" -> Malayalam fallback
    r_pm = client.post("/api/voice/process", json={"transcript": "Who is the Prime Minister of India?", "current_state": "MENU"}).json()
    assert r_pm["intent"] == "out_of_scope"
    assert r_pm["spoken_response"] == exact_fallback
    assert r_pm["next_state"] == "MENU"
    assert r_pm["action"] == "STAY"

    # 6b. "Who won yesterday's cricket match?" -> Malayalam fallback
    r_cricket = client.post("/api/voice/process", json={"transcript": "Who won yesterday's cricket match?", "current_state": "MENU"}).json()
    assert r_cricket["intent"] == "out_of_scope"
    assert r_cricket["spoken_response"] == exact_fallback
    assert r_cricket["next_state"] == "MENU"
    assert r_cricket["action"] == "STAY"

    # 6c. Malayalam general questions -> Malayalam fallback
    r_ml_pm = client.post("/api/voice/process", json={"transcript": "ഇന്ത്യയുടെ പ്രധാനമന്ത്രി ആരാണ്?", "current_state": "MENU"}).json()
    assert r_ml_pm["intent"] == "out_of_scope"
    assert r_ml_pm["spoken_response"] == exact_fallback

    r_ml_joke = client.post("/api/voice/process", json={"transcript": "ഒരു തമാശ പറയൂ", "current_state": "MENU"}).json()
    assert r_ml_joke["intent"] == "out_of_scope"
    assert r_ml_joke["spoken_response"] == exact_fallback

    # 7. Unrelated question during ASKING_QUANTITY state -> fallback + remain in quantity state with product preserved
    pazham_id = p_map["Pazham Pori"]
    r_qty_oos = client.post("/api/voice/process", json={
        "transcript": "Who is the Prime Minister?",
        "current_state": "ASKING_QUANTITY",
        "selected_product_id": pazham_id
    }).json()
    assert r_qty_oos["intent"] == "out_of_scope"
    assert r_qty_oos["spoken_response"] == exact_fallback
    assert r_qty_oos["next_state"] == "ASKING_QUANTITY"
    assert r_qty_oos["matched_product"]["name"] == "Pazham Pori"
    assert r_qty_oos["action"] == "STAY"

    # 8. Unrelated question during ASKING_ANYTHING_ELSE -> fallback + remain in that state (NOT YES or NO)
    cart_example = [{"product_id": pazham_id, "product_name": "Pazham Pori", "quantity": 2, "unit_price": 10.0, "unit": "piece"}]
    r_else_oos = client.post("/api/voice/process", json={
        "transcript": "What's the weather today?",
        "current_state": "ASKING_ANYTHING_ELSE",
        "cart_items": cart_example
    }).json()
    assert r_else_oos["intent"] == "out_of_scope"
    assert r_else_oos["spoken_response"] == exact_fallback
    assert r_else_oos["next_state"] == "ASKING_ANYTHING_ELSE"
    assert r_else_oos["action"] == "STAY"

    # 9. Unrelated question during confirmation / CART -> fallback + do NOT create order
    r_cart_oos = client.post("/api/voice/process", json={
        "transcript": "Tell me a joke.",
        "current_state": "CART",
        "cart_items": cart_example
    }).json()
    assert r_cart_oos["intent"] == "out_of_scope"
    assert r_cart_oos["spoken_response"] == exact_fallback
    assert r_cart_oos["next_state"] == "CART"
    assert r_cart_oos["action"] == "STAY"

    # 10. Normal ordering flow: Pazham Pori -> quantity -> anything else -> cart -> confirmation -> bill
    # Step 1: Select Pazham Pori
    s1 = client.post("/api/voice/process", json={"transcript": "പഴംപൊരി വേണം", "current_state": "MENU"}).json()
    assert s1["intent"] == "select_product"
    assert s1["matched_product"]["name"] == "Pazham Pori"
    assert s1["next_state"] == "ASKING_QUANTITY"

    # Step 2: Set quantity
    s2 = client.post("/api/voice/process", json={
        "transcript": "രണ്ട്",
        "current_state": "ASKING_QUANTITY",
        "selected_product_id": pazham_id
    }).json()
    assert s2["intent"] == "set_quantity"
    assert s2["quantity"] == 2
    assert s2["next_state"] == "ASKING_ANYTHING_ELSE"

    # Step 3: Finish ordering -> CART
    s3 = client.post("/api/voice/process", json={
        "transcript": "വേണ്ട",
        "current_state": "ASKING_ANYTHING_ELSE",
        "cart_items": cart_example
    }).json()
    assert s3["intent"] == "finish_ordering"
    assert s3["next_state"] == "CART"
    assert s3["action"] == "PROCEED_CART"

    # Step 4: Confirm order -> BILL
    s4 = client.post("/api/voice/process", json={
        "transcript": "ശരി",
        "current_state": "CART",
        "cart_items": cart_example
    }).json()
    assert s4["intent"] == "confirm_order"
    assert s4["next_state"] == "BILL"
    assert s4["action"] == "CONFIRM_ORDER"




