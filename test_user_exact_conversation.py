import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from fastapi.testclient import TestClient
from backend.main import app
from backend.database.database import SessionLocal
from backend.schemas.schemas import VoiceProcessIn, VoiceCartItem
from backend.voice.state_machine import process_voice_state
from backend.models.models import Product

client = TestClient(app)
db = SessionLocal()

print("=" * 70)
print("TESTING USER'S EXACT 5-STEP MALAYALAM CONVERSATION FLOW")
print("=" * 70)

# Step 1: Customer says "നമസ്കാരം" on WELCOME screen
print("\n--- STEP 1: WELCOME -> GREETING ---")
req1 = VoiceProcessIn(transcript="നമസ്കാരം", current_state="WELCOME", cart_items=[])
res1 = process_voice_state(req1, db)
print(f"Customer: 'നമസ്കാരം'")
print(f"State: {req1.current_state} -> {res1.next_state}")
print(f"Action: {res1.action}")
print(f"Spoken: \"{res1.spoken_response}\"")
assert res1.next_state == "MENU"
assert "നമസ്കാരം" in res1.spoken_response
assert "സ്വാഗതം" in res1.spoken_response

# Verify TTS for greeting
tts_res1 = client.post("/api/voice/tts", json={"text": res1.spoken_response, "language_code": "ml-IN"})
assert tts_res1.status_code == 200
assert tts_res1.headers["content-type"] == "audio/mpeg"
print(f"TTS Synthesis: {len(tts_res1.content)} bytes (audio/mpeg, ml-IN)")

# Step 2: Customer says "ചായ വേണം" on MENU screen
print("\n--- STEP 2: SELECT PRODUCT -> ASKING_QUANTITY ---")
req2 = VoiceProcessIn(transcript="ചായ വേണം", current_state="MENU", cart_items=[])
res2 = process_voice_state(req2, db)
print(f"Customer: 'ചായ വേണം'")
print(f"State: {req2.current_state} -> {res2.next_state}")
print(f"Action: {res2.action}")
print(f"Matched Product: {res2.matched_product.name if res2.matched_product else 'None'}")
print(f"Spoken: \"{res2.spoken_response}\"")
assert res2.action == "SELECT_PRODUCT"
assert res2.next_state == "ASKING_QUANTITY"
assert res2.matched_product is not None
assert "ചായ" in res2.spoken_response or "tea" in res2.matched_product.name.lower()
assert "എത്ര" in res2.spoken_response

# Verify TTS for quantity question
tts_res2 = client.post("/api/voice/tts", json={"text": res2.spoken_response, "language_code": "ml-IN"})
assert tts_res2.status_code == 200
assert tts_res2.headers["content-type"] == "audio/mpeg"
print(f"TTS Synthesis: {len(tts_res2.content)} bytes (audio/mpeg, ml-IN)")

# Step 3: Customer says "രണ്ട്" in ASKING_QUANTITY
print("\n--- STEP 3: SET QUANTITY -> ADD 2 TEA -> ASKING_ANYTHING_ELSE ---")
selected_product = res2.matched_product
req3 = VoiceProcessIn(
    transcript="രണ്ട്",
    current_state="ASKING_QUANTITY",
    selected_product_id=selected_product.id,
    cart_items=[]
)
res3 = process_voice_state(req3, db)
print(f"Customer: 'രണ്ട്'")
print(f"State: {req3.current_state} -> {res3.next_state}")
print(f"Action: {res3.action}")
print(f"Quantity Added: {res3.quantity}")
print(f"Spoken: \"{res3.spoken_response}\"")
assert res3.action == "ADD_ITEM"
assert res3.quantity == 2
assert res3.next_state == "ASKING_ANYTHING_ELSE"
assert "വേറെ എന്തെങ്കിലും വേണോ?" in res3.spoken_response

# Verify TTS for add item confirmation + anything else
tts_res3 = client.post("/api/voice/tts", json={"text": res3.spoken_response, "language_code": "ml-IN"})
assert tts_res3.status_code == 200
assert tts_res3.headers["content-type"] == "audio/mpeg"
print(f"TTS Synthesis: {len(tts_res3.content)} bytes (audio/mpeg, ml-IN)")

# Step 4: Customer says "വേണ്ട" in ASKING_ANYTHING_ELSE
print("\n--- STEP 4: FINISH ORDERING -> CART ---")
current_cart = [
    VoiceCartItem(
        product_id=selected_product.id,
        product_name=selected_product.name,
        quantity=2,
        unit_price=selected_product.price,
        unit=selected_product.unit
    )
]
req4 = VoiceProcessIn(
    transcript="വേണ്ട",
    current_state="ASKING_ANYTHING_ELSE",
    cart_items=current_cart
)
res4 = process_voice_state(req4, db)
print(f"Customer: 'വേണ്ട'")
print(f"State: {req4.current_state} -> {res4.next_state}")
print(f"Action: {res4.action}")
print(f"Spoken: \"{res4.spoken_response}\"")
assert res4.action == "PROCEED_CART"
assert res4.next_state == "CART"
assert "കാർട്ട്" in res4.spoken_response or "തുക" in res4.spoken_response

# Verify TTS for cart summary
tts_res4 = client.post("/api/voice/tts", json={"text": res4.spoken_response, "language_code": "ml-IN"})
assert tts_res4.status_code == 200
assert tts_res4.headers["content-type"] == "audio/mpeg"
print(f"TTS Synthesis: {len(tts_res4.content)} bytes (audio/mpeg, ml-IN)")

# Step 5: Customer says "ശരി" in CART -> CONFIRM ORDER
print("\n--- STEP 5: CONFIRM ORDER -> BILL ---")
req5 = VoiceProcessIn(
    transcript="ശരി",
    current_state="CART",
    cart_items=current_cart
)
res5 = process_voice_state(req5, db)
print(f"Customer: 'ശരി'")
print(f"State: {req5.current_state} -> {res5.next_state}")
print(f"Action: {res5.action}")
print(f"Spoken: \"{res5.spoken_response}\"")
assert res5.action == "CONFIRM_ORDER"
assert res5.next_state == "BILL"
assert "ബിൽ" in res5.spoken_response or "ക്യു ആർ" in res5.spoken_response

# Verify TTS for final bill message
tts_res5 = client.post("/api/voice/tts", json={"text": res5.spoken_response, "language_code": "ml-IN"})
assert tts_res5.status_code == 200
assert tts_res5.headers["content-type"] == "audio/mpeg"
print(f"TTS Synthesis: {len(tts_res5.content)} bytes (audio/mpeg, ml-IN)")

print("\n" + "=" * 70)
print("SUCCESS: ALL 5 STEPS OF THE EXACT MALAYALAM CONVERSATION PASSED!")
print("=" * 70)
