import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
import urllib.request
import json

base_url = "http://127.0.0.1:8000/api"

print("=" * 65)
print("LIVE HTTP TESTING AGAINST RUNNING UVICORN BACKEND")
print("=" * 65)

# 1. Live TTS synthesis test with Malayalam greeting
tts_payload = json.dumps({
    "text": "നമസ്കാരം! വൈന്നേരത്തിലേക്ക് സ്വാഗതം. എന്താണ് കഴിക്കാൻ വേണ്ടത്?",
    "language_code": "ml-IN"
}).encode("utf-8")

req = urllib.request.Request(f"{base_url}/voice/tts", data=tts_payload, headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req) as resp:
    audio_data = resp.read()
    print(f"[LIVE TTS PASS] Status: {resp.status}, Content-Type: {resp.headers.get('Content-Type')}, Size: {len(audio_data)} bytes")
    assert resp.status == 200
    assert len(audio_data) > 1000

# 2. Live voice process test (WELCOME greeting)
proc_payload = json.dumps({
    "transcript": "നമസ്കാരം",
    "current_state": "WELCOME",
    "cart_items": []
}).encode("utf-8")

req2 = urllib.request.Request(f"{base_url}/voice/process", data=proc_payload, headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req2) as resp2:
    data = json.loads(resp2.read().decode("utf-8"))
    print(f"[LIVE PROCESS PASS] State: {data['next_state']}, Spoken: \"{data['spoken_response']}\"")
    assert data["next_state"] == "MENU"
    assert "നമസ്കാരം" in data["spoken_response"]

# 3. Live voice process test (Product selection without quantity -> ASKING_QUANTITY)
proc_payload3 = json.dumps({
    "transcript": "പഴംപൊരി വേണം",
    "current_state": "MENU",
    "cart_items": []
}).encode("utf-8")

req3 = urllib.request.Request(f"{base_url}/voice/process", data=proc_payload3, headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req3) as resp3:
    data3 = json.loads(resp3.read().decode("utf-8"))
    print(f"[LIVE PROCESS PASS] Action: {data3['action']}, State: {data3['next_state']}, Spoken: \"{data3['spoken_response']}\"")
    assert data3["action"] == "SELECT_PRODUCT"
    assert "എത്ര" in data3["spoken_response"]

print("=" * 65)
print("LIVE SERVER TESTS ALL PASSED!")
print("=" * 65)
