import os
import sys

# Ensure UTF-8 output on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from backend.database.database import SessionLocal
from backend.schemas.schemas import VoiceProcessIn, VoiceCartItem
from backend.voice.state_machine import process_voice_state
from backend.voice.gemini_nlu import gemini_nlu

db = SessionLocal()
cart = [VoiceCartItem(product_id=7, product_name='Chicken Cutlet', quantity=1, unit_price=25, unit='piece')]

total_passed = 0
total_tests = 0

print("==================================================")
print("TEST GROUP A — NATURAL FINISH ORDERING (ASKING_ANYTHING_ELSE)")
print("==================================================")
test_group_a = [
    # 16 specifically required test phrases
    ("മതി", "finish_ordering", "PROCEED_CART", "CART"),
    ("അത്രയും മതി", "finish_ordering", "PROCEED_CART", "CART"),
    ("അത്ര മതി", "finish_ordering", "PROCEED_CART", "CART"),
    ("വേണ്ട", "finish_ordering", "PROCEED_CART", "CART"),
    ("വേണ്ടാ", "finish_ordering", "PROCEED_CART", "CART"),
    ("ഒന്നും വേണ്ട", "finish_ordering", "PROCEED_CART", "CART"),
    ("ഇനി വേണ്ട", "finish_ordering", "PROCEED_CART", "CART"),
    ("mathi", "finish_ordering", "PROCEED_CART", "CART"),
    ("athrayum mathi", "finish_ordering", "PROCEED_CART", "CART"),
    ("athra mathi", "finish_ordering", "PROCEED_CART", "CART"),
    ("venda", "finish_ordering", "PROCEED_CART", "CART"),
    ("vendaa", "finish_ordering", "PROCEED_CART", "CART"),
    ("onnum venda", "finish_ordering", "PROCEED_CART", "CART"),
    ("ini venda", "finish_ordering", "PROCEED_CART", "CART"),
    ("order cheyyuka", "finish_ordering", "PROCEED_CART", "CART"),
    ("order cheyyam", "finish_ordering", "PROCEED_CART", "CART"),
    # Additional natural Malayalam & Manglish variations
    ("Mathi", "finish_ordering", "PROCEED_CART", "CART"),
    ("maathi", "finish_ordering", "PROCEED_CART", "CART"),
    ("vendaa mathi", "finish_ordering", "PROCEED_CART", "CART"),
    ("order cheyyu", "finish_ordering", "PROCEED_CART", "CART"),
    ("order cheyyanam", "finish_ordering", "PROCEED_CART", "CART"),
    ("order place cheyyuka", "finish_ordering", "PROCEED_CART", "CART"),
    ("order place cheyyam", "finish_ordering", "PROCEED_CART", "CART"),
    ("ഓർഡർ ചെയ്യുക", "finish_ordering", "PROCEED_CART", "CART"),
    ("ഓർഡർ ചെയ്യാം", "finish_ordering", "PROCEED_CART", "CART"),
    ("ഓർഡർ ചെയ്യൂ", "finish_ordering", "PROCEED_CART", "CART"),
    ("ഓർഡർ ചെയ്യണം", "finish_ordering", "PROCEED_CART", "CART"),
    ("വേണ്ട, അത്ര മതി", "finish_ordering", "PROCEED_CART", "CART"),
    ("വേണ്ട നന്ദി", "finish_ordering", "PROCEED_CART", "CART"),
    ("vendam", "finish_ordering", "PROCEED_CART", "CART"),
    ("no", "finish_ordering", "PROCEED_CART", "CART"),
    ("no thanks", "finish_ordering", "PROCEED_CART", "CART"),
    ("nothing else", "finish_ordering", "PROCEED_CART", "CART"),
    ("that's all", "finish_ordering", "PROCEED_CART", "CART"),
    ("that's everything", "finish_ordering", "PROCEED_CART", "CART"),
    ("I'm done", "finish_ordering", "PROCEED_CART", "CART"),
    ("no more", "finish_ordering", "PROCEED_CART", "CART"),
]

