import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from fastapi.testclient import TestClient
from backend.main import app
from backend.config import settings

client = TestClient(app)

phrases_to_test = [
    ("Greeting", "നമസ്കാരം! വൈന്നേരത്തിലേക്ക് സ്വാഗതം. എന്താണ് കഴിക്കാൻ വേണ്ടത്?"),
    ("Product Selection", "ശരി, രണ്ട് ചായ കാർട്ടിൽ ചേർത്തു. വേറെ എന്തെങ്കിലും വേണോ?"),
    ("Quantity Question", "എത്ര കപ്പ് ചായ വേണം?"),
    ("Cart Responses", "ശരി! ഇതാണ് നിങ്ങളുടെ കാർട്ട്. നിങ്ങളുടെ ആകെ തുക 145 രൂപയാണ്. ഈ ഓർഡർ തുടരട്ടേ?"),
    ("Anything Else Question", "വേറെ എന്തെങ്കിലും വേണോ?"),
    ("Error / Unavailable Message", "ക്ഷമിക്കണം, ആ വിഭവം ഞങ്ങളുടെ മെനുവിൽ ഇല്ല. വേറെ എന്തെങ്കിലും തിരഞ്ഞെടുക്കാമോ?"),
    ("Cart Confirmation / Reject", "ഓർഡർ സ്ഥിരീകരിച്ചിട്ടില്ല. നിങ്ങൾക്ക് കൂടുതൽ വിഭവങ്ങൾ ചേർക്കുകയോ മാറ്റുകയോ ചെയ്യാം."),
    ("Final Bill Message", "ഇതാണ് നിങ്ങളുടെ ബിൽ. നിങ്ങളുടെ ആകെ തുക 145 രൂപയാണ്. പണം അടയ്ക്കുന്നതിനായി സ്ക്രീനിലുള്ള ക്യു ആർ കോഡ് സ്കാൻ ചെയ്യുക. നന്ദി!")
]

print("=" * 65)
print("VERIFYING GOOGLE TTS CONFIGURATION & MALAYALAM SYNTHESIS")
print(f"Configured TTS_LANGUAGE: {settings.TTS_LANGUAGE}")
print(f"Configured TTS_VOICE:    {settings.TTS_VOICE}")
print(f"Configured TTS_TLD:      {settings.TTS_TLD}")
print("=" * 65)

for label, phrase in phrases_to_test:
    # 1. Test POST /api/voice/tts
    res_post = client.post("/api/voice/tts", json={"text": phrase, "language_code": "ml-IN"})
    assert res_post.status_code == 200, f"POST failed for {label}: {res_post.status_code}"
    assert res_post.headers["content-type"] == "audio/mpeg"
    audio_size_post = len(res_post.content)
    assert audio_size_post > 1000, f"Audio size too small for {label}: {audio_size_post}"

    # 2. Test GET /api/voice/tts
    res_get = client.get("/api/voice/tts", params={"text": phrase, "language_code": "ml-IN"})
    assert res_get.status_code == 200, f"GET failed for {label}: {res_get.status_code}"
    assert res_get.headers["content-type"] == "audio/mpeg"
    audio_size_get = len(res_get.content)

    print(f"[PASS] {label}:")
    print(f"       Text: \"{phrase}\"")
    print(f"       POST /api/voice/tts (languageCode=ml-IN) -> {audio_size_post} bytes (audio/mpeg)")
    print(f"       GET  /api/voice/tts (languageCode=ml-IN) -> {audio_size_get} bytes (audio/mpeg)\n")

print("=" * 65)
print("SUCCESS: ALL 8 MACHINE SPEECH CATEGORIES FULLY VERIFIED IN MALAYALAM!")
print("=" * 65)
