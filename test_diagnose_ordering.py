import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from backend.database.database import SessionLocal
from backend.models.models import Product
from backend.schemas.schemas import VoiceProcessIn, VoiceCartItem
from backend.voice.state_machine import process_voice_state
from backend.voice.gemini_nlu import gemini_nlu

db = SessionLocal()

print("=" * 80)
print("DIAGNOSTIC TEST: TRACING PRODUCT ORDERING PIPELINE")
print("=" * 80)

test_items = [
    "Pazham Pori",
    "Tea",
    "Coffee",
    "kaappi",
    "Mulaku Bajji",
    "Chicken Cutlet",
    "Paal Kappa and Fish Curry",
    # Malayalam & Manglish variations
    "ചായ",
    "ഒരു ചായ",
    "രണ്ട് ചായ",
    "കാപ്പി",
    "ഒരു കാപ്പി",
    "മുളക് ബജ്ജി",
    "3 mulaku bajji",
    "3 mulaku bajji maatuka",
    "venda",
    "mathi",
    "ithrayum mathi",
    "sheri",
]

for item in test_items:
    # 1. Local parse direct
    local_res = gemini_nlu._local_malayalam_parse(item, "MENU", None)

    # 2. State machine in MENU state
    req = VoiceProcessIn(transcript=item, current_state="MENU", cart_items=[])
    res = process_voice_state(req, db)

    matched_prod = res.matched_product.name if res.matched_product else "None"
    print(f"\n[TRANSCRIPT]: \"{item}\"")
    print(f"  Local NLU Intent: {local_res.intent}, Product: {local_res.matched_product_name}, Qty: {local_res.quantity}, Items: {local_res.items}")
    print(f"  State Machine: Intent: {res.intent}, Matched Product: {matched_prod}, Qty: {res.quantity}, Action: {res.action}, Next State: {res.next_state}")
    print(f"  Spoken: \"{res.spoken_response}\"")
    if res.intent == "unclear" or "മനസ്സിലായില്ല" in res.spoken_response:
        print(f"  >>> FAILED WITH UNCLEAR RESPONSE! <<<")
