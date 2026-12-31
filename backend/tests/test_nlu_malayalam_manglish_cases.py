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


# =========================================================================
# 1. COFFEE / KAAPPI RECOGNITION TESTS
# =========================================================================
@pytest.mark.parametrize("phrase, expected_qty", [
    ("coffee", None),
    ("kaappi", None),
    ("kaapi", None),
    ("kappi", None),
    ("kappii", None),
    ("kaaphi", None),
    ("kaafi", None),
    ("കാപ്പി", None),
    ("കാപ്പി വേണം", None),
    ("ഒരു കാപ്പി", 1),
    ("കാപ്പി തരൂ", None),
])
def test_coffee_recognition_variations(db_session, phrase, expected_qty):
    req = VoiceProcessIn(transcript=phrase, current_state="IDLE", cart_items=[])
    res = process_voice_state(req, db_session)

    assert res.intent in ["select_product", "add_to_cart"]
    assert res.matched_product is not None
    assert res.matched_product.name == "Coffee"
    if expected_qty is not None:
        assert res.quantity == expected_qty


def test_coffee_ordering_multi_turn_flow(db_session):
    # Step 1: User says "kaappi" -> moves to ASKING_QUANTITY
    req1 = VoiceProcessIn(transcript="kaappi", current_state="IDLE", cart_items=[])
    res1 = process_voice_state(req1, db_session)
    assert res1.intent == "select_product"
    assert res1.matched_product.name == "Coffee"
    assert res1.next_state == "ASKING_QUANTITY"

    # Step 2: System asks quantity, User says "two" -> Coffee x 2 added to cart
    req2 = VoiceProcessIn(
        transcript="two",
        current_state="ASKING_QUANTITY",
        selected_product_id=res1.matched_product.id,
        cart_items=[]
    )
    res2 = process_voice_state(req2, db_session)
    assert res2.intent == "set_quantity"
    assert res2.matched_product.name == "Coffee"
    assert res2.quantity == 2
    assert res2.action == "ADD_ITEM"


# =========================================================================
# 2. MULAKU BAJJI REMOVAL TESTS
# =========================================================================
@pytest.mark.parametrize("phrase", [
    "3 mulaku bajji maatanam",
    "3 mulaku bajji maattanam",
    "3 mulaku bajji maatuka",
    "3 mulaku bajji kalayuka",
    "3 mulaku bajji venda",
    "moonnu mulaku bajji maatanam",
    "moonnu mulaku bajji venda",
    "3 മുളക് ബജ്ജി മാറ്റണം",
    "3 മുളക് ബജ്ജി വേണ്ട",
    "മൂന്ന് മുളക് ബജ്ജി മാറ്റണം",
    "മൂന്ന് മുളക് ബജ്ജി വേണ്ട",
])
def test_mulaku_bajji_removal_variations(db_session, phrase):
    prod = db_session.query(Product).filter(Product.name == "Mulaku Bajji").first()
    assert prod is not None

    cart = [VoiceCartItem(
        product_id=prod.id,
        product_name=prod.name,
        quantity=5,
        unit_price=prod.price,
        unit=prod.unit
    )]

    req = VoiceProcessIn(transcript=phrase, current_state="CART", cart_items=cart)
    res = process_voice_state(req, db_session)

    assert res.intent == "remove_from_cart", f"Failed for phrase: '{phrase}' (got intent: {res.intent})"
    assert res.matched_product is not None, f"Failed for phrase: '{phrase}' (matched_product is None)"
    assert res.matched_product.name == "Mulaku Bajji", f"Failed for phrase: '{phrase}' (got: {res.matched_product.name})"
    assert res.quantity == 3, f"Failed for phrase: '{phrase}' (got quantity: {res.quantity})"
    assert res.action == "REMOVE_ITEM"


