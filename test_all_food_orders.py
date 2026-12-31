import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from backend.database.database import SessionLocal
from backend.models.models import Product
from backend.schemas.schemas import VoiceProcessIn
from backend.voice.state_machine import process_voice_state
from backend.voice.gemini_nlu import gemini_nlu

db = SessionLocal()

test_cases = [
    # 1. Product names direct
    "Pazham Pori", "Tea", "Coffee", "kaappi", "Mulaku Bajji", "Chicken Cutlet", "Paal Kappa and Fish Curry",
    "Ulli Vada", "Parippu Vada", "Medhu Vada", "Egg Bajji",
    
    # 2. Malayalam direct & with verbs
    "ചായ", "ഒരു ചായ", "ഒരു ചായ താ", "ഒരു ചായ തരൂ", "ചായ താ", "ചായ തരൂ", "ചായ വേണം", "ഒരു ചായ വേണം", "രണ്ട് ചായ", "രണ്ട് ചായ വേണം",
    "കാപ്പി", "ഒരു കാപ്പി", "ഒരു കാപ്പി താ", "ഒരു കാപ്പി തരൂ", "കാപ്പി താ", "കാപ്പി തരൂ", "കാപ്പി വേണം", "ഒരു കാപ്പി വേണം", "രണ്ട് കാപ്പി",
    "പഴംപൊരി", "ഒരു പഴംപൊരി", "രണ്ട് പഴംപൊരി", "പഴംപൊരി വേണം", "ഒരു പഴംപൊരി താ", "പഴംപൊരി തരൂ",
    "ഉള്ളിവട", "ഒരു ഉള്ളിവട", "ഉള്ളിവട വേണം", "ഉള്ളിവട തരൂ", "രണ്ട് ഉള്ളിവട",
    "പരിപ്പുവട", "ഒരു പരിപ്പുവട", "പരിപ്പുവട വേണം", "പരിപ്പുവട തരൂ", "രണ്ട് പരിപ്പുവട",
    "ഉഴുന്നുവട", "ഒരു ഉഴുന്നുവട", "ഉഴുന്നുവട വേണം", "ഉഴുന്നുവട തരൂ", "രണ്ട് ഉഴുന്നുവട", "മേദു വട", "മേടു വട",
    "മുളകുബജ്ജി", "മുളക് ബജ്ജി", "ഒരു മുളക് ബജ്ജി", "മുളക് ബജ്ജി വേണം", "മുളക് ബജ്ജി തരൂ", "3 മുളക് ബജ്ജി",
    "മുട്ടബജ്ജി", "മുട്ട ബജ്ജി", "ഒരു മുട്ട ബജ്ജി", "മുട്ട ബജ്ജി വേണം", "മുട്ട ബജ്ജി തരൂ",
    "ചിക്കൻ കട്ട്ലറ്റ്", "ഒരു ചിക്കൻ കട്ട്ലറ്റ്", "ചിക്കൻ കട്ട്ലറ്റ് വേണം", "ചിക്കൻ കട്ട്ലറ്റ് തരൂ",
    "പാൽ കപ്പയും മീൻ കറിയും", "കപ്പയും മീൻ കറിയും", "കപ്പ", "പാൽകപ്പ", "പാൽ കപ്പ",
    
    # 3. Manglish with and without verbs
    "oru chaya", "oru kaappi", "oru pazham pori", "oru ulli vada", "oru parippu vada", "oru uzhunnu vada", "oru mulaku bajji", "oru mutta bajji", "oru chicken cutlet", "paal kappa",
    "chaya venam", "kaappi venam", "pazhampori venam", "ulli vada venam", "parippuvada venam", "uzhunnu vada venam", "mulaku bajji venam", "mutta bajji venam", "chicken cutlet venam", "paal kappa venam",
    "chaya tharu", "kaappi tharu", "pazhampori tharu", "ulli vada tharu", "parippuvada tharu", "uzhunnu vada tharu", "mulaku bajji tharu", "chicken cutlet tharu",
    "randu chaya", "moonu kaappi", "naalu pazham pori", "anchu ulli vada", "2 chaya", "3 kaappi", "4 pazham pori", "5 ulli vada",
    
    # 4. English natural phrases
    "tea", "coffee", "banana fritter", "onion vada", "dal vada", "medu vada", "chilli bajji", "egg bajji", "chicken cutlet", "tapioca and fish curry",
    "i want tea", "give me coffee", "can i have pazham pori", "one chicken cutlet please", "two teas please", "three coffees please",
    "give me one tea", "give me tea", "i want coffee", "one coffee", "two coffees"
]

failed = []
passed = []

for text in test_cases:
    req = VoiceProcessIn(transcript=text, current_state="MENU", cart_items=[])
    res = process_voice_state(req, db)
    prod = res.matched_product.name if res.matched_product else "None"
    
    if res.intent == "unclear" or "മനസ്സിലായില്ല" in res.spoken_response or not res.matched_product:
        failed.append((text, res.intent, prod, res.spoken_response))
        print(f"[FAIL] \"{text}\" -> Intent: {res.intent}, Prod: {prod}, Spoken: {res.spoken_response}")
    else:
        passed.append((text, res.intent, prod, res.action))
        # print(f"[PASS] \"{text}\" -> Intent: {res.intent}, Prod: {prod}, Action: {res.action}")

print(f"\nRESULTS: Passed: {len(passed)}, Failed: {len(failed)}")
if failed:
    print("\nFAILURES:")
    for f in failed:
        print(f"  FAILED: \"{f[0]}\" -> Intent: {f[1]}, Prod: {f[2]}, Spoken: {f[3]}")
