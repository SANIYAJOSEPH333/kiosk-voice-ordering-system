import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database.database import SessionLocal
from backend.models.models import Product
from backend.schemas.schemas import VoiceProcessIn, VoiceCartItem
from backend.voice.state_machine import process_voice_state
from backend.voice import gemini_nlu

client = TestClient(app)

@pytest.fixture
def db_session():
    db = SessionLocal()
    yield db
    db.close()

def get_db_product(db, name_alias):
    return gemini_nlu.match_product(name_alias, db)

# Scenario 1: Initial Greeting / Start Order
def test_scenario_1_start_greeting(db_session):
    req = VoiceProcessIn(
        transcript="നമസ്കാരം",
        current_state="WELCOME",
        cart_items=[]
    )
    res = process_voice_state(req, db_session)
    assert res.intent in ["greeting", "start_order"]
    assert res.next_state == "MENU"
    assert "സ്വാഗതം" in res.spoken_response or "നമസ്കാരം" in res.spoken_response

# Scenario 2: Direct Single Item with Quantity
def test_scenario_2_item_with_quantity(db_session):
    req = VoiceProcessIn(
        transcript="രണ്ട് ചായ തരൂ",
        current_state="MENU",
        cart_items=[]
    )
    res = process_voice_state(req, db_session)
    assert res.action == "ADD_ITEM"
    assert res.matched_product is not None
    assert "tea" in res.matched_product.name.lower() or "ചായ" in res.matched_product.name.lower()
    assert res.quantity == 2
    assert res.next_state == "ASKING_ANYTHING_ELSE"
    assert "വേറെ എന്തെങ്കിലും വേണോ?" in res.spoken_response

# Scenario 3: Item Without Quantity
def test_scenario_3_item_without_quantity(db_session):
    req = VoiceProcessIn(
        transcript="പഴംപൊരി വേണം",
        current_state="MENU",
        cart_items=[]
    )
    res = process_voice_state(req, db_session)
    assert res.action == "SELECT_PRODUCT"
    assert res.matched_product is not None
    assert "pazham pori" in res.matched_product.name.lower() or "പഴംപൊരി" in res.matched_product.name.lower()
    assert res.next_state == "ASKING_QUANTITY"
    assert "എത്ര" in res.spoken_response

# Scenario 4: Answering Quantity
def test_scenario_4_answering_quantity(db_session):
    prod = get_db_product(db_session, "Pazham Pori")
    assert prod is not None
    req = VoiceProcessIn(
        transcript="രണ്ടെണ്ണം",
        current_state="ASKING_QUANTITY",
        selected_product_id=prod.id,
        cart_items=[]
    )
    res = process_voice_state(req, db_session)
    assert res.action == "ADD_ITEM"
    assert res.quantity == 2
    assert res.next_state == "ASKING_ANYTHING_ELSE"
    assert "വേറെ എന്തെങ്കിലും വേണോ?" in res.spoken_response

# Scenario 5: Saying "അതെ" to "വേറെ എന്തെങ്കിലും വേണോ?" (Silent return to Menu)
def test_scenario_5_yes_to_anything_else(db_session):
    req = VoiceProcessIn(
        transcript="അതെ",
        current_state="ASKING_ANYTHING_ELSE",
        cart_items=[VoiceCartItem(product_id=1, product_name="Tea", quantity=2, unit_price=10, unit="cup")]
    )
    res = process_voice_state(req, db_session)
    assert res.action == "SHOW_MENU"
    assert res.next_state == "MENU"
    # Must remain silent per rules
    assert res.spoken_response == ""

# Scenario 6: Adding Additional Item from Menu
def test_scenario_6_add_additional_item(db_session):
    cart = [VoiceCartItem(product_id=1, product_name="Tea", quantity=2, unit_price=10, unit="cup")]
    req = VoiceProcessIn(
        transcript="ഒരു കാപ്പി കൂടി തരൂ",
        current_state="MENU",
        cart_items=cart
    )
    res = process_voice_state(req, db_session)
    assert res.action == "ADD_ITEM"
    assert res.matched_product is not None
    assert "coffee" in res.matched_product.name.lower() or "കാപ്പി" in res.matched_product.name.lower()
    assert res.quantity == 1
    assert res.next_state == "ASKING_ANYTHING_ELSE"
    assert "വേറെ എന്തെങ്കിലും വേണോ?" in res.spoken_response

# Scenario 7: Multi-Item in Single Turn
def test_scenario_7_multi_item_order(db_session):
    req = VoiceProcessIn(
        transcript="രണ്ട് ചായയും ഒരു ഉള്ളിവടയും തരൂ",
        current_state="MENU",
        cart_items=[]
    )
    res = process_voice_state(req, db_session)
    assert res.action == "ADD_ITEM"
    assert res.matched_items is not None and len(res.matched_items) >= 2
    names = [item.product.name.lower() for item in res.matched_items]
    assert any("tea" in n or "ചായ" in n for n in names)
    assert any("ulli" in n or "ഉള്ളി" in n for n in names)
    assert res.next_state == "ASKING_ANYTHING_ELSE"

