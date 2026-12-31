import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.voice.gemini_nlu import gemini_nlu

client = TestClient(app)

OUT_OF_SCOPE_SPOKEN_RESPONSE = "ക്ഷമിക്കണം, എനിക്ക് നിങ്ങളുടെ ഓർഡറുമായി ബന്ധപ്പെട്ട ചോദ്യങ്ങൾക്ക് മാത്രമേ സഹായിക്കാനാകൂ."

# ==============================================================================
# 1. COFFEE QUANTITY REGRESSION TESTS
# ==============================================================================

COFFEE_QUANTITY_CASES = [
    ("enikk 3 kaappi venam", 3),
    ("enikk 4 kaappi venam", 4),
    ("enikku 2 kaappi venam", 2),
    ("3 kaapi venam", 3),
    ("4 kaapi venam", 4),
    ("moonnu kaappi venam", 3),
    ("naalu kaappi venam", 4),
    ("enikk randu kaappi venam", 2),
    ("enikk naalu kaappi venam", 4),
    ("enikk oru kaappi venam", 1),
    ("enikku 3 coffee venam", 3),
    ("3 coffee venam", 3),
    ("enikk 3 coffee", 3),
    ("enikku moonnu kaappi venam", 3),
    ("enikk naalu kaapi venam", 4),
    ("enikk 4 coffee venam", 4),
]

@pytest.mark.parametrize("phrase,expected_qty", COFFEE_QUANTITY_CASES)
def test_coffee_quantity_local_nlu(phrase, expected_qty):
    res = gemini_nlu._local_malayalam_parse(phrase, current_state="MENU", selected_product_name=None)
    assert res.intent in ["select_product", "add_to_cart"], f"Failed for {phrase}, got intent: {res.intent}"
    assert res.matched_product_name == "Coffee", f"Failed for {phrase}, got product: {res.matched_product_name}"
    assert res.quantity == expected_qty, f"Failed for {phrase}, got quantity: {res.quantity} (expected {expected_qty})"


