import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from backend.database.database import SessionLocal
from backend.schemas.schemas import VoiceProcessIn, VoiceCartItem
from backend.voice.state_machine import process_voice_state
from backend.voice.gemini_nlu import gemini_nlu

db = SessionLocal()

print("=" * 80)
print("COMPREHENSIVE VALIDATION OF EXACT USER SPECIFICATION")
print("=" * 80)

# 1. TEST NORMAL PRODUCT ORDERS (Product name without quantity)
print("\n--- 1. NORMAL PRODUCT SELECTION (WITHOUT QUANTITY) ---")
normal_orders = [
    ("Pazham Pori", "Pazham Pori"),
    ("Tea", "Tea"),
    ("Coffee", "Coffee"),
    ("kaappi", "Coffee"),
    ("Mulaku Bajji", "Mulaku Bajji"),
    ("Chicken Cutlet", "Chicken Cutlet"),
    ("Paal Kappa and Fish Curry", "Paal Kappa & Fish Curry"),
]

for transcript, expected_product in normal_orders:
    req = VoiceProcessIn(transcript=transcript, current_state="MENU", cart_items=[])
    res = process_voice_state(req, db)
    prod_name = res.matched_product.name if res.matched_product else None
    
    assert res.intent == "select_product", f"Failed intent for '{transcript}': got {res.intent}"
    assert prod_name == expected_product, f"Failed product for '{transcript}': got {prod_name}, expected {expected_product}"
    assert res.next_state == "ASKING_QUANTITY", f"Failed next_state for '{transcript}': got {res.next_state}"
    assert res.action == "SELECT_PRODUCT", f"Failed action for '{transcript}': got {res.action}"
    assert "എത്ര" in res.spoken_response, f"Failed quantity prompt in spoken response for '{transcript}': {res.spoken_response}"
    
    print(f"[PASS] '{transcript}' -> Intent: {res.intent} | Prod: {prod_name} | Action: {res.action} | NextState: {res.next_state} | TTS: \"{res.spoken_response}\"")

# 2. TEST REMOVAL VARIATIONS
print("\n--- 2. REMOVAL (3 Mulaku Bajji) ---")
removal_phrases = [
    "3 mulaku bajji maatuka",
    "3 mulaku bajji maatanam",
    "3 mulaku bajji maattanam",
    "3 mulaku bajji kalayuka",
    "moonnu mulaku bajji venda",
    "3 മുളക് ബജ്ജി മാറ്റുക",
    "3 മുളക് ബജ്ജി കളയുക",
]
cart_with_5_bajji = [
    VoiceCartItem(product_id=5, product_name="Mulaku Bajji", quantity=5, unit_price=10, unit="piece")
]

for phrase in removal_phrases:
    req = VoiceProcessIn(transcript=phrase, current_state="CART", cart_items=cart_with_5_bajji)
    res = process_voice_state(req, db)
    prod_name = res.matched_product.name if res.matched_product else None
    
    assert res.intent == "remove_from_cart", f"Failed removal intent for '{phrase}': got {res.intent}"
    assert prod_name == "Mulaku Bajji", f"Failed product for removal '{phrase}': got {prod_name}"
    assert res.quantity == 3, f"Failed removal quantity for '{phrase}': got {res.quantity}"
    assert res.action == "REMOVE_ITEM", f"Failed action for removal '{phrase}': got {res.action}"
    
    print(f"[PASS] '{phrase}' -> Intent: {res.intent} | Prod: {prod_name} | Qty: {res.quantity} | Action: {res.action} | TTS: \"{res.spoken_response}\"")

# 3. TEST FINISHING AT ASKING_ANYTHING_ELSE
print("\n--- 3. FINISHING AT ASKING_ANYTHING_ELSE ---")
cart_for_finish = [
    VoiceCartItem(product_id=8, product_name="Tea", quantity=2, unit_price=10, unit="cup")
]
finish_phrases = [
    "venda",
    "mathi",
    "ithrayum mathi",
    "aah mathi",
    "athrayum mathi",
    "no",
    "nothing else",
    "അത്രയും മതി",
    "മതി",
    "വേണ്ട",
]

for phrase in finish_phrases:
    req = VoiceProcessIn(transcript=phrase, current_state="ASKING_ANYTHING_ELSE", cart_items=cart_for_finish)
    res = process_voice_state(req, db)
    
    assert res.intent == "finish_ordering", f"Failed finish intent for '{phrase}': got {res.intent}"
    assert res.next_state == "CART", f"Failed finish next_state for '{phrase}': got {res.next_state}"
    assert res.action == "PROCEED_CART", f"Failed finish action for '{phrase}': got {res.action}"
    
    print(f"[PASS] '{phrase}' at ASKING_ANYTHING_ELSE -> Intent: {res.intent} | Action: {res.action} | NextState: {res.next_state}")

