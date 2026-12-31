"""
Regression tests specifically for the 3 NLU / Product Recognition issues:
1. Coffee quantities (e.g., "3 kaappi venam" -> Coffee x 3)
2. Egg Bajji recognition & quantities (e.g., "enikk 3 mutta bajji venam" -> Egg Bajji x 3)
3. Removal priority / Paal Kappa removal (e.g., "paal kappayum meen curryyum maatanam" -> remove_from_cart, NOT add_to_cart)
"""

import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.voice.gemini_nlu import gemini_nlu

client = TestClient(app)

# ========================================================
# PROBLEM 1: COFFEE QUANTITY RECOGNITION
# ========================================================
COFFEE_CASES = [
    ("3 kaappi venam", 3),
    ("3 kaapi venam", 3),
    ("3 kappi venam", 3),
    ("3 coffee venam", 3),
    ("enikk 3 kaappi venam", 3),
    ("enikku 3 kaappi venam", 3),
    ("enikk 3 kaapi venam", 3),
    ("enikku 3 coffee venam", 3),
    ("oru kaappi venam", 1),
    ("randu kaappi venam", 2),
    ("moonnu kaappi venam", 3),
    ("naalu kaappi venam", 4),
    ("anchu kaappi venam", 5),
]

@pytest.mark.parametrize("phrase,expected_qty", COFFEE_CASES)
def test_coffee_local_nlu(phrase, expected_qty):
    res = gemini_nlu._local_malayalam_parse(phrase, current_state="MENU")
    assert res.intent in ["select_product", "add_to_cart"], f"Failed for '{phrase}', got intent: {res.intent}"
    assert res.matched_product_name == "Coffee", f"Failed for '{phrase}', got product: {res.matched_product_name}"
    assert res.quantity == expected_qty, f"Failed for '{phrase}', got quantity: {res.quantity} (expected {expected_qty})"

@pytest.mark.parametrize("phrase,expected_qty", COFFEE_CASES)
def test_coffee_api_process(phrase, expected_qty):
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


# ========================================================
# PROBLEM 2: EGG BAJJI ALIASES & QUANTITIES
# ========================================================
EGG_BAJJI_QTY_CASES = [
    ("enikk 3 mutta bajji venam", 3),
    ("enikku 4 mutta bajji venam", 4),
    ("3 mutta bajji venam", 3),
    ("4 mutta bajji venam", 4),
    ("moonnu mutta bajji venam", 3),
    ("naalu mutta bajji venam", 4),
    ("randu mutta bajji venam", 2),
    ("oru mutta bajji venam", 1),
    ("enikk 3 egg bajji venam", 3),
]

