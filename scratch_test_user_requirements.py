import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
from backend.database.database import SessionLocal
from backend.models.models import Product
from backend.schemas.schemas import VoiceProcessIn, VoiceCartItem
from backend.voice.state_machine import process_voice_state
from backend.voice.gemini_nlu import gemini_nlu, extract_malayalam_quantity

db = SessionLocal()
cart = [VoiceCartItem(product_id=1, product_name='Tea', quantity=1, unit_price=10, unit='cup')]

print("==================================================")
print("TEST GROUP A — ANYTHING ELSE")
print("==================================================")
group_a = [
    "വേണ്ട", "വേണ്ടാ", "വേണ്ട, അത്ര മതി", "ഇനി വേണ്ട", "ഒന്നും വേണ്ട", "മതി", "അത്ര മതി",
    "വേണ്ട നന്ദി", "Venda", "vendaa", "onnum venda", "ini venda", "athra mathi", "vendam",
    "vendaa mathi", "no", "no thanks", "nothing else", "that's all", "that's everything",
    "I'm done", "no more"
]

passed_a = 0
for phrase in group_a:
    req = VoiceProcessIn(transcript=phrase, current_state="ASKING_ANYTHING_ELSE", cart_items=cart)
    res = process_voice_state(req, db)
    ok = (res.intent == "finish_ordering" and res.action == "PROCEED_CART" and res.next_state == "CART")
    if ok:
        passed_a += 1
        print(f"PASS: '{phrase}' -> {res.intent} ({res.action}, {res.next_state})")
    else:
        print(f"FAIL: '{phrase}' -> intent={res.intent}, action={res.action}, next_state={res.next_state}")

print(f"Group A Total: {passed_a}/{len(group_a)}")

