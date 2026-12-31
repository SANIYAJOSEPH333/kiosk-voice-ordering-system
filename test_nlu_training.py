import sys
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from backend.database.database import SessionLocal
from backend.voice.state_machine import process_voice_state
from backend.schemas.schemas import VoiceProcessIn, VoiceCartItem
from backend.voice.nlu import match_product

def run_training_tests():
    db = SessionLocal()
    try:
        test_cases = [
            # 1. Tea Variations (English, Manglish, Malayalam, Numbers, Pronouns, Carrier Phrases)
            ("2 tea", "Tea", 2, "ADD_ITEM"),
            ("two tea", "Tea", 2, "ADD_ITEM"),
            ("one tea", "Tea", 1, "ADD_ITEM"),
            ("i want 2 tea", "Tea", 2, "ADD_ITEM"),
            ("give me 3 cups of tea", "Tea", 3, "ADD_ITEM"),
            ("hot tea", "Tea", None, "SELECT_PRODUCT"),
            ("a cup of tea", "Tea", 1, "ADD_ITEM"),
            ("can i have two teas", "Tea", 2, "ADD_ITEM"),
            ("give 1 chai", "Tea", 1, "ADD_ITEM"),
            ("two chaya please", "Tea", 2, "ADD_ITEM"),
            ("tea 2", "Tea", 2, "ADD_ITEM"),
            ("tea two", "Tea", 2, "ADD_ITEM"),
            ("oru tea", "Tea", 1, "ADD_ITEM"),
            ("randu tea venam", "Tea", 2, "ADD_ITEM"),
            ("enikku tea venam", "Tea", None, "SELECT_PRODUCT"),
            ("the tea please", "Tea", None, "SELECT_PRODUCT"),
            ("ഒരു ചായ", "Tea", 1, "ADD_ITEM"),
            ("രണ്ട് ചായ", "Tea", 2, "ADD_ITEM"),

            # 2. Coffee Variations
            ("two coffees", "Coffee", 2, "ADD_ITEM"),
            ("1 filter coffee", "Coffee", 1, "ADD_ITEM"),
            ("give me one coffee", "Coffee", 1, "ADD_ITEM"),
            ("i'll have 2 coffees", "Coffee", 2, "ADD_ITEM"),
            ("three cups of coffee", "Coffee", 3, "ADD_ITEM"),
            ("coffee", "Coffee", None, "SELECT_PRODUCT"),
            ("kaapi 1", "Coffee", 1, "ADD_ITEM"),
            ("two south indian filter coffee", "Coffee", 2, "ADD_ITEM"),
            ("oru coffee tharuvo", "Coffee", 1, "ADD_ITEM"),
            ("randu kaapi", "Coffee", 2, "ADD_ITEM"),
            ("the coffee please", "Coffee", None, "SELECT_PRODUCT"),
            ("കാപ്പി", "Coffee", None, "SELECT_PRODUCT"),

            # 3. Pazham Pori Variations (Banana concept, Pronouns, Manglish, STT variants)
            ("pazham pori", "Pazham Pori", None, "SELECT_PRODUCT"),
            ("2 pazham pori", "Pazham Pori", 2, "ADD_ITEM"),
            ("banana fritters", "Pazham Pori", None, "SELECT_PRODUCT"),
            ("two banana fritters", "Pazham Pori", 2, "ADD_ITEM"),
            ("ethakka appam", "Pazham Pori", None, "SELECT_PRODUCT"),
            ("give me 3 banana fritters", "Pazham Pori", 3, "ADD_ITEM"),
            ("pazhampori 1", "Pazham Pori", 1, "ADD_ITEM"),
            ("one plate pazham pori", "Pazham Pori", 1, "ADD_ITEM"),
            ("enikku pazham pori venam", "Pazham Pori", None, "SELECT_PRODUCT"),
            ("pazham pori tharuvo", "Pazham Pori", None, "SELECT_PRODUCT"),
            ("pazham puri", "Pazham Pori", None, "SELECT_PRODUCT"),
            ("moonu pazham pori", "Pazham Pori", 3, "ADD_ITEM"),
            ("naalu pazham pori", "Pazham Pori", 4, "ADD_ITEM"),
            ("something made from banana", "Pazham Pori", None, "SELECT_PRODUCT"),
            ("the banana one", "Pazham Pori", None, "SELECT_PRODUCT"),
            ("give me the banana one", "Pazham Pori", None, "SELECT_PRODUCT"),
            ("that banana snack", "Pazham Pori", None, "SELECT_PRODUCT"),
            ("bayampuri", "Pazham Pori", None, "SELECT_PRODUCT"),
            ("പഴംപൊരി", "Pazham Pori", None, "SELECT_PRODUCT"),

            # 4. Chicken Cutlet Variations (Meat concept, Pronouns, STT variants)
            ("chicken cutlet", "Chicken Cutlet", None, "SELECT_PRODUCT"),
            ("2 chicken cutlets", "Chicken Cutlet", 2, "ADD_ITEM"),
            ("one cutlet please", "Chicken Cutlet", 1, "ADD_ITEM"),
            ("3 chicken cutlets", "Chicken Cutlet", 3, "ADD_ITEM"),
            ("give me a chicken cutlet", "Chicken Cutlet", 1, "ADD_ITEM"),
            ("crispy chicken cutlet", "Chicken Cutlet", None, "SELECT_PRODUCT"),
            ("chicken cutter", "Chicken Cutlet", None, "SELECT_PRODUCT"),
            ("chicken cutlet venam", "Chicken Cutlet", None, "SELECT_PRODUCT"),
            ("moonnu chicken cutlet", "Chicken Cutlet", 3, "ADD_ITEM"),
            ("something with chicken", "Chicken Cutlet", None, "SELECT_PRODUCT"),
            ("the chicken one", "Chicken Cutlet", None, "SELECT_PRODUCT"),
            ("the meat snack", "Chicken Cutlet", None, "SELECT_PRODUCT"),
            ("the non veg snack", "Chicken Cutlet", None, "SELECT_PRODUCT"),
            ("chicken kadlet", "Chicken Cutlet", None, "SELECT_PRODUCT"),
            ("ചിക്കൻ കട്ട്ലറ്റ്", "Chicken Cutlet", None, "SELECT_PRODUCT"),

            # 5. Ulli Vada Variations (Onion concept, Pronouns, STT variants)
            ("ulli vada", "Ulli Vada", None, "SELECT_PRODUCT"),
            ("3 onion vadas", "Ulli Vada", 3, "ADD_ITEM"),
            ("two ulli vada", "Ulli Vada", 2, "ADD_ITEM"),
            ("onion fritters", "Ulli Vada", None, "SELECT_PRODUCT"),
            ("4 onion vadas please", "Ulli Vada", 4, "ADD_ITEM"),
            ("randu ulli vada venam", "Ulli Vada", 2, "ADD_ITEM"),
            ("something made with onion", "Ulli Vada", None, "SELECT_PRODUCT"),
            ("the onion one", "Ulli Vada", None, "SELECT_PRODUCT"),
            ("that onion snack", "Ulli Vada", None, "SELECT_PRODUCT"),
            ("pallivida", "Ulli Vada", None, "SELECT_PRODUCT"),
            ("ഉള്ളിവട", "Ulli Vada", None, "SELECT_PRODUCT"),

            # 6. Parippu Vada Variations (Dal/Lentil concept, Pronouns, STT variants)
            ("parippu vada", "Parippu Vada", None, "SELECT_PRODUCT"),
            ("2 dal vadas", "Parippu Vada", 2, "ADD_ITEM"),
            ("chana dal vada", "Parippu Vada", None, "SELECT_PRODUCT"),
            ("three parippu vada", "Parippu Vada", 3, "ADD_ITEM"),
            ("moonu parippu vada", "Parippu Vada", 3, "ADD_ITEM"),
            ("something made with dal", "Parippu Vada", None, "SELECT_PRODUCT"),
            ("the dal one", "Parippu Vada", None, "SELECT_PRODUCT"),
            ("the lentil one", "Parippu Vada", None, "SELECT_PRODUCT"),
            ("that lentil snack", "Parippu Vada", None, "SELECT_PRODUCT"),
            ("crunchy dal vada", "Parippu Vada", None, "SELECT_PRODUCT"),
            ("പരിപ്പുവട", "Parippu Vada", None, "SELECT_PRODUCT"),

            # 7. Medhu Vada Variations (Urad/Soft/Hole concept, Pronouns)
            ("medhu vada", "Medhu Vada", None, "SELECT_PRODUCT"),
            ("4 medu vadas", "Medhu Vada", 4, "ADD_ITEM"),
            ("uzhunnu vada", "Medhu Vada", None, "SELECT_PRODUCT"),
            ("two medhu vada", "Medhu Vada", 2, "ADD_ITEM"),
            ("that round soft vada", "Medhu Vada", None, "SELECT_PRODUCT"),
            ("the soft vada", "Medhu Vada", None, "SELECT_PRODUCT"),
            ("the fluffy vada", "Medhu Vada", None, "SELECT_PRODUCT"),
            ("vada with the hole", "Medhu Vada", None, "SELECT_PRODUCT"),
            ("the uzhunnu one", "Medhu Vada", None, "SELECT_PRODUCT"),
            ("the medu one", "Medhu Vada", None, "SELECT_PRODUCT"),
            ("something made with uzhunnu", "Medhu Vada", None, "SELECT_PRODUCT"),
            ("ഉഴുന്നുവട", "Medhu Vada", None, "SELECT_PRODUCT"),

            # 8. Mulaku Bajji Variations (Chilli concept, Pronouns, STT variants)
            ("mulaku bajji", "Mulaku Bajji", None, "SELECT_PRODUCT"),
            ("2 chilli bajjis", "Mulaku Bajji", 2, "ADD_ITEM"),
            ("three mirchi bajji", "Mulaku Bajji", 3, "ADD_ITEM"),
            ("green chilli bajji", "Mulaku Bajji", None, "SELECT_PRODUCT"),
            ("something made with chilli", "Mulaku Bajji", None, "SELECT_PRODUCT"),
            ("the chilli one", "Mulaku Bajji", None, "SELECT_PRODUCT"),
            ("the spicy chilli one", "Mulaku Bajji", None, "SELECT_PRODUCT"),
            ("that chilli snack", "Mulaku Bajji", None, "SELECT_PRODUCT"),
            ("fried green chilli", "Mulaku Bajji", None, "SELECT_PRODUCT"),
            ("മുളക് ബജ്ജി", "Mulaku Bajji", None, "SELECT_PRODUCT"),

            # 9. Egg Bajji Variations (Egg/Mutta concept, Pronouns)
            ("egg bajji", "Egg Bajji", None, "SELECT_PRODUCT"),
            ("1 egg bajji", "Egg Bajji", 1, "ADD_ITEM"),
            ("two egg bajjis", "Egg Bajji", 2, "ADD_ITEM"),
            ("mutta bajji", "Egg Bajji", None, "SELECT_PRODUCT"),
            ("give 3 egg bajji", "Egg Bajji", 3, "ADD_ITEM"),
            ("randu mutta bajji", "Egg Bajji", 2, "ADD_ITEM"),
            ("something made with egg", "Egg Bajji", None, "SELECT_PRODUCT"),
            ("the egg one", "Egg Bajji", None, "SELECT_PRODUCT"),
            ("that egg snack", "Egg Bajji", None, "SELECT_PRODUCT"),
            ("the mutta one", "Egg Bajji", None, "SELECT_PRODUCT"),
            ("boiled egg fritter", "Egg Bajji", None, "SELECT_PRODUCT"),
            ("മുട്ട ബജ്ജി", "Egg Bajji", None, "SELECT_PRODUCT"),

            # 10. Paal Kappa & Fish Curry Variations (Tapioca & Fish concept, Pronouns)
            ("paal kappa", "Paal Kappa & Fish Curry", None, "SELECT_PRODUCT"),
            ("1 paal kappa and fish curry", "Paal Kappa & Fish Curry", 1, "ADD_ITEM"),
            ("fish curry and kappa", "Paal Kappa & Fish Curry", None, "SELECT_PRODUCT"),
            ("one plate kappa with fish curry", "Paal Kappa & Fish Curry", 1, "ADD_ITEM"),
            ("tapioca and fish curry", "Paal Kappa & Fish Curry", None, "SELECT_PRODUCT"),
            ("kappa and fish", "Paal Kappa & Fish Curry", None, "SELECT_PRODUCT"),
            ("that kappa meal", "Paal Kappa & Fish Curry", None, "SELECT_PRODUCT"),
            ("the kappa one", "Paal Kappa & Fish Curry", None, "SELECT_PRODUCT"),
            ("tapioca with fish", "Paal Kappa & Fish Curry", None, "SELECT_PRODUCT"),
            ("something made with tapioca", "Paal Kappa & Fish Curry", None, "SELECT_PRODUCT"),
            ("something with fish", "Paal Kappa & Fish Curry", None, "SELECT_PRODUCT"),
            ("പാൽ കപ്പ", "Paal Kappa & Fish Curry", None, "SELECT_PRODUCT"),
        ]

        # Conversational Flow, In-Scope Questions & Out-of-Scope Tests
        dialogue_tests = [
            # Starting / Greeting
            ("hello", "WELCOME", "START_ORDER", "MENU"),
            ("start order", "WELCOME", "START_ORDER", "MENU"),
            ("namaskaram", "WELCOME", "START_ORDER", "MENU"),
            # Menu inquiry
            ("show me the menu", "MENU", "SHOW_MENU", "MENU"),
            ("menu kaanikkamo", "MENU", "SHOW_MENU", "MENU"),
            # Quantity response in ASKING_QUANTITY
            ("2", "ASKING_QUANTITY", "ADD_ITEM", "ASKING_ANYTHING_ELSE"),
            ("three pieces", "ASKING_QUANTITY", "ADD_ITEM", "ASKING_ANYTHING_ELSE"),
            ("yes", "ASKING_QUANTITY", "ADD_ITEM", "ASKING_ANYTHING_ELSE"),
            ("no", "ASKING_QUANTITY", "SHOW_MENU", "MENU"),
            # Anything Else response
            ("yes", "ASKING_ANYTHING_ELSE", "SHOW_MENU", "MENU"),
            ("no", "ASKING_ANYTHING_ELSE", "PROCEED_CART", "CART"),
            ("that's all", "ASKING_ANYTHING_ELSE", "PROCEED_CART", "CART"),
            ("ini onnum venda", "ASKING_ANYTHING_ELSE", "PROCEED_CART", "CART"),
            ("venda", "ASKING_ANYTHING_ELSE", "PROCEED_CART", "CART"),
            # Cart confirmation response
            ("confirm", "CART", "CONFIRM_ORDER", "BILL"),
            ("place order", "CART", "CONFIRM_ORDER", "BILL"),
            ("yes", "CART", "CONFIRM_ORDER", "BILL"),
            ("no", "CART", "MODIFY_CART", "CART"),
            # Global Cancel
            ("cancel", "MENU", "CANCEL_ORDER", "WELCOME"),
            ("cancel my order", "MENU", "CANCEL_ORDER", "WELCOME"),
            ("cancel order", "CART", "CANCEL_ORDER", "WELCOME"),
            # Out-of-Scope Hard Stop
            ("what is python", "MENU", "STAY", "MENU"),
            ("tell me a joke", "MENU", "STAY", "MENU"),
            ("what is the weather", "MENU", "STAY", "MENU"),
            ("who invented the computer", "MENU", "STAY", "MENU"),
            ("who is the prime minister", "MENU", "STAY", "MENU"),
            ("how do you make pazham pori", "MENU", "STAY", "MENU"),
            ("is tea healthy for weight loss", "MENU", "STAY", "MENU"),
            # Mixed Utterance: Genuine Order + Unrelated Joke
            ("i want two teas and tell me a joke", "MENU", "ADD_ITEM", "ASKING_ANYTHING_ELSE"),
        ]

        passed = 0
        failed = 0

        print("\n================= RUNNING COMPREHENSIVE NLU ACCURACY TESTS =================")
        for transcript, expected_prod, expected_qty, expected_action in test_cases:
            req = VoiceProcessIn(transcript=transcript, current_state="MENU", cart_items=[])
            res = process_voice_state(req, db, language_code="en-IN")
            
            prod_name = res.matched_product.name if res.matched_product else None
            qty = res.quantity
            action = res.action

            is_prod_ok = (prod_name == expected_prod)
            is_qty_ok = (qty == expected_qty or (expected_qty is None and qty is None))
            is_action_ok = (action == expected_action)

            if is_prod_ok and is_qty_ok and is_action_ok:
                passed += 1
                print(f" [PASS] '{transcript:40}' -> Product: {str(prod_name):25} | Qty: {str(qty):4} | Action: {action}")
            else:
                failed += 1
                print(f" [FAIL] '{transcript:40}' -> Expected: ({expected_prod}, {expected_qty}, {expected_action}) vs Got: ({prod_name}, {qty}, {action})")

        print("\n================= RUNNING DIALOGUE STATE TESTS =================")
        for transcript, from_state, expected_action, expected_next_state in dialogue_tests:
            req = VoiceProcessIn(
                transcript=transcript,
                current_state=from_state,
                selected_product_id=1 if from_state == "ASKING_QUANTITY" else None,
                cart_items=[VoiceCartItem(product_id=1, product_name="Tea", unit_price=10.0, quantity=2, unit="cup")] if from_state in ["CART", "ASKING_ANYTHING_ELSE"] else []
            )
            res = process_voice_state(req, db, language_code="en-IN")
            
            is_action_ok = (res.action == expected_action)
            is_state_ok = (res.next_state == expected_next_state)

            if is_action_ok and is_state_ok:
                passed += 1
                print(f" [PASS] '{transcript:35}' from [{from_state:20}] -> Action: {res.action:15} | Next State: {res.next_state}")
            else:
                failed += 1
                print(f" [FAIL] '{transcript:35}' from [{from_state:20}] -> Expected: ({expected_action}, {expected_next_state}) vs Got: ({res.action}, {res.next_state})")

        # Ambiguous Category & Vague Taste Test Suite
        print("\n================= RUNNING AMBIGUITY & VAGUE QUERY TESTS =================")
        ambiguity_tests = [
            ("vada", True, ["Ulli Vada", "Parippu Vada", "Medhu Vada"]),
            ("give me a vada", True, ["Ulli Vada", "Parippu Vada", "Medhu Vada"]),
            ("bajji", True, ["Mulaku Bajji", "Egg Bajji"]),
            ("give me a bajji", True, ["Mulaku Bajji", "Egg Bajji"]),
            ("i want something spicy", True, None),
            ("give me something sweet", True, None),
            ("give me a snack", True, None),
        ]
        available_prods = [
            "Pazham Pori", "Ulli Vada", "Parippu Vada", "Medhu Vada", "Mulaku Bajji",
            "Egg Bajji", "Chicken Cutlet", "Tea", "Coffee", "Paal Kappa & Fish Curry"
        ]
        for query, exp_ambiguous, exp_candidates in ambiguity_tests:
            m_res = match_product(query, available_prods)
            is_ambig = m_res.is_ambiguous
            cand_names = [c.product_name for c in m_res.candidate_products]
            
            if is_ambig == exp_ambiguous:
                passed += 1
                print(f" [PASS] Ambiguity for '{query:30}' -> is_ambiguous={is_ambig}, candidates={cand_names}")
            else:
                failed += 1
                print(f" [FAIL] Ambiguity for '{query:30}' -> Expected is_ambiguous={exp_ambiguous} vs Got {is_ambig}")

        # Pairing Questions Suite
        pairing_tests = [
            ("what pairs with pazham pori", "MENU", "RECOMMEND_PAIRING", "MENU"),
            ("what goes well with tea", "MENU", "RECOMMEND_PAIRING", "MENU"),
            ("what should i have with coffee", "MENU", "RECOMMEND_PAIRING", "MENU"),
            ("what is the best combination with tea", "MENU", "RECOMMEND_PAIRING", "MENU"),
            ("what goes with chicken cutlet", "MENU", "RECOMMEND_PAIRING", "MENU"),
            ("what snacks go with tea", "MENU", "RECOMMEND_PAIRING", "MENU"),
        ]
        print("\n================= RUNNING PAIRING INQUIRY TESTS =================")
        for transcript, from_state, expected_action, expected_next_state in pairing_tests:
            req = VoiceProcessIn(transcript=transcript, current_state=from_state, cart_items=[])
            res = process_voice_state(req, db, language_code="en-IN")
            is_action_ok = (res.action == expected_action)
            is_state_ok = (res.next_state == expected_next_state)
            has_related = (res.related_products is not None and len(res.related_products) > 0)

            if is_action_ok and is_state_ok and has_related:
                passed += 1
                rel_names = [r.name for r in res.related_products]
                print(f" [PASS] '{transcript:40}' -> Action: {res.action:18} | Next: {res.next_state:20} | Related: {rel_names}")
            else:
                failed += 1
                print(f" [FAIL] '{transcript:40}' -> Expected ({expected_action}, {expected_next_state}) vs Got ({res.action}, {res.next_state}), Related: {res.related_products}")

        # Multi-Item Direct Ordering Suite
        multi_item_tests = [
            ("2 tea and 1 pazham pori", [("Tea", 2), ("Pazham Pori", 1)]),
            ("give me 1 coffee and 2 chicken cutlets", [("Coffee", 1), ("Chicken Cutlet", 2)]),
            ("i want 1 tea and 1 ulli vada", [("Tea", 1), ("Ulli Vada", 1)]),
            ("3 tea and 2 pazhampori", [("Tea", 3), ("Pazham Pori", 2)]),
            ("two coffees and one cutlet", [("Coffee", 2), ("Chicken Cutlet", 1)]),
        ]
        print("\n================= RUNNING MULTI-ITEM ORDERING TESTS =================")
        for transcript, expected_items in multi_item_tests:
            req = VoiceProcessIn(transcript=transcript, current_state="MENU", cart_items=[])
            res = process_voice_state(req, db, language_code="en-IN")
            is_action_ok = (res.action == "ADD_ITEM")
            is_state_ok = (res.next_state == "ASKING_ANYTHING_ELSE")
            
            matched_tuples = [(it.product.name, it.quantity) for it in (res.matched_items or [])]
            is_items_ok = (matched_tuples == expected_items)

            if is_action_ok and is_state_ok and is_items_ok:
                passed += 1
                print(f" [PASS] '{transcript:45}' -> Items: {matched_tuples} | Action: {res.action}")
            else:
                failed += 1
                print(f" [FAIL] '{transcript:45}' -> Expected: {expected_items} vs Got: {matched_tuples}, Action: {res.action}")

        # Dedicated High-Accuracy Number & Quantity Recognition Suite
        from backend.voice.nlu import extract_quantity
        print("\n================= RUNNING DEDICATED NUMBER & QUANTITY RECOGNITION TESTS =================")
        quantity_tests = [
            # 1. Digits & Multipliers
            ("1", 1), ("2", 2), ("3", 3), ("4", 4), ("5", 5), ("10", 10), ("12", 12), ("25", 25),
            ("2pcs", 2), ("3plates", 3), ("2cup", 2), ("2x", 2), ("x3", 3), ("qty 4", 4), ("count: 2", 2),

            # 2. English Number Words
            ("one", 1), ("two", 2), ("three", 3), ("four", 4), ("five", 5),
            ("six", 6), ("seven", 7), ("eight", 8), ("nine", 9), ("ten", 10),
            ("eleven", 11), ("twelve", 12), ("twenty five", 25), ("half dozen", 6), ("a dozen", 12),

            # 3. English Idiomatic & Quantifier Phrases
            ("a cup", 1), ("a plate", 1), ("just one", 1), ("only one", 1), ("single piece", 1),
            ("a couple", 2), ("couple of teas", 2), ("a pair", 2), ("double", 2), ("triple", 3),

            # 4. Malayalam & Manglish Numbers
            ("oru", 1), ("onnu", 1), ("orennam", 1), ("randu", 2), ("rendu", 2), ("randennam", 2), ("rendennam", 2),
            ("moonu", 3), ("moonnu", 3), ("moonennam", 3), ("naalu", 4), ("nalu", 4), ("naalennam", 4),
            ("anchu", 5), ("anji", 5), ("anchennam", 5), ("aaru", 6), ("aarennam", 6), ("ezhu", 7),
            ("ettu", 8), ("onpathu", 9), ("pathu", 10), ("panrandu", 12),

            # 5. Malayalam Units Attached
            ("oru piece", 1), ("randu cup", 2), ("moonnu plate", 3), ("naalu glass", 4),
            ("rendu piece", 2), ("moonu ennam", 3), ("anchu piece", 5),

            # 6. Malayalam Script
            ("ഒന്ന്", 1), ("രണ്ട്", 2), ("മൂന്ന്", 3), ("നാല്", 4), ("അഞ്ച്", 5), ("പത്ത്", 10), ("രണ്ടെണ്ണം", 2),

            # 7. Postfix Counts on Food Phrases
            ("tea 2", 2), ("tea two", 2), ("coffee 3", 3), ("pazhampori 1", 1), ("pazham pori randu", 2),
            ("chicken cutlet moonu", 3), ("ulli vada 4 ennam", 4), ("cutlet 2 pieces", 2),

            # 8. Conversational Modifiers & Carrier Expressions
            ("make it 3", 3), ("actually 4", 4), ("change to 2", 2), ("add 1 more", 1), ("2 more", 2),
            ("another 3", 3), ("extra 2", 2), ("plus 1", 1), ("oru piece koodi", 1), ("rendu koodi", 2),

            # 9. Voice STT Homophones
            ("won coffee", 1), ("to tea", 2), ("tree pazham pori", 3), ("for cutlets", 4), ("ate bajji", 8),

            # 10. Pronoun Disambiguation (MUST NOT extract quantity)
            ("the banana one", None),
            ("the onion one", None),
            ("the kappa one", None),
            ("that spicy one", None),
            ("which one", None),
            ("the chicken one", None),
        ]

        for text, expected_qty in quantity_tests:
            actual_qty = extract_quantity(text)
            if actual_qty == expected_qty:
                passed += 1
                print(f" [PASS] Quantity extraction for '{text:35}' -> {actual_qty}")
            else:
                failed += 1
                print(f" [FAIL] Quantity extraction for '{text:35}' -> Expected: {expected_qty} vs Got: {actual_qty}")

        total_tests = len(test_cases) + len(dialogue_tests) + len(ambiguity_tests) + len(pairing_tests) + len(multi_item_tests) + len(quantity_tests)
        print(f"\nRESULTS: {passed} PASSED, {failed} FAILED out of {total_tests} tests.")
        print("==================================================================\n")
        assert failed == 0, f"{failed} tests failed!"
    finally:
        db.close()

if __name__ == "__main__":
    run_training_tests()
