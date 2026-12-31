import sys
from backend.voice.state_machine import process_voice_state
from backend.voice.nlu import is_remove_from_cart, extract_product_and_quantity, match_product, extract_quantity, has_ordering_intent
from backend.schemas.schemas import VoiceProcessIn, VoiceCartItem
from backend.database.database import get_db
from backend.models.models import Product

db = next(get_db())
products = [p.name for p in db.query(Product).all()]

test_cases = [
    ("remove 3 pazham pori", "MENU", [VoiceCartItem(product_id=1, product_name="Pazham Pori", quantity=5, unit_price=10.0, unit="piece")]),
    ("remove 3 pazham pori", "ASKING_ANYTHING_ELSE", [VoiceCartItem(product_id=1, product_name="Pazham Pori", quantity=5, unit_price=10.0, unit="piece")]),
    ("remove 3 egg bajji", "ASKING_ANYTHING_ELSE", [VoiceCartItem(product_id=6, product_name="Egg Bajji", quantity=5, unit_price=15.0, unit="piece")]),
    ("remove 3 pazham pori", "CART", [VoiceCartItem(product_id=1, product_name="Pazham Pori", quantity=5, unit_price=10.0, unit="piece")]),
    ("remove 3 pazham pori", "WELCOME", [VoiceCartItem(product_id=1, product_name="Pazham Pori", quantity=5, unit_price=10.0, unit="piece")]),
    ("remove 3 pazham pori", "MENU", []), # empty cart
    ("remove 3 pazham pori", "ASKING_ANYTHING_ELSE", [VoiceCartItem(product_id=1, product_name="Pazham Pori", quantity=2, unit_price=10.0, unit="piece")]), # req > cart
    ("remove three", "ASKING_ANYTHING_ELSE", [VoiceCartItem(product_id=1, product_name="Pazham Pori", quantity=5, unit_price=10.0, unit="piece")]), # contextual quantity
    ("I don't want 3 pazham pori", "ASKING_ANYTHING_ELSE", [VoiceCartItem(product_id=1, product_name="Pazham Pori", quantity=5, unit_price=10.0, unit="piece")]),
    ("take away 2 pazham pori", "ASKING_ANYTHING_ELSE", [VoiceCartItem(product_id=1, product_name="Pazham Pori", quantity=5, unit_price=10.0, unit="piece")]),
    ("remove egg bajji", "ASKING_ANYTHING_ELSE", [VoiceCartItem(product_id=6, product_name="Egg Bajji", quantity=5, unit_price=15.0, unit="piece")]),
    ("add 3 pazham pori", "ASKING_ANYTHING_ELSE", [VoiceCartItem(product_id=1, product_name="Pazham Pori", quantity=5, unit_price=10.0, unit="piece")]),
    ("give me 3 pazham pori", "MENU", []),
    ("3 pazham pori please", "MENU", []),
]

for transcript, state, cart in test_cases:
    req = VoiceProcessIn(
        transcript=transcript,
        current_state=state,
        cart_items=cart,
        selected_product_id=cart[0].product_id if cart else None
    )
    res = process_voice_state(req, db)
    print(f"Transcript: '{transcript}' | State: {state}")
    print(f"  Intent: {res.intent} | Action: {res.action} | Next State: {res.next_state}")
    print(f"  Product: {res.matched_product.name if res.matched_product else None} | Qty: {res.quantity}")
    print(f"  Spoken: '{res.spoken_response}'")