@pytest.mark.parametrize("phrase,expected_qty", COFFEE_QUANTITY_CASES)
def test_coffee_quantity_api_endpoint(phrase, expected_qty):
    response = client.post("/api/voice/process", json={
        "transcript": phrase,
        "current_state": "MENU",
        "cart_items": [],
        "language_code": "en"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["intent"] in ["select_product", "add_to_cart"], f"API intent wrong for '{phrase}': {data['intent']}"
    assert data["matched_product"]["name"] == "Coffee", f"API product wrong for '{phrase}': {data['matched_product']}"
    assert data["quantity"] == expected_qty, f"API quantity wrong for '{phrase}': {data['quantity']}"
    assert data["action"] == "ADD_ITEM", f"API action wrong for '{phrase}': {data['action']}"
    assert data["next_state"] == "ASKING_ANYTHING_ELSE", f"API next_state wrong for '{phrase}': {data['next_state']}"


# ==============================================================================
# 2. OUT-OF-SCOPE ENGLISH REGRESSION TESTS
# ==============================================================================

OUT_OF_SCOPE_CASES = [
    "What is the capital of India?",
    "What is the capital of India",
    "What is the weather today?",
    "What's the weather today?",
    "Tell me a joke",
    "Can you tell me a joke?",
    "Who is the Prime Minister of India?",
    "Who is the president of India?",
    "What time is it?",
    "Tell me a story",
    "Who won the match?",
    "How old are you?",
    "Explain Python",
    "What is artificial intelligence?",
    "Can you help me with my homework?",
]

@pytest.mark.parametrize("phrase", OUT_OF_SCOPE_CASES)
def test_out_of_scope_local_nlu(phrase):
    res = gemini_nlu._local_malayalam_parse(phrase, current_state="MENU", selected_product_name=None)
    assert res.intent == "out_of_scope", f"Failed for '{phrase}', got intent: {res.intent}"


@pytest.mark.parametrize("phrase", OUT_OF_SCOPE_CASES)
def test_out_of_scope_api_endpoint(phrase):
    response = client.post("/api/voice/process", json={
        "transcript": phrase,
        "current_state": "MENU",
        "cart_items": [],
        "language_code": "en"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["intent"] == "out_of_scope", f"API intent wrong for '{phrase}': {data['intent']}"
    assert data["action"] == "STAY", f"API action wrong for '{phrase}': {data['action']}"
    assert data["spoken_response"] == OUT_OF_SCOPE_SPOKEN_RESPONSE, f"Spoken response wrong for '{phrase}': {data['spoken_response']}"
    assert data["spoken_response"] != "എനിക്ക് അത് മനസ്സിലായില്ല", f"Returned unclear response for '{phrase}'"


# ==============================================================================
# 3. VALID RESTAURANT IN-SCOPE REGRESSION TESTS
# ==============================================================================

def test_valid_restaurant_inquiries():
    # 1. "How much is Coffee?"
    r1 = client.post("/api/voice/process", json={
        "transcript": "How much is Coffee?",
        "current_state": "MENU",
        "cart_items": [],
        "language_code": "en"
    }).json()
    assert r1["intent"] == "ask_product_price"
    assert r1["matched_product"]["name"] == "Coffee"
    assert r1["action"] == "STAY"

    # 2. "What is the price of Coffee?"
    r2 = client.post("/api/voice/process", json={
        "transcript": "What is the price of Coffee?",
        "current_state": "MENU",
        "cart_items": [],
        "language_code": "en"
    }).json()
    assert r2["intent"] == "ask_product_price"
    assert r2["matched_product"]["name"] == "Coffee"

    # 3. "How much is Tea?"
    r3 = client.post("/api/voice/process", json={
        "transcript": "How much is Tea?",
        "current_state": "MENU",
        "cart_items": [],
        "language_code": "en"
    }).json()
    assert r3["intent"] == "ask_product_price"
    assert r3["matched_product"]["name"] == "Tea"

    # 4. "What snacks do you have?"
    r4 = client.post("/api/voice/process", json={
        "transcript": "What snacks do you have?",
        "current_state": "MENU",
        "cart_items": [],
        "language_code": "en"
    }).json()
    assert r4["intent"] == "ask_menu"
    assert r4["action"] == "SHOW_MENU"

    # 5. "What beverages do you have?"
    r5 = client.post("/api/voice/process", json={
        "transcript": "What beverages do you have?",
        "current_state": "MENU",
        "cart_items": [],
        "language_code": "en"
    }).json()
    assert r5["intent"] == "ask_menu"
    assert r5["action"] == "SHOW_MENU"

    # 6. "What did I order?"
    r6 = client.post("/api/voice/process", json={
        "transcript": "What did I order?",
        "current_state": "MENU",
        "cart_items": [{"product_id": 8, "product_name": "Tea", "quantity": 2, "unit_price": 10.0, "unit": "cup"}],
        "language_code": "en"
    }).json()
    assert r6["intent"] == "view_cart"
    assert r6["action"] == "STAY"
    assert "ചായ" in r6["spoken_response"]

    # 7. "What's in my cart?"
    r7 = client.post("/api/voice/process", json={
        "transcript": "What's in my cart?",
        "current_state": "MENU",
        "cart_items": [{"product_id": 9, "product_name": "Coffee", "quantity": 1, "unit_price": 10.0, "unit": "cup"}],
        "language_code": "en"
    }).json()
    assert r7["intent"] == "view_cart"
    assert r7["action"] == "STAY"
    assert "കാപ്പി" in r7["spoken_response"]

    # 8. "Can I get three coffees?"
    r8 = client.post("/api/voice/process", json={
        "transcript": "Can I get three coffees?",
        "current_state": "MENU",
        "cart_items": [],
        "language_code": "en"
    }).json()
    assert r8["intent"] in ["select_product", "add_to_cart"]
    assert r8["matched_product"]["name"] == "Coffee"
    assert r8["quantity"] == 3
    assert r8["action"] == "ADD_ITEM"

    # 9. "I want four coffees."
    r9 = client.post("/api/voice/process", json={
        "transcript": "I want four coffees.",
        "current_state": "MENU",
        "cart_items": [],
        "language_code": "en"
    }).json()
    assert r9["intent"] in ["select_product", "add_to_cart"]
    assert r9["matched_product"]["name"] == "Coffee"
    assert r9["quantity"] == 4
    assert r9["action"] == "ADD_ITEM"

    # 10. "Do you have Coffee?"
    r10 = client.post("/api/voice/process", json={
        "transcript": "Do you have Coffee?",
        "current_state": "MENU",
        "cart_items": [],
        "language_code": "en"
    }).json()
    assert r10["intent"] == "ask_product_availability"
    assert r10["matched_product"]["name"] == "Coffee"

    # 11. "Is Coffee available?"
    r11 = client.post("/api/voice/process", json={
        "transcript": "Is Coffee available?",
        "current_state": "MENU",
        "cart_items": [],
        "language_code": "en"
    }).json()
    assert r11["intent"] == "ask_product_availability"
    assert r11["matched_product"]["name"] == "Coffee"