@pytest.mark.parametrize("phrase,expected_qty", EGG_BAJJI_QTY_CASES)
def test_egg_bajji_quantities(phrase, expected_qty):
    res = gemini_nlu._local_malayalam_parse(phrase, current_state="MENU")
    assert res.intent in ["select_product", "add_to_cart"], f"Failed for '{phrase}', got intent: {res.intent}"
    assert res.matched_product_name == "Egg Bajji", f"Failed for '{phrase}', got product: {res.matched_product_name}"
    assert res.quantity == expected_qty, f"Failed for '{phrase}', got quantity: {res.quantity} (expected {expected_qty})"

    # Test API
    response = client.post("/api/voice/process", json={
        "transcript": phrase,
        "current_state": "MENU",
        "cart_items": [],
        "language_code": "en"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["matched_product"]["name"] == "Egg Bajji"
    assert data["quantity"] == expected_qty
    assert data["action"] == "ADD_ITEM"

EGG_BAJJI_SELECTION_CASES = [
    "enikk mutta bajji venam",
    "enikk egg bajji venam",
    "മുട്ട ബജി",
    "മുട്ട ബജ്ജി",
    "മുട്ട ഭജി",
]

@pytest.mark.parametrize("phrase", EGG_BAJJI_SELECTION_CASES)
def test_egg_bajji_aliases_selection(phrase):
    res = gemini_nlu._local_malayalam_parse(phrase, current_state="MENU")
    assert res.intent in ["select_product", "add_to_cart"], f"Failed for '{phrase}', got intent: {res.intent}"
    assert res.matched_product_name == "Egg Bajji", f"Failed for '{phrase}', got product: {res.matched_product_name}"

    # Test API (single item without explicit qty -> asks quantity)
    response = client.post("/api/voice/process", json={
        "transcript": phrase,
        "current_state": "MENU",
        "cart_items": [],
        "language_code": "en"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["matched_product"]["name"] == "Egg Bajji"
    assert data["action"] == "SELECT_PRODUCT"
    assert data["next_state"] == "ASKING_QUANTITY"


# ========================================================
# PROBLEM 3: REMOVAL PRIORITY & PAAL KAPPA REMOVAL
# ========================================================
REMOVAL_CASES = [
    ("paal kappayum meen curryyum maatanam", "Paal Kappa & Fish Curry", None),
    ("paal kappa maatanam", "Paal Kappa & Fish Curry", None),
    ("coffee maatanam", "Coffee", None),
    ("kaappi maatanam", "Coffee", None),
    ("tea maatanam", "Tea", None),
    ("3 kaappi maatanam", "Coffee", 3),
    ("3 tea maatanam", "Tea", 3),
    ("3 mutta bajji maatanam", "Egg Bajji", 3),
    ("paal kappayum fish curry maattanam", "Paal Kappa & Fish Curry", None),
    ("ozhivakkanam paal kappa", "Paal Kappa & Fish Curry", None),
]

@pytest.mark.parametrize("phrase,expected_product,expected_qty", REMOVAL_CASES)
def test_removal_local_nlu(phrase, expected_product, expected_qty):
    for state in ["IDLE", "MENU", "ASKING_ANYTHING_ELSE", "CART"]:
        res = gemini_nlu._local_malayalam_parse(phrase, current_state=state)
        assert res.intent == "remove_from_cart", f"Expected 'remove_from_cart' but got '{res.intent}' for '{phrase}' in state '{state}'"
        assert res.matched_product_name == expected_product, f"Expected '{expected_product}' but got '{res.matched_product_name}' for '{phrase}'"
        assert res.quantity == expected_qty, f"Expected quantity {expected_qty} but got {res.quantity} for '{phrase}'"
        assert res.intent not in ["select_product", "add_to_cart"], f"CRITICAL: Removal phrase '{phrase}' was interpreted as ADD intent"

@pytest.mark.parametrize("phrase,expected_product,expected_qty", REMOVAL_CASES)
def test_removal_api_process(phrase, expected_product, expected_qty):
    # Simulate cart with items present
    cart_items = [
        {"product_id": 10, "product_name": "Paal Kappa & Fish Curry", "quantity": 4, "unit_price": 140.0, "unit": "plate"},
        {"product_id": 9, "product_name": "Coffee", "quantity": 4, "unit_price": 20.0, "unit": "cup"},
        {"product_id": 8, "product_name": "Tea", "quantity": 4, "unit_price": 15.0, "unit": "cup"},
        {"product_id": 6, "product_name": "Egg Bajji", "quantity": 4, "unit_price": 15.0, "unit": "piece"},
    ]
    response = client.post("/api/voice/process", json={
        "transcript": phrase,
        "current_state": "ASKING_ANYTHING_ELSE",
        "cart_items": cart_items,
        "language_code": "en"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["intent"] == "remove_from_cart", f"API intent wrong for '{phrase}': {data['intent']}"
    assert data["action"] == "REMOVE_ITEM", f"API action wrong for '{phrase}': {data['action']} (must not be ADD_ITEM)"
    assert data["matched_product"]["name"] == expected_product, f"API product wrong for '{phrase}': {data['matched_product']}"