# Scenario 8: Saying "ഇല്ല" to "വേറെ എന്തെങ്കിലും വേണോ?" (Proceed to Cart)
def test_scenario_8_no_to_anything_else(db_session):
    cart = [VoiceCartItem(product_id=1, product_name="Tea", quantity=2, unit_price=10, unit="cup")]
    req = VoiceProcessIn(
        transcript="ഇല്ല, കാർട്ട് കാണിക്കൂ",
        current_state="ASKING_ANYTHING_ELSE",
        cart_items=cart
    )
    res = process_voice_state(req, db_session)
    assert res.action == "PROCEED_CART"
    assert res.next_state == "CART"
    assert "കാർട്ട്" in res.spoken_response or "രൂപ" in res.spoken_response

# Scenario 9: Partial Removal in Malayalam
def test_scenario_9_partial_removal_malayalam(db_session):
    prod = get_db_product(db_session, "Uzhunnu Vada") or get_db_product(db_session, "Medhu Vada")
    assert prod is not None
    cart = [VoiceCartItem(product_id=prod.id, product_name=prod.name, quantity=4, unit_price=10, unit="piece")]
    req = VoiceProcessIn(
        transcript="നാല് ഉഴുന്നുവടയിൽ നിന്ന് രണ്ട് എണ്ണം ഒഴിവാക്കൂ",
        current_state="CART",
        cart_items=cart
    )
    res = process_voice_state(req, db_session)
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.quantity == 2
    assert "2" in res.spoken_response or "രണ്ട്" in res.spoken_response

# Scenario 10: Full Item Removal
def test_scenario_10_full_item_removal(db_session):
    prod = get_db_product(db_session, "Tea")
    assert prod is not None
    cart = [VoiceCartItem(product_id=prod.id, product_name=prod.name, quantity=2, unit_price=10, unit="cup")]
    req = VoiceProcessIn(
        transcript="ചായ കാർട്ടിൽ നിന്ന് മാറ്റൂ",
        current_state="CART",
        cart_items=cart
    )
    res = process_voice_state(req, db_session)
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.quantity is None
    assert "മാറ്റി" in res.spoken_response

# Scenario 11: Attempting to Remove Greater Quantity Than Cart
def test_scenario_11_remove_greater_quantity(db_session):
    prod = get_db_product(db_session, "Tea")
    assert prod is not None
    cart = [VoiceCartItem(product_id=prod.id, product_name=prod.name, quantity=2, unit_price=10, unit="cup")]
    req = VoiceProcessIn(
        transcript="അഞ്ച് ചായ മാറ്റൂ",
        current_state="CART",
        cart_items=cart
    )
    res = process_voice_state(req, db_session)
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert "2" in res.spoken_response or "മാത്രമേ" in res.spoken_response

# Scenario 12: Unknown / Unavailable Item
def test_scenario_12_unknown_product(db_session):
    req = VoiceProcessIn(
        transcript="ബിരിയാണി വേണം",
        current_state="MENU",
        cart_items=[]
    )
    res = process_voice_state(req, db_session)
    assert res.intent == "unknown_product"
    assert res.action == "UNKNOWN_PRODUCT"
    assert "ലഭ്യമല്ല" in res.spoken_response or "മെനുവിൽ ഇല്ല" in res.spoken_response

# Scenario 13: Asking for Cart Directly
def test_scenario_13_view_cart_directly(db_session):
    cart = [VoiceCartItem(product_id=1, product_name="Tea", quantity=1, unit_price=10, unit="cup")]
    req = VoiceProcessIn(
        transcript="കാർട്ട് കാണിക്കൂ",
        current_state="MENU",
        cart_items=cart
    )
    res = process_voice_state(req, db_session)
    assert res.action == "PROCEED_CART"
    assert res.next_state == "CART"

# Scenario 14: Confirming Order in Cart
def test_scenario_14_confirm_order(db_session):
    cart = [VoiceCartItem(product_id=1, product_name="Tea", quantity=2, unit_price=10, unit="cup")]
    req = VoiceProcessIn(
        transcript="ശരി, ഓർഡർ ചെയ്യുക",
        current_state="CART",
        cart_items=cart
    )
    res = process_voice_state(req, db_session)
    assert res.action == "CONFIRM_ORDER"
    assert res.next_state == "BILL"

# Scenario 15: Order Cancellation
def test_scenario_15_cancel_order(db_session):
    cart = [VoiceCartItem(product_id=1, product_name="Tea", quantity=2, unit_price=10, unit="cup")]
    req = VoiceProcessIn(
        transcript="ഓർഡർ റദ്ദാക്കുക",
        current_state="CART",
        cart_items=cart
    )
    res = process_voice_state(req, db_session)
    assert res.intent == "cancel_order"
    assert res.action == "CANCEL_ORDER"
    assert res.next_state == "WELCOME"
    assert "റദ്ദാക്കി" in res.spoken_response