# =========================================================================
# 3. STATE-AWARE "venda" & "mathi" TESTS
# =========================================================================
@pytest.mark.parametrize("phrase", [
    "venda",
    "mathi",
    "ithrayum mathi",
    "aah mathi",
    "ഇത്രയും മതി",
    "ആഹ് മതി",
    "ഓർഡർ ചെയ്യുക",
    "ശരി മതി",
])
def test_asking_anything_else_finish_phrases(db_session, phrase):
    prod = db_session.query(Product).filter(Product.name == "Tea").first()
    cart = [VoiceCartItem(
        product_id=prod.id,
        product_name=prod.name,
        quantity=1,
        unit_price=prod.price,
        unit=prod.unit
    )]
    req = VoiceProcessIn(transcript=phrase, current_state="ASKING_ANYTHING_ELSE", cart_items=cart)
    res = process_voice_state(req, db_session)

    assert res.intent == "finish_ordering", f"Failed for phrase: '{phrase}' in ASKING_ANYTHING_ELSE (got {res.intent})"
    assert res.action == "PROCEED_CART"
    assert res.next_state == "CART"


def test_venda_alone_vs_venda_with_item_disambiguation(db_session):
    prod = db_session.query(Product).filter(Product.name == "Mulaku Bajji").first()
    assert prod is not None

    # Case A: "venda" alone at ASKING_ANYTHING_ELSE with existing cart -> finish_ordering -> CART
    cart_existing = [VoiceCartItem(
        product_id=prod.id,
        product_name=prod.name,
        quantity=2,
        unit_price=prod.price,
        unit=prod.unit
    )]
    req_alone = VoiceProcessIn(transcript="venda", current_state="ASKING_ANYTHING_ELSE", cart_items=cart_existing)
    res_alone = process_voice_state(req_alone, db_session)
    assert res_alone.intent == "finish_ordering"
    assert res_alone.next_state == "CART"
    assert res_alone.action == "PROCEED_CART"

    # Case B: "3 mulaku bajji venda" in CART -> remove_from_cart (Mulaku Bajji x 3)
    cart = [VoiceCartItem(
        product_id=prod.id,
        product_name=prod.name,
        quantity=5,
        unit_price=prod.price,
        unit=prod.unit
    )]
    req_item = VoiceProcessIn(transcript="3 mulaku bajji venda", current_state="CART", cart_items=cart)
    res_item = process_voice_state(req_item, db_session)
    assert res_item.intent == "remove_from_cart"
    assert res_item.matched_product.name == "Mulaku Bajji"
    assert res_item.quantity == 3


# =========================================================================
# 4. STATE-AWARE ORDER CONFIRMATION TESTS
# =========================================================================
@pytest.mark.parametrize("phrase", [
    "order cheyyuka",
    "sheri",
    "sari",
    "ithrayum mathi",
    "aah mathi",
    "mathi",
    "okay",
    "oke",
    "ശരി",
    "ഇത്രയും മതി",
    "ആഹ് മതി",
    "ഓർഡർ ചെയ്യുക",
])
def test_asking_order_confirmation_phrases(db_session, phrase):
    req = VoiceProcessIn(transcript=phrase, current_state="ASKING_ORDER_CONFIRMATION", cart_items=[])
    res = process_voice_state(req, db_session)

    assert res.intent == "confirm_order", f"Failed for phrase: '{phrase}' in ASKING_ORDER_CONFIRMATION (got {res.intent})"
    assert res.action == "CONFIRM_ORDER"
    assert res.next_state == "BILL"


# =========================================================================
# 5. NUMBER WORD EXTRACTION TESTS
# =========================================================================
@pytest.mark.parametrize("number_phrase, expected_int", [
    ("onnu", 1),
    ("ഒന്ന്", 1),
    ("randu", 2),
    ("രണ്ട്", 2),
    ("moonnu", 3),
    ("മൂന്നു", 3),
    ("മൂന്ന്", 3),
    ("naalu", 4),
    ("നാല്", 4),
    ("anchu", 5),
    ("അഞ്ച്", 5),
])
def test_number_word_mappings(number_phrase, expected_int):
    from backend.voice.gemini_nlu import extract_malayalam_quantity
    extracted = extract_malayalam_quantity(number_phrase)
    assert extracted == expected_int, f"Failed to extract {expected_int} from '{number_phrase}', got {extracted}"
