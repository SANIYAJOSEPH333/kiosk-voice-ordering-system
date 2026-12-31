import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from backend.database.database import SessionLocal
from backend.models.models import Product
from backend.schemas.schemas import VoiceProcessIn, VoiceCartItem
from backend.voice.state_machine import process_voice_state

db = SessionLocal()

products_to_test = [
    "Pazham Pori",
    "Tea",
    "Coffee",
    "kaappi",
    "Mulaku Bajji",
    "Chicken Cutlet",
    "Paal Kappa and Fish Curry",
    # Malayalam forms
    "പഴംപൊരി",
    "ചായ",
    "കാപ്പി",
    "മുളക് ബജ്ജി",
    "ചിക്കൻ കട്ട്ലറ്റ്",
    "പാൽ കപ്പയും മീൻ കറിയും",
    "ഉള്ളിവട",
    "പരിപ്പുവട",
    "ഉഴുന്നുവട",
    "മുട്ടബജ്ജി",
]

states_to_test = ["WELCOME", "MENU", "ASKING_ANYTHING_ELSE", "CART"]

print("=" * 80)
print("TESTING PRODUCT ORDERING ACROSS ALL STATES")
print("=" * 80)

failures = []

for state in states_to_test:
    print(f"\n--- STATE: {state} ---")
    cart = [VoiceCartItem(product_id=7, product_name="Chicken Cutlet", quantity=1, unit_price=25, unit="piece")] if state in ["ASKING_ANYTHING_ELSE", "CART"] else []
    for prod in products_to_test:
        req = VoiceProcessIn(transcript=prod, current_state=state, cart_items=cart)
        res = process_voice_state(req, db)
        matched = res.matched_product.name if res.matched_product else "None"
        is_ok = (res.intent in ["select_product", "add_to_cart"] and res.matched_product is not None)
        status = "PASS" if is_ok else "FAIL"
        if not is_ok:
            failures.append((state, prod, res.intent, matched, res.spoken_response))
        print(f"[{status}] State: {state}, Transcript: '{prod}' -> Intent: {res.intent}, Prod: {matched}, Action: {res.action}, NextState: {res.next_state}")

print("\n" + "=" * 80)
print(f"TOTAL FAILURES: {len(failures)}")
for f in failures:
    print(f"  FAIL in {f[0]}: '{f[1]}' -> Intent: {f[2]}, Prod: {f[3]}, Spoken: {f[4]}")
print("=" * 80)