passed_a = 0
for text, exp_intent, exp_action, exp_state in test_group_a:
    req = VoiceProcessIn(transcript=text, current_state='ASKING_ANYTHING_ELSE', cart_items=cart)
    res = process_voice_state(req, db)
    ok = (res.intent == exp_intent and res.action == exp_action and res.next_state == exp_state)
    status = "PASS" if ok else "FAIL"
    if ok:
        passed_a += 1
    print(f"[{status}] '{text}' -> Intent: {res.intent}, Action: {res.action}, NextState: {res.next_state}")

print(f"Group A Passed: {passed_a}/{len(test_group_a)}")
total_passed += passed_a
total_tests += len(test_group_a)

print("\n==================================================")
print("TEST GROUP A2 — CONTEXTUAL REJECTIONS (Must NOT finish entire order)")
print("==================================================")
test_group_a2 = [
    ("ചായ വേണ്ട, കാപ്പി വേണം", "select_product", "Coffee", None),
    ("ഫ്രൈസ് വേണ്ട, ഒരു ചായ വേണം", "select_product", "Tea", 1),
    ("ഫ്രൈസ് വേണ്ട, ചായ വേണം", "select_product", "Tea", None),
]

passed_a2 = 0
for text, exp_intent, exp_prod, exp_qty in test_group_a2:
    req = VoiceProcessIn(transcript=text, current_state='ASKING_ANYTHING_ELSE', cart_items=cart)
    res = process_voice_state(req, db)
    prod_name = res.matched_product.name if res.matched_product else None
    not_finish = (res.intent != "finish_ordering" and res.action != "PROCEED_CART")
    prod_ok = (prod_name == exp_prod)
    qty_ok = (exp_qty is None or res.quantity == exp_qty)
    ok = not_finish and prod_ok and qty_ok
    status = "PASS" if ok else "FAIL"
    if ok:
        passed_a2 += 1
    print(f"[{status}] '{text}' -> Intent: {res.intent}, Prod: {prod_name}, Action: {res.action}, NextState: {res.next_state}")

print(f"Group A2 Passed: {passed_a2}/{len(test_group_a2)}")
total_passed += passed_a2
total_tests += len(test_group_a2)

print("\n==================================================")
print("TEST GROUP A3 — QUESTIONS IN ASKING_ANYTHING_ELSE (Must NOT finish order)")
print("==================================================")
test_group_a3 = [
    ("എന്തൊക്കെയുണ്ട്?", "ask_menu", None),
    ("മെനുവിൽ എന്തുണ്ട്?", "ask_menu", None),
    ("ചായ എത്രയാണ്?", "ask_product_price", "Tea"),
    ("ഉഴുന്നുവട ഉണ്ടോ?", "ask_product_availability", "Medhu Vada"),
]

passed_a3 = 0
for text, exp_intent, exp_prod in test_group_a3:
    req = VoiceProcessIn(transcript=text, current_state='ASKING_ANYTHING_ELSE', cart_items=cart)
    res = process_voice_state(req, db)
    prod_name = res.matched_product.name if res.matched_product else None
    not_finish = (res.intent != "finish_ordering" and res.action != "PROCEED_CART")
    intent_ok = (res.intent in [exp_intent, "ask_product_info"])
    prod_ok = (exp_prod is None or prod_name == exp_prod)
    ok = not_finish and intent_ok and prod_ok
    status = "PASS" if ok else "FAIL"
    if ok:
        passed_a3 += 1
    print(f"[{status}] '{text}' -> Intent: {res.intent}, Prod: {prod_name}, Action: {res.action}, NextState: {res.next_state}")

print(f"Group A3 Passed: {passed_a3}/{len(test_group_a3)}")
total_passed += passed_a3
total_tests += len(test_group_a3)