print("\n==================================================")
print("TEST GROUP B — MEDHU VADA")
print("==================================================")
group_b = [
    ("Medhu Vada", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
    ("Medu Vada", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
    ("Medhuvada", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
    ("Uzhunnu Vada", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
    ("Uzhunnuvada", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
    ("ഉഴുന്നുവട", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
    ("ഉഴുന്ന് വട", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
    ("ഉഴുന്നുവട വേണം", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
    ("ഉഴുന്ന് വട വേണം", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
    ("ഉഴുന്നുവട തരാമോ", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
    ("ഉഴുന്ന് വട തരാമോ", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
    ("മേദു വട", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
    ("മേടു വട", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
    ("uzhunnu vada", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
    ("uzhunnu vada venam", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
    ("medhu vada venam", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
    ("medu vada venam", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
    ("medhuvada venam", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
    ("രണ്ട് ഉഴുന്നുവട വേണം", 2, "ADD_ITEM", "ASKING_ANYTHING_ELSE"),
    ("മൂന്ന് ഉഴുന്നുവട", 3, "ADD_ITEM", "ASKING_ANYTHING_ELSE"),
    ("രണ്ട് ഉഴുന്നുവട", 2, "ADD_ITEM", "ASKING_ANYTHING_ELSE"),
    ("randu uzhunnu vada venam", 2, "ADD_ITEM", "ASKING_ANYTHING_ELSE"),
    ("randu uzhunnu vada", 2, "ADD_ITEM", "ASKING_ANYTHING_ELSE"),
    ("moonu uzhunnu vada", 3, "ADD_ITEM", "ASKING_ANYTHING_ELSE"),
    ("oru medhu vada", 1, "ADD_ITEM", "ASKING_ANYTHING_ELSE"),
    ("moonnu medhu vada", 3, "ADD_ITEM", "ASKING_ANYTHING_ELSE"),
]

passed_b = 0
for phrase, exp_qty, exp_action, exp_state in group_b:
    req = VoiceProcessIn(transcript=phrase, current_state="MENU", cart_items=[])
    res = process_voice_state(req, db)
    prod_match = res.matched_product and res.matched_product.name == "Medhu Vada"
    qty_match = (res.quantity == exp_qty) if exp_qty is not None else (res.quantity is None)
    action_match = (res.action == exp_action)
    state_match = (res.next_state == exp_state)
    
    ok = prod_match and qty_match and action_match and state_match
    if ok:
        passed_b += 1
        print(f"PASS: '{phrase}' -> Medhu Vada x {res.quantity} ({res.action}, {res.next_state})")
    else:
        prod_name = res.matched_product.name if res.matched_product else "None"
        print(f"FAIL: '{phrase}' -> prod={prod_name} (exp Medhu Vada), qty={res.quantity} (exp {exp_qty}), action={res.action} (exp {exp_action}), next_state={res.next_state} (exp {exp_state})")

print(f"Group B Total: {passed_b}/{len(group_b)}")

print("\n==================================================")
print("TEST GROUP C — QUESTIONS")
print("==================================================")
group_c = [
    ("ഉഴുന്നുവട എത്ര രൂപയാണ്?", "ask_product_price", "STAY"),
    ("Medhu Vada price?", "ask_product_price", "STAY"),
    ("ഉഴുന്നുവട ഉണ്ടോ?", "ask_product_availability", "STAY"),
]

passed_c = 0
for phrase, exp_intent, exp_action in group_c:
    req = VoiceProcessIn(transcript=phrase, current_state="MENU", cart_items=[])
    res = process_voice_state(req, db)
    prod_match = res.matched_product and res.matched_product.name == "Medhu Vada"
    intent_match = (res.intent == exp_intent)
    action_match = (res.action == exp_action)
    ok = prod_match and intent_match and action_match
    if ok:
        passed_c += 1
        print(f"PASS: '{phrase}' -> {res.intent} on Medhu Vada ({res.action})")
    else:
        prod_name = res.matched_product.name if res.matched_product else "None"
        print(f"FAIL: '{phrase}' -> prod={prod_name}, intent={res.intent} (exp {exp_intent}), action={res.action} (exp {exp_action})")

print(f"Group C Total: {passed_c}/{len(group_c)}")

print("\n==================================================")
print("TEST GROUP D — CONTEXT")
print("==================================================")
# 1. Select product -> ASKING_QUANTITY
req1 = VoiceProcessIn(transcript="ഉഴുന്നുവട വേണം", current_state="MENU", cart_items=[])
res1 = process_voice_state(req1, db)
step1_ok = (res1.action == "SELECT_PRODUCT" and res1.next_state == "ASKING_QUANTITY" and res1.matched_product and res1.matched_product.name == "Medhu Vada")
print(f"Step 1 (Menu -> 'ഉഴുന്നുവട വേണം'): {'PASS' if step1_ok else 'FAIL'}")

# 2. In ASKING_QUANTITY, user says "രണ്ട്"
medhu_prod = db.query(Product).filter(Product.name == "Medhu Vada").first()
req2 = VoiceProcessIn(transcript="രണ്ട്", current_state="ASKING_QUANTITY", selected_product_id=medhu_prod.id, cart_items=[])
res2 = process_voice_state(req2, db)
step2_ok = (res2.action == "ADD_ITEM" and res2.quantity == 2 and res2.next_state == "ASKING_ANYTHING_ELSE" and res2.matched_product and res2.matched_product.name == "Medhu Vada")
print(f"Step 2 (ASKING_QUANTITY -> 'രണ്ട്'): {'PASS' if step2_ok else 'FAIL'}")

# 3. In ASKING_ANYTHING_ELSE, user says "വേണ്ട"
cart_d = [VoiceCartItem(product_id=medhu_prod.id, product_name="Medhu Vada", quantity=2, unit_price=medhu_prod.price, unit="piece")]
req3 = VoiceProcessIn(transcript="വേണ്ട", current_state="ASKING_ANYTHING_ELSE", cart_items=cart_d)
res3 = process_voice_state(req3, db)
step3_ok = (res3.action == "PROCEED_CART" and res3.next_state == "CART" and res3.intent == "finish_ordering")
print(f"Step 3 (ASKING_ANYTHING_ELSE -> 'വേണ്ട'): {'PASS' if step3_ok else 'FAIL'}")

print(f"Group D Total: {int(step1_ok) + int(step2_ok) + int(step3_ok)}/3")

print("\n==================================================")
print("TEST GROUP E — MIXED LANGUAGE")
print("==================================================")
group_e = [
    ("randu ഉഴുന്നുവട വേണം", 2, "ADD_ITEM", "ASKING_ANYTHING_ELSE"),
    ("oru medhu vada വേണം", 1, "ADD_ITEM", "ASKING_ANYTHING_ELSE"),
    ("രണ്ട് medhu vada", 2, "ADD_ITEM", "ASKING_ANYTHING_ELSE"),
    ("medhu vada venam", None, "SELECT_PRODUCT", "ASKING_QUANTITY"),
]

passed_e = 0
for phrase, exp_qty, exp_action, exp_state in group_e:
    req = VoiceProcessIn(transcript=phrase, current_state="MENU", cart_items=[])
    res = process_voice_state(req, db)
    prod_match = res.matched_product and res.matched_product.name == "Medhu Vada"
    qty_match = (res.quantity == exp_qty) if exp_qty is not None else (res.quantity is None)
    action_match = (res.action == exp_action)
    state_match = (res.next_state == exp_state)
    ok = prod_match and qty_match and action_match and state_match
    if ok:
        passed_e += 1
        print(f"PASS: '{phrase}' -> Medhu Vada x {res.quantity} ({res.action}, {res.next_state})")
    else:
        prod_name = res.matched_product.name if res.matched_product else "None"
        print(f"FAIL: '{phrase}' -> prod={prod_name}, qty={res.quantity} (exp {exp_qty}), action={res.action} (exp {exp_action}), next_state={res.next_state} (exp {exp_state})")

print(f"Group E Total: {passed_e}/{len(group_e)}")

print("\n==================================================")
print("TEST CONTEXTUAL REJECTION (Not finish_ordering)")
print("==================================================")
# "ചായ വേണ്ട, കാപ്പി വേണം"
req_reject = VoiceProcessIn(transcript="ചായ വേണ്ട, കാപ്പി വേണം", current_state="MENU", cart_items=[])
res_reject = process_voice_state(req_reject, db)
print(f"'ചായ വേണ്ട, കാപ്പി വേണം' -> intent={res_reject.intent}, action={res_reject.action}, matched_prod={res_reject.matched_product.name if res_reject.matched_product else None}")

# "അതെ, രണ്ട് ഉഴുന്നുവട കൂടി വേണം" in ASKING_ANYTHING_ELSE
req_more = VoiceProcessIn(transcript="അതെ, രണ്ട് ഉഴുന്നുവട കൂടി വേണം", current_state="ASKING_ANYTHING_ELSE", cart_items=cart)
res_more = process_voice_state(req_more, db)
print(f"'അതെ, രണ്ട് ഉഴുന്നുവട കൂടി വേണം' in ASKING_ANYTHING_ELSE -> intent={res_more.intent}, action={res_more.action}, matched_prod={res_more.matched_product.name if res_more.matched_product else None}, qty={res_more.quantity}")
