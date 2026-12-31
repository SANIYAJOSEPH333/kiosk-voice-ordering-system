import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from backend.database.database import SessionLocal
from backend.models.models import Product
from backend.schemas.schemas import VoiceProcessIn
from backend.voice.state_machine import process_voice_state

db = SessionLocal()

items = [
    "Pazham Pori",
    "Tea",
    "Coffee",
    "kaappi",
    "Mulaku Bajji",
    "Chicken Cutlet",
    "Paal Kappa and Fish Curry",
    "ചായ",
    "ചായ വേണം",
    "ഒരു ചായ വേണം",
    "ഹലോ",
    "ഹായ്",
    "നമസ്കാരം",
]

print("--- TESTING IN WELCOME STATE ---")
for item in items:
    req = VoiceProcessIn(transcript=item, current_state="WELCOME", cart_items=[])
    res = process_voice_state(req, db)
    matched = res.matched_product.name if res.matched_product else "None"
    print(f"'{item}' -> Intent: {res.intent}, Product: {matched}, Action: {res.action}, NextState: {res.next_state}, Spoken: {res.spoken_response}")