print("\n==================================================")
print("TEST GROUP B — MEDHU VADA")
print("==================================================")
test_group_b = [
    ("Medhu Vada", "Medhu Vada", None),
    ("Medu Vada", "Medhu Vada", None),
    ("Medhuvada", "Medhu Vada", None),
    ("Uzhunnu Vada", "Medhu Vada", None),
    ("Uzhunnuvada", "Medhu Vada", None),
    ("ഉഴുന്നുവട", "Medhu Vada", None),
    ("ഉഴുന്ന് വട", "Medhu Vada", None),
    ("ഉഴുന്നുവട വേണം", "Medhu Vada", None),
    ("രണ്ട് ഉഴുന്നുവട വേണം", "Medhu Vada", 2),
    ("randu uzhunnu vada venam", "Medhu Vada", 2),
    ("oru medhu vada", "Medhu Vada", 1),
    ("moonnu medhu vada", "Medhu Vada", 3),
    ("Uzhunnu", "Medhu Vada", None),
    ("മേദു വട", "Medhu Vada", None),
    ("മേടു വട", "Medhu Vada", None),
    ("medu vada venam", "Medhu Vada", None),
    ("medhuvada venam", "Medhu Vada", None),
    ("moonu uzhunnu vada", "Medhu Vada", 3),
]

passed_b = 0
for text, exp_prod, exp_qty in test_group_b:
    req = VoiceProcessIn(transcript=text, current_state='MENU', cart_items=[])
    res = process_voice_state(req, db)
    prod_name = res.matched_product.name if res.matched_product else None
    qty_matched = res.quantity
    ok_prod = (prod_name == exp_prod)
    ok_qty = (exp_qty is None and res.action == "SELECT_PRODUCT" and res.next_state == "ASKING_QUANTITY") or (exp_qty is not None and qty_matched == exp_qty and res.action == "ADD_ITEM")
    ok = ok_prod and ok_qty
    status = "PASS" if ok else "FAIL"
    if ok:
        passed_b += 1
    print(f"[{status}] '{text}' -> Prod: {prod_name} (exp: {exp_prod}), Qty: {qty_matched} (exp: {exp_qty}), Action: {res.action}, NextState: {res.next_state}")

print(f"Group B Passed: {passed_b}/{len(test_group_b)}")
total_passed += passed_b
total_tests += len(test_group_b)

print("\n==================================================")
print("TEST GROUP C — QUESTIONS")
print("==================================================")
test_group_c = [
    ("ഉഴുന്നുവട എത്ര രൂപയാണ്?", "ask_product_price", "Medhu Vada"),
    ("Medhu Vada price?", "ask_product_price", "Medhu Vada"),
    ("ഉഴുന്നുവട ഉണ്ടോ?", "ask_product_availability", "Medhu Vada"),
]

passed_c = 0
for text, exp_intent, exp_prod in test_group_c:
    req = VoiceProcessIn(transcript=text, current_state='MENU', cart_items=[])
    res = process_voice_state(req, db)
    prod_name = res.matched_product.name if res.matched_product else None
    ok = (res.intent in [exp_intent, "ask_product_info"] and prod_name == exp_prod and res.action == "STAY")
    status = "PASS" if ok else "FAIL"
    if ok:
        passed_c += 1
    print(f"[{status}] '{text}' -> Intent: {res.intent} (exp: {exp_intent}), Prod: {prod_name}, Action: {res.action}")

print(f"Group C Passed: {passed_c}/{len(test_group_c)}")
total_passed += passed_c
total_tests += len(test_group_c)

print("\n==================================================")
print("TEST GROUP D — CONTEXT")
print("==================================================")
# Step 1: Customer: "ഉഴുന്നുവട വേണം" in MENU -> select_product -> ASKING_QUANTITY screen
req_d1 = VoiceProcessIn(transcript="ഉഴുന്നുവട വേണം", current_state='MENU', cart_items=[])
res_d1 = process_voice_state(req_d1, db)
ok_d1 = (res_d1.intent == "select_product" and res_d1.action == "SELECT_PRODUCT" and res_d1.next_state == "ASKING_QUANTITY" and res_d1.matched_product.name == "Medhu Vada")
print(f"Step 1: 'ഉഴുന്നുവട വേണം' -> [{'PASS' if ok_d1 else 'FAIL'}] Intent: {res_d1.intent}, Action: {res_d1.action}, Next: {res_d1.next_state}, Prod: {res_d1.matched_product.name if res_d1.matched_product else None}")