# 4. TEST CONFIRMATION AT ASKING_ORDER_CONFIRMATION / CART
print("\n--- 4. CONFIRMATION AT ASKING_ORDER_CONFIRMATION / CART ---")
confirm_phrases = [
    "yes",
    "okay",
    "oke",
    "sheri",
    "sari",
    "order cheyyuka",
    "mathi",
    "ithrayum mathi",
    "aah mathi",
    "ശരി",
    "ഓക്കേ",
    "അതെ",
]

for phrase in confirm_phrases:
    req = VoiceProcessIn(transcript=phrase, current_state="ASKING_ORDER_CONFIRMATION", cart_items=cart_for_finish)
    res = process_voice_state(req, db)
    
    assert res.intent == "confirm_order", f"Failed confirm intent for '{phrase}': got {res.intent}"
    assert res.next_state == "BILL", f"Failed confirm next_state for '{phrase}': got {res.next_state}"
    assert res.action == "CONFIRM_ORDER", f"Failed confirm action for '{phrase}': got {res.action}"
    
    print(f"[PASS] '{phrase}' at ASKING_ORDER_CONFIRMATION -> Intent: {res.intent} | Action: {res.action} | NextState: {res.next_state}")

# 5. STATE SENSITIVITY TEST: "mathi" in different states
print("\n--- 5. STATE SENSITIVITY TEST FOR 'mathi' ---")
# 5a. At ASKING_ANYTHING_ELSE:
res_aae = process_voice_state(VoiceProcessIn(transcript="mathi", current_state="ASKING_ANYTHING_ELSE", cart_items=cart_for_finish), db)
assert res_aae.intent == "finish_ordering" and res_aae.next_state == "CART"
print(f"[PASS] 'mathi' at ASKING_ANYTHING_ELSE -> {res_aae.intent} -> {res_aae.next_state}")

# 5b. At ASKING_ORDER_CONFIRMATION:
res_aoc = process_voice_state(VoiceProcessIn(transcript="mathi", current_state="ASKING_ORDER_CONFIRMATION", cart_items=cart_for_finish), db)
assert res_aoc.intent == "confirm_order" and res_aoc.next_state == "BILL"
print(f"[PASS] 'mathi' at ASKING_ORDER_CONFIRMATION -> {res_aoc.intent} -> {res_aoc.next_state}")

# 6. PRODUCT ORDER DOES NOT GET OVERRIDDEN ON MENU
print("\n--- 6. PRODUCT ALIASES DO NOT GET OVERRIDDEN ON MENU ---")
alias_tests = [
    ("coffee", "Coffee"),
    ("kaappi", "Coffee"),
    ("kaapi", "Coffee"),
    ("kappi", "Coffee"),
    ("kappii", "Coffee"),
    ("kaaphi", "Coffee"),
    ("kaafi", "Coffee"),
    ("കാപ്പി", "Coffee"),
    ("mulaku bajji", "Mulaku Bajji"),
    ("mulak bajji", "Mulaku Bajji"),
    ("മുളക് ബജ്ജി", "Mulaku Bajji"),
    ("medhu vada", "Medhu Vada"),
    ("medu vada", "Medhu Vada"),
    ("medhuvada", "Medhu Vada"),
    ("meduvada", "Medhu Vada"),
    ("uzhunnu vada", "Medhu Vada"),
    ("uzhunnuvada", "Medhu Vada"),
    ("uzhunnu", "Medhu Vada"),
    ("ഉഴുന്നുവട", "Medhu Vada"),
    ("ഉഴുന്ന് വട", "Medhu Vada"),
    ("മേദു വട", "Medhu Vada"),
]

for alias, expected in alias_tests:
    req = VoiceProcessIn(transcript=alias, current_state="MENU", cart_items=[])
    res = process_voice_state(req, db)
    prod_name = res.matched_product.name if res.matched_product else None
    assert res.intent == "select_product" and prod_name == expected and res.next_state == "ASKING_QUANTITY", f"Alias {alias} failed: {res.intent}, {prod_name}, {res.next_state}"
    print(f"[PASS] Alias '{alias}' -> {prod_name} (ASKING_QUANTITY)")

print("\n" + "=" * 80)
print("ALL EXACT USER SPECIFICATION CHECKS PASSED WITH 100% ACCURACY!")
print("=" * 80)
