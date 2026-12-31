import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database.database import SessionLocal
from backend.models.models import Product
from backend.schemas.schemas import VoiceProcessIn, VoiceCartItem
from backend.voice.state_machine import process_voice_state
from backend.voice.gemini_nlu import match_canonical_product

client = TestClient(app)

@pytest.fixture
def db_session():
    db = SessionLocal()
    yield db
    db.close()

def test_remove_three_teas(db_session):
    """Test 1: Cart: Tea x 4 -> 'Remove 3 teas.' -> Quantity 3 removed (remaining 1)"""
    cart = [VoiceCartItem(product_id=1, product_name="Tea", quantity=4, unit_price=10, unit="cup")]
    req = VoiceProcessIn(transcript="3 ചായ മാറ്റൂ", current_state="ASKING_ANYTHING_ELSE", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Tea"
    assert res.quantity == 3
    assert "മാറ്റി" in res.spoken_response or "3" in res.spoken_response

def test_remove_one_tea(db_session):
    """Test 2: Cart: Tea x 4 -> 'Remove one tea.' -> Quantity 1 removed (remaining 3)"""
    cart = [VoiceCartItem(product_id=1, product_name="Tea", quantity=4, unit_price=10, unit="cup")]
    req = VoiceProcessIn(transcript="ഒരു ചായ മാറ്റൂ", current_state="ASKING_ANYTHING_ELSE", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Tea"
    assert res.quantity == 1
    assert "മാറ്റി" in res.spoken_response or "1" in res.spoken_response

def test_remove_tea_full(db_session):
    """Test 3: Cart: Tea x 4 -> 'Remove tea.' -> Full removal (quantity=None)"""
    cart = [VoiceCartItem(product_id=1, product_name="Tea", quantity=4, unit_price=10, unit="cup")]
    req = VoiceProcessIn(transcript="ചായ മാറ്റൂ", current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Tea"
    assert res.quantity is None
    assert "മാറ്റി" in res.spoken_response

def test_remove_equal_quantity(db_session):
    """Test 4: Cart: Tea x 3 -> 'Remove three teas.' -> Full removal"""
    cart = [VoiceCartItem(product_id=1, product_name="Tea", quantity=3, unit_price=10, unit="cup")]
    req = VoiceProcessIn(transcript="മൂന്ന് ചായ മാറ്റൂ", current_state="ASKING_ANYTHING_ELSE", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Tea"
    assert res.quantity is None
    assert "മാറ്റി" in res.spoken_response

def test_remove_greater_quantity(db_session):
    """Test 5: Cart: Tea x 2 -> 'Remove five teas.' -> Remove available 2 teas, no negative quantity"""
    cart = [VoiceCartItem(product_id=1, product_name="Tea", quantity=2, unit_price=10, unit="cup")]
    req = VoiceProcessIn(transcript="അഞ്ച് ചായ മാറ്റൂ", current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Tea"
    assert res.quantity is None
    assert "2" in res.spoken_response or "മാത്രമേ" in res.spoken_response

def test_remove_with_multi_item_cart(db_session):
    """Test 6: Cart: Tea x 4, Coffee x 2 -> 'Remove 2 teas.' -> Tea x 2 removed"""
    cart = [
        VoiceCartItem(product_id=1, product_name="Tea", quantity=4, unit_price=10, unit="cup"),
        VoiceCartItem(product_id=2, product_name="Coffee", quantity=2, unit_price=15, unit="cup")
    ]
    req = VoiceProcessIn(transcript="രണ്ട് ചായ മാറ്റൂ", current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Tea"
    assert res.quantity == 2

def test_contextual_removal(db_session):
    """Test 7: Cart: Tea x 4 -> 'Remove three.' -> Contextual resolution to Tea x 1"""
    cart = [VoiceCartItem(product_id=1, product_name="Tea", quantity=4, unit_price=10, unit="cup")]
    req = VoiceProcessIn(transcript="മൂന്നെണ്ണം മാറ്റൂ", current_state="ASKING_ANYTHING_ELSE", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Tea"
    assert res.quantity == 3
    assert "മാറ്റി" in res.spoken_response or "3" in res.spoken_response

def test_additional_removal_phrasings(db_session):
    """Test 8-11: Various conversational removal phrasings"""
    cart = [VoiceCartItem(product_id=1, product_name="Tea", quantity=4, unit_price=10, unit="cup")]
    
    # "രണ്ട് ചായ ഒഴിവാക്കൂ"
    r1 = process_voice_state(VoiceProcessIn(transcript="രണ്ട് ചായ ഒഴിവാക്കൂ", current_state="ASKING_ANYTHING_ELSE", cart_items=cart), db_session)
    assert r1.action == "REMOVE_ITEM" and r1.quantity == 2
    
    # "മൂന്ന് ചായ വേണ്ട"
    r2 = process_voice_state(VoiceProcessIn(transcript="മൂന്ന് ചായ വേണ്ട", current_state="ASKING_ANYTHING_ELSE", cart_items=cart), db_session)
    assert r2.action == "REMOVE_ITEM" and r2.quantity == 3
    
    # "3 ചായ മാറ്റിക്കളയൂ"
    r3 = process_voice_state(VoiceProcessIn(transcript="3 ചായ മാറ്റിക്കളയൂ", current_state="ASKING_ANYTHING_ELSE", cart_items=cart), db_session)
    assert r3.action == "REMOVE_ITEM" and r3.quantity == 3
    
    # "ഒരു ചായ മാറ്റൂ"
    r4 = process_voice_state(VoiceProcessIn(transcript="ഒരു ചായ മാറ്റൂ", current_state="ASKING_ANYTHING_ELSE", cart_items=cart), db_session)
    assert r4.action == "REMOVE_ITEM" and r4.quantity == 1

# ==================== EGG BAJJI REGRESSION TESTS ====================

def test_egg_bajji_remove_three_digits(db_session):
    """Egg Bajji x 5 + '3 മുട്ടബജ്ജി മാറ്റൂ' -> x2"""
    cart = [VoiceCartItem(product_id=6, product_name="Egg Bajji", quantity=5, unit_price=15, unit="piece")]
    req = VoiceProcessIn(transcript="3 മുട്ടബജ്ജി മാറ്റൂ", current_state="ASKING_ANYTHING_ELSE", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Egg Bajji"
    assert res.quantity == 3

def test_egg_bajji_remove_three_words(db_session):
    """Egg Bajji x 5 + 'മൂന്ന് മുട്ടബജ്ജി മാറ്റൂ' -> x2"""
    cart = [VoiceCartItem(product_id=6, product_name="Egg Bajji", quantity=5, unit_price=15, unit="piece")]
    req = VoiceProcessIn(transcript="മൂന്ന് മുട്ടബജ്ജി മാറ്റൂ", current_state="ASKING_ANYTHING_ELSE", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Egg Bajji"
    assert res.quantity == 3

def test_egg_bajji_remove_equal_quantity(db_session):
    """Egg Bajji x 3 + '3 മുട്ടബജ്ജി മാറ്റൂ' -> removed completely"""
    cart = [VoiceCartItem(product_id=6, product_name="Egg Bajji", quantity=3, unit_price=15, unit="piece")]
    req = VoiceProcessIn(transcript="3 മുട്ടബജ്ജി മാറ്റൂ", current_state="ASKING_ANYTHING_ELSE", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Egg Bajji"
    assert res.quantity is None
    assert "മാറ്റി" in res.spoken_response

def test_egg_bajji_remove_full_item(db_session):
    """Egg Bajji x 5 + 'മുട്ടബജ്ജി മാറ്റൂ' -> removed completely"""
    cart = [VoiceCartItem(product_id=6, product_name="Egg Bajji", quantity=5, unit_price=15, unit="piece")]
    req = VoiceProcessIn(transcript="മുട്ടബജ്ജി മാറ്റൂ", current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Egg Bajji"
    assert res.quantity is None
    assert "മാറ്റി" in res.spoken_response

def test_egg_bajji_remove_greater_quantity(db_session):
    """Egg Bajji x 2 + '3 മുട്ടബജ്ജി മാറ്റൂ' -> remove available 2, no negative quantity"""
    cart = [VoiceCartItem(product_id=6, product_name="Egg Bajji", quantity=2, unit_price=15, unit="piece")]
    req = VoiceProcessIn(transcript="3 മുട്ടബജ്ജി മാറ്റൂ", current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Egg Bajji"
    assert res.quantity is None
    assert "2" in res.spoken_response or "മാത്രമേ" in res.spoken_response

def test_egg_bajji_add_three(db_session):
    """Egg Bajji x 5 + '3 മുട്ടബജ്ജി കൂടി' -> add_item with qty 3"""
    cart = [VoiceCartItem(product_id=6, product_name="Egg Bajji", quantity=5, unit_price=15, unit="piece")]
    req = VoiceProcessIn(transcript="3 മുട്ടബജ്ജി കൂടി", current_state="ASKING_ANYTHING_ELSE", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent in ["add_to_cart", "select_product"]
    assert res.action == "ADD_ITEM"
    assert res.matched_product.name == "Egg Bajji"
    assert res.quantity == 3
    assert "മുട്ടബജ്ജി" in res.spoken_response

# ==================== PAZHAM PORI REGRESSION TESTS ====================

def test_pazham_pori_remove_three_digits(db_session):
    """Pazham Pori x 5 + '3 പഴംപൊരി മാറ്റൂ' -> x2"""
    cart = [VoiceCartItem(product_id=1, product_name="Pazham Pori", quantity=5, unit_price=10, unit="piece")]
    req = VoiceProcessIn(transcript="3 പഴംപൊരി മാറ്റൂ", current_state="ASKING_ANYTHING_ELSE", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Pazham Pori"
    assert res.quantity == 3

def test_pazham_pori_remove_three_words(db_session):
    """Pazham Pori x 5 + 'മൂന്ന് പഴംപൊരി മാറ്റൂ' -> x2"""
    cart = [VoiceCartItem(product_id=1, product_name="Pazham Pori", quantity=5, unit_price=10, unit="piece")]
    req = VoiceProcessIn(transcript="മൂന്ന് പഴംപൊരി മാറ്റൂ", current_state="ASKING_ANYTHING_ELSE", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Pazham Pori"
    assert res.quantity == 3

def test_pazham_pori_remove_equal_quantity(db_session):
    """Pazham Pori x 3 + '3 പഴംപൊരി മാറ്റൂ' -> removed completely"""
    cart = [VoiceCartItem(product_id=1, product_name="Pazham Pori", quantity=3, unit_price=10, unit="piece")]
    req = VoiceProcessIn(transcript="3 പഴംപൊരി മാറ്റൂ", current_state="ASKING_ANYTHING_ELSE", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Pazham Pori"
    assert res.quantity is None
    assert "മാറ്റി" in res.spoken_response

def test_pazham_pori_remove_full_item(db_session):
    """Pazham Pori x 5 + 'പഴംപൊരി മാറ്റൂ' -> removed completely"""
    cart = [VoiceCartItem(product_id=1, product_name="Pazham Pori", quantity=5, unit_price=10, unit="piece")]
    req = VoiceProcessIn(transcript="പഴംപൊരി മാറ്റൂ", current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Pazham Pori"
    assert res.quantity is None
    assert "മാറ്റി" in res.spoken_response

def test_pazham_pori_remove_greater_quantity(db_session):
    """Pazham Pori x 2 + '3 പഴംപൊരി മാറ്റൂ' -> remove available 2, no negative quantity"""
    cart = [VoiceCartItem(product_id=1, product_name="Pazham Pori", quantity=2, unit_price=10, unit="piece")]
    req = VoiceProcessIn(transcript="3 പഴംപൊരി മാറ്റൂ", current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Pazham Pori"
    assert res.quantity is None
    assert "2" in res.spoken_response or "മാത്രമേ" in res.spoken_response

def test_pazham_pori_add_three(db_session):
    """Pazham Pori x 5 + '3 പഴംപൊരി കൂടി' -> add_item with qty 3"""
    cart = [VoiceCartItem(product_id=1, product_name="Pazham Pori", quantity=5, unit_price=10, unit="piece")]
    req = VoiceProcessIn(transcript="3 പഴംപൊരി കൂടി", current_state="ASKING_ANYTHING_ELSE", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent in ["add_to_cart", "select_product"]
    assert res.action == "ADD_ITEM"
    assert res.matched_product.name == "Pazham Pori"
    assert res.quantity == 3
    assert "പഴംപൊരി" in res.spoken_response

def test_take_away_pazham_pori(db_session):
    """Cart: Pazham Pori x 5 + 'രണ്ട് പഴംപൊരി മാറ്റൂ' -> remove_from_cart, Pazham Pori, qty 2"""
    cart = [VoiceCartItem(product_id=1, product_name="Pazham Pori", quantity=5, unit_price=10, unit="piece")]
    req = VoiceProcessIn(transcript="രണ്ട് പഴംപൊരി മാറ്റൂ", current_state="ASKING_ANYTHING_ELSE", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Pazham Pori"
    assert res.quantity == 2

def test_dont_want_pazham_pori(db_session):
    """Cart: Pazham Pori x 5 + '2 പഴംപൊരി വേണ്ട' -> remove_from_cart, Pazham Pori, qty 2"""
    cart = [VoiceCartItem(product_id=1, product_name="Pazham Pori", quantity=5, unit_price=10, unit="piece")]
    req = VoiceProcessIn(transcript="2 പഴംപൊരി വേണ്ട", current_state="ASKING_ANYTHING_ELSE", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name == "Pazham Pori"
    assert res.quantity == 2

def test_want_three_pazham_pori(db_session):
    """'മൂന്ന് പഴംപൊരി വേണം' -> select_product (ADD_ITEM), Pazham Pori, qty 3"""
    req = VoiceProcessIn(transcript="മൂന്ന് പഴംപൊരി വേണം", current_state="MENU", cart_items=[])
    res = process_voice_state(req, db_session)
    
    assert res.intent == "select_product"
    assert res.action == "ADD_ITEM"
    assert res.matched_product.name == "Pazham Pori"
    assert res.quantity == 3

# --- Medhu Vada Regression Tests ---
def test_remove_3_medhu_vadas_from_4(db_session):
    """Cart: Medhu Vada x 4 -> 'Remove 3 Medhu Vadas.' -> remove_from_cart, Medhu Vada, qty 3"""
    prod = match_canonical_product("Medhu Vada", db_session) or match_canonical_product("Uzhunnu Vada", db_session)
    cart = [VoiceCartItem(product_id=prod.id, product_name=prod.name, quantity=4, unit_price=10, unit="piece")]
    req = VoiceProcessIn(transcript="നാല് ഉഴുന്നുവടയിൽ നിന്ന് 3 എണ്ണം മാറ്റൂ", current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name in ["Medhu Vada", "Uzhunnu Vada"]
    assert res.quantity == 3

def test_remove_1_medhu_vada_from_4(db_session):
    """Cart: Medhu Vada x 4 -> 'നാല് ഉഴുന്നുവടയിൽ നിന്ന് 1 എണ്ണം മാറ്റൂ' -> qty 1"""
    prod = match_canonical_product("Medhu Vada", db_session) or match_canonical_product("Uzhunnu Vada", db_session)
    cart = [VoiceCartItem(product_id=prod.id, product_name=prod.name, quantity=4, unit_price=10, unit="piece")]
    req = VoiceProcessIn(transcript="നാല് ഉഴുന്നുവടയിൽ നിന്ന് 1 എണ്ണം മാറ്റൂ", current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name in ["Medhu Vada", "Uzhunnu Vada"]
    assert res.quantity == 1

def test_remove_2_medhu_vadas_from_4(db_session):
    """Cart: Medhu Vada x 4 -> 'നാല് ഉഴുന്നുവടയിൽ നിന്ന് രണ്ട് എണ്ണം മാറ്റൂ' -> qty 2"""
    prod = match_canonical_product("Medhu Vada", db_session) or match_canonical_product("Uzhunnu Vada", db_session)
    cart = [VoiceCartItem(product_id=prod.id, product_name=prod.name, quantity=4, unit_price=10, unit="piece")]
    req = VoiceProcessIn(transcript="നാല് ഉഴുന്നുവടയിൽ നിന്ന് രണ്ട് എണ്ണം മാറ്റൂ", current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name in ["Medhu Vada", "Uzhunnu Vada"]
    assert res.quantity == 2

def test_remove_the_medhu_vada_from_4(db_session):
    """Cart: Medhu Vada x 4 -> 'ഉഴുന്നുവട മാറ്റൂ' -> qty None"""
    prod = match_canonical_product("Medhu Vada", db_session) or match_canonical_product("Uzhunnu Vada", db_session)
    cart = [VoiceCartItem(product_id=prod.id, product_name=prod.name, quantity=4, unit_price=10, unit="piece")]
    req = VoiceProcessIn(transcript="ഉഴുന്നുവട മാറ്റൂ", current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name in ["Medhu Vada", "Uzhunnu Vada"]
    assert res.quantity is None
    assert "മാറ്റി" in res.spoken_response

def test_remove_4_medhu_vadas_from_4(db_session):
    """Cart: Medhu Vada x 4 -> '4 ഉഴുന്നുവട മാറ്റൂ' -> qty None (full removal)"""
    prod = match_canonical_product("Medhu Vada", db_session) or match_canonical_product("Uzhunnu Vada", db_session)
    cart = [VoiceCartItem(product_id=prod.id, product_name=prod.name, quantity=4, unit_price=10, unit="piece")]
    req = VoiceProcessIn(transcript="4 ഉഴുന്നുവട മാറ്റൂ", current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name in ["Medhu Vada", "Uzhunnu Vada"]
    assert res.quantity is None
    assert "മാറ്റി" in res.spoken_response

def test_remove_5_medhu_vadas_from_4_clarification(db_session):
    """Cart: Medhu Vada x 4 -> '5 ഉഴുന്നുവട മാറ്റൂ' -> remove_from_cart, REMOVE_ITEM, remove available 4 without negative quantity"""
    prod = match_canonical_product("Medhu Vada", db_session) or match_canonical_product("Uzhunnu Vada", db_session)
    cart = [VoiceCartItem(product_id=prod.id, product_name=prod.name, quantity=4, unit_price=10, unit="piece")]
    req = VoiceProcessIn(transcript="5 ഉഴുന്നുവട മാറ്റൂ", current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)
    
    assert res.intent == "remove_from_cart"
    assert res.action == "REMOVE_ITEM"
    assert res.matched_product.name in ["Medhu Vada", "Uzhunnu Vada"]
    assert res.quantity is None
    assert "4" in res.spoken_response or "മാത്രമേ" in res.spoken_response