# Step 2: System: "How many Medhu Vada would you like?" -> Customer: "രണ്ട്" in ASKING_QUANTITY
req_d2 = VoiceProcessIn(transcript="രണ്ട്", current_state='ASKING_QUANTITY', selected_product_id=4, cart_items=[])
res_d2 = process_voice_state(req_d2, db)
ok_d2 = (res_d2.intent == "set_quantity" and res_d2.quantity == 2 and res_d2.action == "ADD_ITEM" and res_d2.next_state == "ASKING_ANYTHING_ELSE")
print(f"Step 2: 'രണ്ട്' (in ASKING_QUANTITY with Medhu Vada) -> [{'PASS' if ok_d2 else 'FAIL'}] Intent: {res_d2.intent}, Qty: {res_d2.quantity}, Action: {res_d2.action}, Next: {res_d2.next_state}")

# Step 3: System: "Would you like anything else?" -> Customer: "വേണ്ട" in ASKING_ANYTHING_ELSE
req_d3 = VoiceProcessIn(transcript="വേണ്ട", current_state='ASKING_ANYTHING_ELSE', cart_items=[VoiceCartItem(product_id=4, product_name='Medhu Vada', quantity=2, unit_price=10, unit='piece')])
res_d3 = process_voice_state(req_d3, db)
ok_d3 = (res_d3.intent == "finish_ordering" and res_d3.action == "PROCEED_CART" and res_d3.next_state == "CART")
print(f"Step 3: 'വേണ്ട' (in ASKING_ANYTHING_ELSE with cart) -> [{'PASS' if ok_d3 else 'FAIL'}] Intent: {res_d3.intent}, Action: {res_d3.action}, Next: {res_d3.next_state}")

passed_d = sum([1 if x else 0 for x in [ok_d1, ok_d2, ok_d3]])
print(f"Group D Passed: {passed_d}/3")
total_passed += passed_d
total_tests += 3

print("\n==================================================")
print("TEST GROUP E — MIXED LANGUAGE")
print("==================================================")
test_group_e = [
    ("randu ഉഴുന്നുവട വേണം", "Medhu Vada", 2, "ADD_ITEM"),
    ("oru medhu vada വേണം", "Medhu Vada", 1, "ADD_ITEM"),
    ("രണ്ട് medhu vada", "Medhu Vada", 2, "ADD_ITEM"),
    ("medhu vada venam", "Medhu Vada", None, "SELECT_PRODUCT"),
]

passed_e = 0
for text, exp_prod, exp_qty, exp_action in test_group_e:
    req = VoiceProcessIn(transcript=text, current_state='MENU', cart_items=[])
    res = process_voice_state(req, db)
    prod_name = res.matched_product.name if res.matched_product else None
    qty_matched = res.quantity
    ok_prod = (prod_name == exp_prod)
    ok_qty = (exp_qty is None and res.action == "SELECT_PRODUCT") or (exp_qty is not None and qty_matched == exp_qty and res.action == exp_action)
    ok = ok_prod and ok_qty
    status = "PASS" if ok else "FAIL"
    if ok:
        passed_e += 1
    print(f"[{status}] '{text}' -> Prod: {prod_name} (exp: {exp_prod}), Qty: {qty_matched} (exp: {exp_qty}), Action: {res.action} (exp: {exp_action}), NextState: {res.next_state}")

print(f"Group E Passed: {passed_e}/{len(test_group_e)}")
total_passed += passed_e
total_tests += len(test_group_e)

print("\n==================================================")
print(f"TOTAL USER-REQUIREMENT TESTS PASSED: {total_passed}/{total_tests}")
print("==================================================")
