import pytest
from backend.database.database import SessionLocal
from backend.models.models import Product
from backend.schemas.schemas import VoiceProcessIn, VoiceCartItem
from backend.voice.state_machine import process_voice_state
from backend.voice.gemini_nlu import gemini_nlu

@pytest.fixture
def db_session():
    db = SessionLocal()
    yield db
    db.close()

def get_mulaku_bajji(db):
    return db.query(Product).filter(Product.name == "Mulaku Bajji").first()

# Case 1: Cart: Mulaku Bajji x 5, User: "3 mulaku bajji maatuka" -> Expected: Mulaku Bajji x 2 (subtract 3)
def test_case_1_partial_remove_mulaku_bajji(db_session):
    prod = get_mulaku_bajji(db_session)
    assert prod is not None
    cart = [VoiceCartItem(product_id=prod.id, product_name=prod.name, quantity=5, unit_price=prod.price, unit=prod.unit)]
    req = VoiceProcessIn(transcript="3 mulaku bajji maatuka", current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)

    assert res.intent == "remove_from_cart"
    assert res.matched_product is not None
    assert res.matched_product.name == "Mulaku Bajji"
    assert res.quantity == 3
    assert res.action == "REMOVE_ITEM"
    assert "3" in res.spoken_response or "മാറ്റി" in res.spoken_response
    assert "2" in res.spoken_response

# Case 2: Cart: Mulaku Bajji x 3, User: "3 mulaku bajji maatuka" -> Expected: Mulaku Bajji completely removed
def test_case_2_full_remove_mulaku_bajji_equal_qty(db_session):
    prod = get_mulaku_bajji(db_session)
    assert prod is not None
    cart = [VoiceCartItem(product_id=prod.id, product_name=prod.name, quantity=3, unit_price=prod.price, unit=prod.unit)]
    req = VoiceProcessIn(transcript="3 mulaku bajji maatuka", current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)

    assert res.intent == "remove_from_cart"
    assert res.matched_product is not None
    assert res.matched_product.name == "Mulaku Bajji"
    assert res.quantity is None
    assert res.action == "REMOVE_ITEM"
    assert "മാറ്റി" in res.spoken_response

# Case 3: Cart: Mulaku Bajji x 2, User: "3 mulaku bajji maatuka" -> Expected: No negative qty, remove available 2
def test_case_3_exceeding_qty_clarification(db_session):
    prod = get_mulaku_bajji(db_session)
    assert prod is not None
    cart = [VoiceCartItem(product_id=prod.id, product_name=prod.name, quantity=2, unit_price=prod.price, unit=prod.unit)]
    req = VoiceProcessIn(transcript="3 mulaku bajji maatuka", current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)

    assert res.intent == "remove_from_cart"
    assert res.matched_product is not None
    assert res.matched_product.name == "Mulaku Bajji"
    assert res.action == "REMOVE_ITEM"
    assert res.quantity is None
    assert "2" in res.spoken_response or "മാത്രമേ" in res.spoken_response
    assert "മാറ്റി" in res.spoken_response

# Case 4: Cart: Mulaku Bajji x 5, User: "3 mulaku bajji kalayuka" -> Expected: Mulaku Bajji x 2
def test_case_4_kalayuka_variation(db_session):
    prod = get_mulaku_bajji(db_session)
    assert prod is not None
    cart = [VoiceCartItem(product_id=prod.id, product_name=prod.name, quantity=5, unit_price=prod.price, unit=prod.unit)]
    req = VoiceProcessIn(transcript="3 mulaku bajji kalayuka", current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)

    assert res.intent == "remove_from_cart"
    assert res.matched_product is not None
    assert res.matched_product.name == "Mulaku Bajji"
    assert res.quantity == 3
    assert res.action == "REMOVE_ITEM"

# Case 5: Cart: Mulaku Bajji x 5, User: "moonnu mulaku bajji maatuka" -> Expected: Mulaku Bajji x 2
def test_case_5_moonnu_variation(db_session):
    prod = get_mulaku_bajji(db_session)
    assert prod is not None
    cart = [VoiceCartItem(product_id=prod.id, product_name=prod.name, quantity=5, unit_price=prod.price, unit=prod.unit)]
    req = VoiceProcessIn(transcript="moonnu mulaku bajji maatuka", current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)

    assert res.intent == "remove_from_cart"
    assert res.matched_product is not None
    assert res.matched_product.name == "Mulaku Bajji"
    assert res.quantity == 3
    assert res.action == "REMOVE_ITEM"

# Additional Manglish & Malayalam variations
@pytest.mark.parametrize("phrase, expected_qty", [
    ("3 mulaku bajji maattuka", 3),
    ("3 mulaku bajji kalayu", 3),
    ("moonnu mulaku bajji maattuka", 3),
    ("moonnu mulaku bajji kalayuka", 3),
    ("mulaku bajji 3 ennam maatuka", 3),
    ("mulaku bajji moonnu ennam kalayuka", 3),
    ("3 മുളക് ബജ്ജി മാറ്റുക", 3),
    ("3 മുളക് ബജ്ജി മാറ്റണം", 3),
    ("3 മുളക് ബജ്ജി കളയുക", 3),
    ("മൂന്ന് മുളക് ബജ്ജി മാറ്റുക", 3),
    ("മൂന്ന് മുളക് ബജ്ജി കളയുക", 3),
])
def test_additional_removal_variations(db_session, phrase, expected_qty):
    prod = get_mulaku_bajji(db_session)
    assert prod is not None
    cart = [VoiceCartItem(product_id=prod.id, product_name=prod.name, quantity=5, unit_price=prod.price, unit=prod.unit)]
    req = VoiceProcessIn(transcript=phrase, current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)

    assert res.intent == "remove_from_cart"
    assert res.matched_product is not None
    assert res.matched_product.name == "Mulaku Bajji"
    assert res.quantity == expected_qty
    assert res.action == "REMOVE_ITEM"
