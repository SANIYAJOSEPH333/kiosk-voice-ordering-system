import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from backend.database.database import SessionLocal
from backend.models.models import Product
from backend.schemas.schemas import VoiceProcessIn, VoiceCartItem
from backend.voice.state_machine import process_voice_state
from backend.voice.gemini_nlu import gemini_nlu

db = SessionLocal()

items = [
    "Pazham Pori",
    "Tea",
    "Coffee",
    "kaappi",
    "Mulaku Bajji",
    "Chicken Cutlet",
    "Paal Kappa and Fish Curry",
]

for item in items:
    req = VoiceProcessIn(transcript=item, current_state="MENU", cart_items=[])
    res = process_voice_state(req, db)
    matched = res.matched_product.name if res.matched_product else "None"
    print(f"'{item}' -> Intent: {res.intent}, Product: {matched}, Action: {res.action}, NextState: {res.next_state}, Spoken: {res.spoken_response}")
