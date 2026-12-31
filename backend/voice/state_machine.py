import re
import sys
import logging
from typing import Optional, Dict, Any, List, Tuple
from sqlalchemy.orm import Session
from backend.config import settings
from backend.models.models import Product
from backend.schemas.schemas import VoiceProcessIn, VoiceProcessOut, ProductOut, VoiceMatchedItem
from backend.voice.gemini_nlu import gemini_nlu, MALAYALAM_PRODUCT_ALIASES
from backend.voice.product_knowledge import get_paired_products, get_cart_paired_recommendations

logger = logging.getLogger("voice_pipeline")

MALAYALAM_PRODUCT_NAMES: Dict[str, str] = {
    "Pazham Pori": "പഴംപൊരി",
    "Ulli Vada": "ഉള്ളിവട",
    "Parippu Vada": "പരിപ്പുവട",
    "Medhu Vada": "ഉഴുന്നുവട",
    "Mulaku Bajji": "മുളകുബജ്ജി",
    "Egg Bajji": "മുട്ടബജ്ജി",
    "Chicken Cutlet": "ചിക്കൻ കട്ട്ലറ്റ്",
    "Tea": "ചായ",
    "Coffee": "കാപ്പി",
    "Paal Kappa & Fish Curry": "പാൽ കപ്പയും മീൻ കറിയും"
}

def get_malayalam_name(prod_name: str) -> str:
    """Returns official Malayalam name for canonical product name."""
    return MALAYALAM_PRODUCT_NAMES.get(prod_name, prod_name)

def format_quantity_question(product: Product) -> str:
    """Formats natural Malayalam quantity question based on item unit."""
    ml_name = get_malayalam_name(product.name)
    unit = (product.unit or "piece").lower()
    if unit == "cup":
        return f"എത്ര കപ്പ് {ml_name} വേണം?"
    elif unit == "plate":
        return f"എത്ര പ്ലേറ്റ് {ml_name} വേണം?"
    else:
        return f"എത്ര {ml_name} വേണം?"

def format_added_item_text(quantity: int, product: Product) -> str:
    """Formats natural Malayalam confirmation message."""
    ml_name = get_malayalam_name(product.name)
    unit = (product.unit or "piece").lower()
    if unit == "cup":
        return f"{quantity} കപ്പ് {ml_name} ചേർത്തു. വേറെ എന്തെങ്കിലും വേണോ?"
    elif unit == "plate":
        return f"{quantity} പ്ലേറ്റ് {ml_name} ചേർത്തു. വേറെ എന്തെങ്കിലും വേണോ?"
    else:
        return f"{quantity} {ml_name} ചേർത്തു. വേറെ എന്തെങ്കിലും വേണോ?"

MALAYALAM_QTY_WORDS: Dict[int, str] = {
    1: "ഒരു",
    2: "രണ്ട്",
    3: "മൂന്ന്",
    4: "നാല്",
    5: "അഞ്ച്",
    6: "ആറ്",
    7: "ഏഴ്",
    8: "എട്ട്",
    9: "ഒൻപത്",
    10: "പത്ത്"
}

def add_malayalam_conjunction(ml_name: str) -> str:
    """Adds natural Malayalam conjunction suffix 'യും' to product names."""
    if ml_name.endswith("യും"):
        return ml_name
    if ml_name.endswith("റ്റ്"):
        return ml_name + "ഉം"
    if ml_name.endswith("ം"):
        return ml_name[:-1] + "വും"
    return ml_name + "യും"

def format_cart_summary_malayalam(cart_items: List[Any]) -> str:
    """
    Formats complete cart listing in natural Malayalam.
    Example: 'നിങ്ങൾ രണ്ട് പഴംപൊരിയും ഒരു ചായയും രണ്ട് കാപ്പിയും ആണ് ഓർഡർ ചെയ്തിരിക്കുന്നത്.'
    If empty: 'നിങ്ങളുടെ കാർട്ട് ഇപ്പോൾ കാലിയാണ്.'
    """
    if not cart_items:
        return "നിങ്ങളുടെ കാർട്ട് ഇപ്പോൾ കാലിയാണ്."

    if len(cart_items) == 1:
        item = cart_items[0]
        qty_str = MALAYALAM_QTY_WORDS.get(item.quantity, str(item.quantity))
        ml_name = get_malayalam_name(item.product_name)
        return f"നിങ്ങൾ {qty_str} {ml_name} ആണ് ഓർഡർ ചെയ്തിരിക്കുന്നത്."

    parts = []
    for item in cart_items:
        qty_str = MALAYALAM_QTY_WORDS.get(item.quantity, str(item.quantity))
        ml_name = get_malayalam_name(item.product_name)
        conj_name = add_malayalam_conjunction(ml_name)
        parts.append(f"{qty_str} {conj_name}")

    joined = " ".join(parts)
    return f"നിങ്ങൾ {joined} ആണ് ഓർഡർ ചെയ്തിരിക്കുന്നത്."

def format_multi_added_text(items: List[Tuple[Product, int]]) -> str:
    """Formats natural Malayalam confirmation message for multi-item additions."""
    parts = []
    for prod, qty in items:
        ml_name = get_malayalam_name(prod.name)
        unit = (prod.unit or "piece").lower()
        if unit == "cup":
            parts.append(f"{qty} കപ്പ് {ml_name}")
        elif unit == "plate":
            parts.append(f"{qty} പ്ലേറ്റ് {ml_name}")
        else:
            parts.append(f"{qty} {ml_name}")
    
    if len(parts) == 1:
        joined = parts[0]
    elif len(parts) == 2:
        # Attach 'ഉം' to both or use 'യും'
        p1 = parts[0] + "യും" if not parts[0].endswith("ം") else parts[0][:-1] + "വും"
        p2 = parts[1] + "യും" if not parts[1].endswith("ം") else parts[1][:-1] + "വും"
        joined = f"{p1} {p2}"
    else:
        joined = ", ".join(parts)

    return f"{joined} ചേർത്തു. വേറെ എന്തെങ്കിലും വേണോ?"

def safe_print(msg: str):
    """Safely prints UTF-8 text to console on Windows without charmap encoding errors."""
    try:
        print(msg)
    except Exception:
        try:
            sys.stdout.buffer.write((msg + "\n").encode("utf-8", errors="replace"))
            sys.stdout.buffer.flush()
        except Exception:
            pass

def log_pipeline_debug(
    raw_transcript: str,
    detected_intent: str,
    detected_product: Optional[str],
    detected_quantity: Optional[int],
    confidence: float,
    current_state: str,
    next_state: str,
    final_action: str
):
    """Logs voice turn debugging information."""
    if not settings.DEBUG_VOICE_PIPELINE:
        return

    border = "=" * 56
    safe_print(f"\n{border}")
    safe_print("[VOICE]")
    safe_print("Microphone status: ACTIVE")
    safe_print(f"Transcript: \"{raw_transcript}\"\n")
    safe_print("[INTENT]")
    safe_print(f"Detected intent: {detected_intent}\n")
    safe_print("[PRODUCT]")
    safe_print(f"Detected product: {detected_product or 'None'}\n")
    safe_print("[QUANTITY]")
    safe_print(f"Detected quantity: {detected_quantity}\n")
    safe_print("[CONFIDENCE]")
    safe_print(f"Score: {confidence:.2f}\n")
    safe_print("[STATE]")
    safe_print(f"Current state: {current_state} -> {next_state}")
    safe_print(f"Action: {final_action}")
    safe_print(f"{border}\n")

def process_voice_state(req: VoiceProcessIn, db: Session, language_code: str = "ml-IN") -> VoiceProcessOut:
    """
    Main state machine orchestrating restaurant voice interactions and state transitions.
    Validates all products, prices, and units strictly against the database.
    Interprets natural Malayalam using Gemini NLU.
    """
    transcript = req.transcript.strip()
    current_state = req.current_state.upper()
    cart_items = req.cart_items or []

    # Fetch available products from DB (Database is the single source of truth)
    db_products = db.query(Product).filter(Product.available == True).all()
    available_names = [p.name for p in db_products]
    product_map = {p.name.lower(): p for p in db_products}
    product_id_map = {p.id: p for p in db_products}

    # Identify selected product context
    selected_prod_obj = product_id_map.get(req.selected_product_id) if req.selected_product_id else None
    selected_prod_name = selected_prod_obj.name if selected_prod_obj else None

    # Calculate cart total
    cart_total = sum(item.quantity * item.unit_price for item in cart_items)
    cart_total_int = int(round(cart_total))
    cart_summary_str = ", ".join([f"{i.quantity}x {i.product_name}" for i in cart_items]) if cart_items else "Empty"

    # Execute Gemini NLU
    nlu_res = gemini_nlu.parse_utterance_sync(
        transcript=transcript,
        current_state=current_state,
        selected_product_name=selected_prod_name,
        cart_summary=cart_summary_str
    )

    intent = nlu_res.intent
    matched_prod_name = nlu_res.matched_product_name
    extracted_qty = nlu_res.quantity
    confidence = nlu_res.confidence

    # 1. Global CANCEL ORDER
    if intent == "cancel_order":
        log_pipeline_debug(transcript, intent, None, None, 1.0, current_state, "WELCOME", "CANCEL_ORDER")
        return VoiceProcessOut(
            intent="cancel_order",
            next_state="WELCOME",
            confidence=1.0,
            match_type="EXACT",
            detected_language=language_code,
            normalized_text=transcript,
            spoken_response="ഓർഡർ റദ്ദാക്കി. സ്വാഗത സ്ക്രീനിലേക്ക് മടങ്ങുന്നു.",
            prompt_title="ഓർഡർ റദ്ദാക്കി",
            prompt_subtitle="സ്വാഗത സ്ക്രീനിലേക്ക് മടങ്ങുന്നു.",
            action="CANCEL_ORDER"
        )

    # 2. GREETING in WELCOME state
    if current_state == "WELCOME" and (intent in ["greeting", "start_order"] or not intent or intent == "unclear"):
        # Check if customer also ordered an item directly on welcome
        if intent not in ["select_product", "add_to_cart"]:
            log_pipeline_debug(transcript, "greeting", None, None, 1.0, "WELCOME", "MENU", "START_ORDER")
            return VoiceProcessOut(
                intent="greeting",
                next_state="MENU",
                confidence=1.0,
                match_type="EXACT",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response="നമസ്കാരം! വൈന്നേരത്തിലേക്ക് സ്വാഗതം. എന്താണ് കഴിക്കാൻ വേണ്ടത്?",
                prompt_title="ഞങ്ങളുടെ മെനു",
                prompt_subtitle="നമസ്കാരം! വൈന്നേരത്തിലേക്ക് സ്വാഗതം. എന്താണ് കഴിക്കാൻ വേണ്ടത്?",
                action="START_ORDER"
            )

    # 3. UNKNOWN PRODUCT / UNAVAILABLE
    if intent == "unknown_product" or matched_prod_name == "UNKNOWN_PRODUCT":
        target_state = current_state if current_state not in ["WELCOME", "END"] else "MENU"
        log_pipeline_debug(transcript, "unknown_product", "UNKNOWN_PRODUCT", None, 0.95, current_state, target_state, "UNKNOWN_PRODUCT")
        return VoiceProcessOut(
            intent="unknown_product",
            next_state=target_state,
            confidence=0.95,
            match_type="NONE",
            detected_language=language_code,
            normalized_text=transcript,
            spoken_response="ക്ഷമിക്കണം, ആ വിഭവം ഞങ്ങളുടെ മെനുവിൽ ഇല്ല. വേറെ എന്തെങ്കിലും തിരഞ്ഞെടുക്കാമോ?",
            prompt_title="വിഭവം ലഭ്യമല്ല",
            prompt_subtitle="ദയവായി ഞങ്ങളുടെ മെനുവിൽ ഉള്ള വിഭവങ്ങൾ തിരഞ്ഞെടുക്കൂ.",
            action="UNKNOWN_PRODUCT"
        )

    # 3b. OUT OF SCOPE QUESTION
    if intent == "out_of_scope":
        target_state = current_state if current_state not in ["WELCOME", "END"] else "MENU"
        log_pipeline_debug(transcript, intent, None, None, 1.0, current_state, target_state, "STAY")
        return VoiceProcessOut(
            intent="out_of_scope",
            next_state=target_state,
            matched_product=ProductOut.model_validate(selected_prod_obj) if selected_prod_obj and target_state == "ASKING_QUANTITY" else None,
            confidence=1.0,
            match_type="INTENT",
            detected_language=language_code,
            normalized_text=transcript,
            spoken_response="ക്ഷമിക്കണം, എനിക്ക് നിങ്ങളുടെ ഓർഡറുമായി ബന്ധപ്പെട്ട ചോദ്യങ്ങൾക്ക് മാത്രമേ സഹായിക്കാനാകൂ.",
            prompt_title="ഓർഡർ വിവരങ്ങൾ മാത്രം",
            prompt_subtitle="ക്ഷമിക്കണം, എനിക്ക് നിങ്ങളുടെ ഓർഡറുമായി ബന്ധപ്പെട്ട ചോദ്യങ്ങൾക്ക് മാത്രമേ സഹായിക്കാനാകൂ.",
            action="STAY"
        )

    # 4. VIEW CART / "ഞാൻ എന്തൊക്കെയാണ് ഓർഡർ ചെയ്തത്?" / "കാർട്ട് കാണിക്കൂ"
    if intent == "view_cart":
        target_state = current_state if current_state not in ["WELCOME", "END"] else "MENU"
        spoken = format_cart_summary_malayalam(cart_items)
        action = "STAY"
        title = "നിങ്ങളുടെ ഓർഡർ" if cart_items else "കാർട്ട് കാലിയാണ്"
        sub = spoken

        log_pipeline_debug(transcript, intent, None, None, 1.0, current_state, target_state, action)
        return VoiceProcessOut(
            intent="view_cart",
            next_state=target_state,
            confidence=1.0,
            match_type="INTENT",
            detected_language=language_code,
            normalized_text=transcript,
            spoken_response=spoken,
            prompt_title=title,
            prompt_subtitle=sub,
            action=action
        )

    # 5. CONFIRM ORDER in ASKING_ORDER_CONFIRMATION / CART (Customer says "അതെ", "ശരി", "തുടങ്ങാം", "ചെയ്യാം", "mathi", "aah mathi", "order cheytho")
    if current_state in ["ASKING_ORDER_CONFIRMATION", "CART"] and intent in ["confirm_order", "finish_ordering"]:
        log_pipeline_debug(transcript, "confirm_order", None, None, 1.0, current_state, "BILL", "CONFIRM_ORDER")
        return VoiceProcessOut(
            intent="confirm_order",
            next_state="BILL",
            confidence=1.0,
            match_type="INTENT",
            detected_language=language_code,
            normalized_text=transcript,
            spoken_response=f"ഇതാണ് നിങ്ങളുടെ ബിൽ. നിങ്ങളുടെ ആകെ തുക {cart_total_int} രൂപയാണ്. പണം അടയ്ക്കുന്നതിനായി സ്ക്രീനിലുള്ള ക്യു ആർ കോഡ് സ്കാൻ ചെയ്യുക. നന്ദി!",
            prompt_title="ഓർഡർ സ്ഥിരീകരിച്ചു & ബിൽ തയ്യാറായി",
            prompt_subtitle=f"ആകെ തുക: ₹{cart_total_int}. പണം അടയ്ക്കാൻ QR കോഡ് സ്കാൻ ചെയ്യുക.",
            action="CONFIRM_ORDER"
        )

    # 6. FINISH ORDERING in ASKING_ANYTHING_ELSE / MENU ("ഇനി ഒന്നും വേണ്ട", "അത്ര മതി", "അത് മതി", "മതി", "വേറെ ഒന്നും വേണ്ട")
    if intent == "finish_ordering":
        if cart_items:
            log_pipeline_debug(transcript, intent, None, None, 1.0, current_state, "CART", "PROCEED_CART")
            return VoiceProcessOut(
                intent="finish_ordering",
                next_state="CART",
                confidence=1.0,
                match_type="INTENT",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response=f"ശരി! ഇതാണ് നിങ്ങളുടെ കാർട്ട്. നിങ്ങളുടെ ആകെ തുക {cart_total_int} രൂപയാണ്. ഈ ഓർഡർ തുടരട്ടേ?",
                prompt_title="നിങ്ങളുടെ കാർട്ട്",
                prompt_subtitle=f"ആകെ തുക: ₹{cart_total_int}. ഈ ഓർഡർ തുടരട്ടേ?",
                action="PROCEED_CART"
            )
        else:
            log_pipeline_debug(transcript, intent, None, None, 0.9, current_state, "MENU", "STAY")
            return VoiceProcessOut(
                intent="unclear",
                next_state="MENU",
                confidence=0.9,
                match_type="NONE",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response="നിങ്ങളുടെ കാർട്ട് ഇപ്പോൾ കാലിയാണ്.",
                prompt_title="കാർട്ട് കാലിയാണ്",
                prompt_subtitle="ദയവായി മെനുവിൽ നിന്ന് ഒരു വിഭവം തിരഞ്ഞെടുക്കൂ.",
                action="STAY"
            )

    # 7. CONTINUE ORDERING in ASKING_ANYTHING_ELSE (Customer says "അതെ", "വേണം", "കൂടുതൽ വേണം")
    if current_state == "ASKING_ANYTHING_ELSE" and intent == "continue_ordering":
        rec_names = get_cart_paired_recommendations([c.product_name for c in cart_items], available_names)
        rec_objs = [ProductOut.model_validate(product_map[r.lower()]) for r in rec_names if r.lower() in product_map]
        log_pipeline_debug(transcript, intent, None, None, 1.0, current_state, "MENU", "SHOW_MENU")
        return VoiceProcessOut(
            intent="continue_ordering",
            next_state="MENU",
            confidence=1.0,
            match_type="EXACT",
            detected_language=language_code,
            normalized_text=transcript,
            spoken_response="",  # Direct silent return to listening/menu per spec
            prompt_title="ഞങ്ങളുടെ മെനു",
            prompt_subtitle="വിഭവങ്ങൾ തിരഞ്ഞെടുക്കൂ",
            action="SHOW_MENU",
            related_products=rec_objs
        )

    # 8. REJECT ORDER CONFIRMATION in CART (Customer says "വേണ്ട", "ഇല്ല", "മാറ്റണം")
    if current_state in ["ASKING_ORDER_CONFIRMATION", "CART"] and intent == "reject_order_confirmation":
        log_pipeline_debug(transcript, intent, None, None, 1.0, current_state, "CART", "MODIFY_CART")
        return VoiceProcessOut(
            intent="reject_order_confirmation",
            next_state="CART",
            confidence=1.0,
            match_type="INTENT",
            detected_language=language_code,
            normalized_text=transcript,
            spoken_response="ഓർഡർ സ്ഥിരീകരിച്ചിട്ടില്ല. നിങ്ങൾക്ക് കൂടുതൽ വിഭവങ്ങൾ ചേർക്കുകയോ മാറ്റുകയോ ചെയ്യാം.",
            prompt_title="കാർട്ടിൽ മാറ്റങ്ങൾ വരുത്താം",
            prompt_subtitle="വിഭവങ്ങൾ കൂട്ടുകയോ കുറയ്ക്കുകയോ ചെയ്യാം.",
            action="MODIFY_CART"
        )

    # 9. REMOVE FROM CART (Full or Partial Removal)
    if intent == "remove_from_cart":
        # Resolve target product
        prod = None
        if matched_prod_name and matched_prod_name.lower() in product_map:
            prod = product_map[matched_prod_name.lower()]
        elif selected_prod_obj:
            prod = selected_prod_obj
        elif cart_items and len(cart_items) == 1:
            prod = product_map.get(cart_items[0].product_name.lower())

        if prod:
            ml_name = get_malayalam_name(prod.name)
            matching_cart_item = next((i for i in cart_items if i.product_id == prod.id or i.product_name.lower() == prod.name.lower()), None)
            target_state = current_state if current_state not in ["WELCOME", "GREETING"] else "MENU"

            if matching_cart_item:
                current_qty = matching_cart_item.quantity
                req_qty = extracted_qty

                # Case 1: Full removal without quantity (e.g. "വട വേണ്ട", "പഴംപൊരി മാറ്റിക്കളയൂ")
                if req_qty is None:
                    speech = f"{ml_name} കാർട്ടിൽ നിന്ന് മാറ്റി."
                    log_pipeline_debug(transcript, intent, prod.name, None, 1.0, current_state, target_state, "REMOVE_ITEM")
                    return VoiceProcessOut(
                        intent="remove_from_cart",
                        next_state=target_state,
                        matched_product=ProductOut.model_validate(prod),
                        quantity=None,
                        confidence=0.98,
                        match_type="EXACT",
                        detected_language=language_code,
                        normalized_text=transcript,
                        spoken_response=speech,
                        prompt_title=f"{ml_name} മാറ്റി",
                        prompt_subtitle="വിഭവം കാർട്ടിൽ നിന്ന് നീക്കം ചെയ്തു.",
                        action="REMOVE_ITEM"
                    )

                # Case 2: Requested quantity exceeds quantity in cart -> Remove available quantity, prevent negative quantity
                elif req_qty > current_qty:
                    speech = f"നിങ്ങളുടെ കാർട്ടിൽ {current_qty} {ml_name} മാത്രമേ ഉണ്ടായിരുന്നുള്ളൂ. അത് കാർട്ടിൽ നിന്ന് മാറ്റി."
                    log_pipeline_debug(transcript, intent, prod.name, req_qty, 1.0, current_state, target_state, "REMOVE_ITEM")
                    return VoiceProcessOut(
                        intent="remove_from_cart",
                        next_state=target_state,
                        matched_product=ProductOut.model_validate(prod),
                        quantity=None,
                        confidence=0.98,
                        match_type="EXACT",
                        detected_language=language_code,
                        normalized_text=transcript,
                        spoken_response=speech,
                        prompt_title=f"{ml_name} മാറ്റി",
                        prompt_subtitle=f"കാർട്ടിലുണ്ടായിരുന്ന {current_qty} {ml_name} നീക്കം ചെയ്തു.",
                        action="REMOVE_ITEM"
                    )

                # Case 3: Requested quantity equals current quantity -> Full removal
                elif req_qty == current_qty:
                    speech = f"{ml_name} കാർട്ടിൽ നിന്ന് മാറ്റി."
                    log_pipeline_debug(transcript, intent, prod.name, req_qty, 1.0, current_state, target_state, "REMOVE_ITEM")
                    return VoiceProcessOut(
                        intent="remove_from_cart",
                        next_state=target_state,
                        matched_product=ProductOut.model_validate(prod),
                        quantity=None,
                        confidence=0.98,
                        match_type="EXACT",
                        detected_language=language_code,
                        normalized_text=transcript,
                        spoken_response=speech,
                        prompt_title=f"{ml_name} മാറ്റി",
                        prompt_subtitle="വിഭവം കാർട്ടിൽ നിന്ന് നീക്കം ചെയ്തു.",
                        action="REMOVE_ITEM"
                    )

                # Case 4: Partial removal (0 < req_qty < current_qty)
                else:
                    new_qty = current_qty - req_qty
                    speech = f"ശരി, {ml_name} {req_qty} എണ്ണം മാറ്റി. ഇപ്പോൾ {new_qty} എണ്ണം ഉണ്ട്."
                    log_pipeline_debug(transcript, intent, prod.name, req_qty, 1.0, current_state, target_state, "REMOVE_ITEM")
                    return VoiceProcessOut(
                        intent="remove_from_cart",
                        next_state=target_state,
                        matched_product=ProductOut.model_validate(prod),
                        quantity=req_qty,
                        confidence=0.98,
                        match_type="EXACT",
                        detected_language=language_code,
                        normalized_text=transcript,
                        spoken_response=speech,
                        prompt_title=f"{req_qty} × {ml_name} മാറ്റി",
                        prompt_subtitle=f"ബാക്കി: {new_qty} × {ml_name}",
                        action="REMOVE_ITEM"
                    )
            else:
                speech = f"{ml_name} നിങ്ങളുടെ കാർട്ടിൽ ഇല്ല."
                log_pipeline_debug(transcript, intent, prod.name, None, 1.0, current_state, target_state, "STAY")
                return VoiceProcessOut(
                    intent="remove_from_cart",
                    next_state=target_state,
                    matched_product=ProductOut.model_validate(prod),
                    confidence=0.98,
                    match_type="EXACT",
                    detected_language=language_code,
                    normalized_text=transcript,
                    spoken_response=speech,
                    prompt_title=f"{ml_name} കാർട്ടിൽ ഇല്ല",
                    prompt_subtitle="ഈ വിഭവം കാർട്ടിൽ കണ്ടെത്തിയില്ല.",
                    action="STAY"
                )
        else:
            target_state = current_state if current_state not in ["WELCOME", "GREETING"] else "MENU"
            speech = "ഏത് വിഭവമാണ് കാർട്ടിൽ നിന്ന് മാറ്റേണ്ടത്?"
            log_pipeline_debug(transcript, intent, None, None, 0.9, current_state, target_state, "STAY")
            return VoiceProcessOut(
                intent="remove_from_cart",
                next_state=target_state,
                confidence=0.9,
                match_type="INTENT",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response=speech,
                prompt_title="വിഭവം മാറ്റുക",
                prompt_subtitle="മാറ്റേണ്ട വിഭവത്തിന്റെ പേര് പറയൂ.",
                action="STAY"
            )

    # 10. CATEGORY DISAMBIGUATION (e.g. "vada" or "bajji")
    if intent == "disambiguate_category":
        target_state = current_state if current_state not in ["WELCOME", "END"] else "MENU"
        if nlu_res.notes == "vada" or "vad" in transcript.lower() or "വട" in transcript:
            speech = "ഏത് വടയാണ് വേണ്ടത്? ഉള്ളിവട, പരിപ്പുവട, അതോ ഉഴുന്നുവടയോ?"
            title = "ഏത് വടയാണ് വേണ്ടത്?"
            sub = "ഉള്ളിവട, പരിപ്പുവട, അതോ ഉഴുന്നുവടയോ?"
        else:
            speech = "ഏത് ബജ്ജിയാണ് വേണ്ടത്? മുളകുബജ്ജി അതോ മുട്ടബജ്ജിയോ?"
            title = "ഏത് ബജ്ജിയാണ് വേണ്ടത്?"
            sub = "മുളകുബജ്ജി അതോ മുട്ടബജ്ജിയോ?"
        log_pipeline_debug(transcript, intent, None, None, 1.0, current_state, target_state, "STAY")
        return VoiceProcessOut(
            intent="disambiguate_category",
            next_state=target_state,
            confidence=1.0,
            match_type="AMBIGUOUS_CATEGORY",
            detected_language=language_code,
            normalized_text=transcript,
            spoken_response=speech,
            prompt_title=title,
            prompt_subtitle=sub,
            action="STAY"
        )

    # 11. ASK MENU ("എന്തൊക്കെയാണ് മെനുവിൽ ഉള്ളത്?")
    if intent == "ask_menu":
        prod_list_str = "ഞങ്ങളുടെ മെനുവിൽ പഴംപൊരി, ഉള്ളിവട, പരിപ്പുവട, ഉഴുന്നുവട, മുളകുബജ്ജി, മുട്ടബജ്ജി, ചിക്കൻ കട്ട്ലറ്റ്, ചായ, കാപ്പി, പാൽ കപ്പയും മീൻ കറിയും എന്നിവയുണ്ട്. എന്താണ് വേണ്ടത്?"
        log_pipeline_debug(transcript, intent, None, None, 1.0, current_state, "MENU", "SHOW_MENU")
        return VoiceProcessOut(
            intent="ask_menu",
            next_state="MENU",
            confidence=1.0,
            match_type="INTENT",
            detected_language=language_code,
            normalized_text=transcript,
            spoken_response=prod_list_str,
            prompt_title="ഞങ്ങളുടെ മെനു",
            prompt_subtitle="വിഭവങ്ങൾ തിരഞ്ഞെടുക്കൂ",
            action="SHOW_MENU"
        )

    # 12. ASK PRODUCT PRICE
    if intent == "ask_product_price":
        prod = None
        if matched_prod_name and matched_prod_name.lower() in product_map:
            prod = product_map[matched_prod_name.lower()]
        elif selected_prod_obj:
            prod = selected_prod_obj

        target_state = current_state if current_state not in ["WELCOME", "END"] else "MENU"
        if prod:
            ml_name = get_malayalam_name(prod.name)
            speech = f"{ml_name}-ന് {int(prod.price)} രൂപയാണ്."
            log_pipeline_debug(transcript, intent, prod.name, None, 1.0, current_state, target_state, "STAY")
            return VoiceProcessOut(
                intent="ask_product_price",
                next_state=target_state,
                matched_product=ProductOut.model_validate(prod),
                confidence=1.0,
                match_type="EXACT",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response=speech,
                prompt_title=f"{ml_name} — ₹{int(prod.price)}",
                prompt_subtitle="ഈ വിഭവം ഓർഡർ ചെയ്യാൻ ആഗ്രഹിക്കുന്നുണ്ടോ?",
                action="STAY"
            )
        else:
            speech = "ഏത് വിഭവത്തിന്റെ വിലയാണ് അറിയേണ്ടത്?"
            log_pipeline_debug(transcript, intent, None, None, 0.9, current_state, target_state, "STAY")
            return VoiceProcessOut(
                intent="ask_product_price",
                next_state=target_state,
                confidence=0.9,
                match_type="INTENT",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response=speech,
                prompt_title="വില വിവരങ്ങൾ",
                prompt_subtitle="വിഭവത്തിന്റെ പേര് പറയൂ.",
                action="STAY"
            )

    # 13. ASK PRODUCT AVAILABILITY
    if intent == "ask_product_availability":
        prod = None
        if matched_prod_name and matched_prod_name.lower() in product_map:
            prod = product_map[matched_prod_name.lower()]
        elif selected_prod_obj:
            prod = selected_prod_obj

        target_state = current_state if current_state not in ["WELCOME", "END"] else "MENU"
        if prod:
            ml_name = get_malayalam_name(prod.name)
            speech = f"അതെ, {ml_name} ഞങ്ങളുടെ മെനുവിൽ ലഭ്യമാണ്. ഒന്നിന് {int(prod.price)} രൂപയാണ്. ഓർഡർ ചെയ്യണോ?"
            log_pipeline_debug(transcript, intent, prod.name, None, 1.0, current_state, target_state, "STAY")
            return VoiceProcessOut(
                intent="ask_product_availability",
                next_state=target_state,
                matched_product=ProductOut.model_validate(prod),
                confidence=1.0,
                match_type="EXACT",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response=speech,
                prompt_title=f"{ml_name} ലഭ്യമാണ്",
                prompt_subtitle=f"വില: ₹{int(prod.price)}",
                action="STAY"
            )
        else:
            speech = "ഏത് വിഭവമാണ് ലഭ്യമാണോ എന്ന് അറിയേണ്ടത്?"
            log_pipeline_debug(transcript, intent, None, None, 0.9, current_state, target_state, "STAY")
            return VoiceProcessOut(
                intent="ask_product_availability",
                next_state=target_state,
                confidence=0.9,
                match_type="INTENT",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response=speech,
                prompt_title="ലഭ്യത വിവരങ്ങൾ",
                prompt_subtitle="വിഭവത്തിന്റെ പേര് പറയൂ.",
                action="STAY"
            )

    # 14. ASK PRODUCT INFO / CALORIES
    if intent == "ask_product_info":
        prod = None
        if matched_prod_name and matched_prod_name.lower() in product_map:
            prod = product_map[matched_prod_name.lower()]
        elif selected_prod_obj:
            prod = selected_prod_obj

        target_state = current_state if current_state not in ["WELCOME", "END"] else "MENU"
        if any(w in transcript.lower() for w in ["calorie", "calories", "sugar", "diet", "fat", "nutrition"]):
            speech = "ക്ഷമിക്കണം, ആ വിവരങ്ങൾ ഇപ്പോൾ ലഭ്യമല്ല."
            log_pipeline_debug(transcript, intent, None, None, 1.0, current_state, target_state, "STAY")
            return VoiceProcessOut(
                intent="ask_product_info",
                next_state=target_state,
                confidence=1.0,
                match_type="INTENT",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response=speech,
                prompt_title="വിവരങ്ങൾ ലഭ്യമല്ല",
                prompt_subtitle="ക്ഷമിക്കണം, ആ വിവരങ്ങൾ ഇപ്പോൾ ലഭ്യമല്ല.",
                action="STAY"
            )

        if prod:
            ml_name = get_malayalam_name(prod.name)
            speech = f"കേരളത്തിന്റെ പ്രിയപ്പെട്ട വിഭവമാണ് {ml_name}. ഞങ്ങളുടെ മെനുവിൽ ലഭ്യമായ സ്വാദിഷ്ടമായ പലഹാരമാണിത്."
            log_pipeline_debug(transcript, intent, prod.name, None, 1.0, current_state, target_state, "STAY")
            return VoiceProcessOut(
                intent="ask_product_info",
                next_state=target_state,
                matched_product=ProductOut.model_validate(prod),
                confidence=1.0,
                match_type="EXACT",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response=speech,
                prompt_title=f"{ml_name} വിവരങ്ങൾ",
                prompt_subtitle="സ്വാദിഷ്ടമായ കേരളീയ വിഭവം.",
                action="STAY"
            )
        else:
            speech = "ഏത് വിഭവത്തെക്കുറിച്ചാണ് അറിയേണ്ടത്?"
            log_pipeline_debug(transcript, intent, None, None, 0.9, current_state, target_state, "STAY")
            return VoiceProcessOut(
                intent="ask_product_info",
                next_state=target_state,
                confidence=0.9,
                match_type="INTENT",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response=speech,
                prompt_title="വിഭവ വിവരങ്ങൾ",
                prompt_subtitle="വിഭവത്തിന്റെ പേര് പറയൂ.",
                action="STAY"
            )

    # 15. ASK PAIRING / RECOMMENDATION
    if intent == "ask_pairing":
        prod = product_map.get(matched_prod_name.lower()) if matched_prod_name else None
        target_state = current_state if current_state not in ["WELCOME", "END"] else "MENU"
        if prod:
            ml_name = get_malayalam_name(prod.name)
            paired_names = get_paired_products(prod.name)
            rec_objs = [ProductOut.model_validate(product_map[r.lower()]) for r in paired_names if r.lower() in product_map]
            paired_ml = [get_malayalam_name(p) for p in paired_names]
            joined_ml = "ഉം " + paired_ml[0] if len(paired_ml) == 1 else ", ".join(paired_ml)
            speech = f"{ml_name}-ന്റെ കൂടെ കഴിക്കാൻ ഏറ്റവും അനുയോജ്യമായത് {joined_ml} ആണ്."
            log_pipeline_debug(transcript, intent, prod.name, None, 1.0, current_state, target_state, "RECOMMEND_PAIRING")
            return VoiceProcessOut(
                intent="ask_pairing",
                next_state=target_state,
                matched_product=ProductOut.model_validate(prod),
                confidence=1.0,
                match_type="INTENT",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response=speech,
                prompt_title=f"{ml_name} കോമ്പിനേഷൻ",
                prompt_subtitle=f"അനുയോജ്യമായ വിഭവങ്ങൾ: {', '.join([p.name for p in rec_objs])}",
                action="RECOMMEND_PAIRING",
                related_products=rec_objs
            )
        else:
            rec_names = ["Tea", "Coffee", "Pazham Pori"]
            rec_objs = [ProductOut.model_validate(product_map[r.lower()]) for r in rec_names if r.lower() in product_map]
            speech = "ഞങ്ങൾ പ്രത്യേകം നിർദ്ദേശിക്കുന്നത് ചൂടുള്ള ചായയും കൂടെ നല്ല ക്രിസ്പി പഴംപൊരിയുമാണ്!"
            log_pipeline_debug(transcript, intent, None, None, 1.0, current_state, target_state, "RECOMMEND_PAIRING")
            return VoiceProcessOut(
                intent="ask_pairing",
                next_state=target_state,
                confidence=1.0,
                match_type="INTENT",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response=speech,
                prompt_title="ഞങ്ങളുടെ നിർദ്ദേശം",
                prompt_subtitle="ചൂടുള്ള ചായയും പഴംപൊരിയും!",
                action="RECOMMEND_PAIRING",
                related_products=rec_objs
            )

    # 15b. ASK RECOMMENDATION
    if intent == "ask_recommendation":
        target_state = current_state if current_state not in ["WELCOME", "END"] else "MENU"
        speech = "ഞങ്ങൾ പ്രത്യേകം നിർദ്ദേശിക്കുന്നത് ചൂടുള്ള ചായയും കൂടെ നല്ല ക്രിസ്പി പഴംപൊരിയുമാണ്!"
        log_pipeline_debug(transcript, intent, None, None, 1.0, current_state, target_state, "STAY")
        return VoiceProcessOut(
            intent="ask_recommendation",
            next_state=target_state,
            confidence=1.0,
            match_type="INTENT",
            detected_language=language_code,
            normalized_text=transcript,
            spoken_response=speech,
            prompt_title="ഞങ്ങളുടെ നിർദ്ദേശം",
            prompt_subtitle="ചൂടുള്ള ചായയും പഴംപൊരിയും!",
            action="STAY"
        )

    # 16. ASK BUDGET ITEMS
    if intent == "ask_budget_items":
        target_state = current_state if current_state not in ["WELCOME", "END"] else "MENU"
        speech = "ഞങ്ങളുടെ ഏറ്റവും കുറഞ്ഞ നിരക്കിലുള്ള വിഭവങ്ങൾ 10 രൂപയുടെ പഴംപൊരി, ഉള്ളിവട, പരിപ്പുവട, ഉഴുന്നുവട, മുളകുബജ്ജി, ചായ, കാപ്പി എന്നിവയാണ്."
        log_pipeline_debug(transcript, intent, None, None, 1.0, current_state, target_state, "STAY")
        return VoiceProcessOut(
            intent="ask_budget_items",
            next_state=target_state,
            confidence=1.0,
            match_type="INTENT",
            detected_language=language_code,
            normalized_text=transcript,
            spoken_response=speech,
            prompt_title="കുറഞ്ഞ നിരക്കിലുള്ള വിഭവങ്ങൾ (₹10)",
            prompt_subtitle="പഴംപൊരി, ഉള്ളിവട, പരിപ്പുവട, ഉഴുന്നുവട, മുളകുബജ്ജി, ചായ, കാപ്പി",
            action="STAY"
        )

    # 17. ASK CART INFO
    if intent == "ask_cart_info":
        target_state = current_state if current_state not in ["WELCOME", "END"] else "CART"
        prod = product_map.get(matched_prod_name.lower()) if matched_prod_name else None
        if prod:
            matching_item = next((i for i in cart_items if i.product_id == prod.id or i.product_name.lower() == prod.name.lower()), None)
            qty = matching_item.quantity if matching_item else 0
            ml_name = get_malayalam_name(prod.name)
            speech = f"നിങ്ങളുടെ കാർട്ടിൽ {qty} {ml_name} ഉണ്ട്."
            log_pipeline_debug(transcript, intent, prod.name, qty, 1.0, current_state, target_state, "STAY")
            return VoiceProcessOut(
                intent="ask_cart_info",
                next_state=target_state,
                matched_product=ProductOut.model_validate(prod),
                quantity=qty,
                confidence=1.0,
                match_type="EXACT",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response=speech,
                prompt_title=f"കാർട്ടിൽ: {qty} × {ml_name}",
                prompt_subtitle="കാർട്ട് വിവരങ്ങൾ",
                action="STAY"
            )
        else:
            speech = f"നിങ്ങളുടെ കാർട്ടിലെ ആകെ തുക {cart_total_int} രൂപയാണ്."
            log_pipeline_debug(transcript, intent, None, None, 1.0, current_state, target_state, "STAY")
            return VoiceProcessOut(
                intent="ask_cart_info",
                next_state=target_state,
                confidence=1.0,
                match_type="INTENT",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response=speech,
                prompt_title=f"ആകെ തുക: ₹{cart_total_int}",
                prompt_subtitle="കാർട്ട് വിവരങ്ങൾ",
                action="STAY"
            )

    # 12. STATE: ASKING_QUANTITY (Customer specifies quantity or changes product)
    if current_state == "ASKING_QUANTITY":
        # Check if customer rejected / backed out
        if intent in ["reject_order_confirmation", "cancel_order"] and not extracted_qty:
            log_pipeline_debug(transcript, "reject_product", None, None, 1.0, current_state, "MENU", "SHOW_MENU")
            return VoiceProcessOut(
                intent="reject_product",
                next_state="MENU",
                confidence=1.0,
                match_type="EXACT",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response="ശരി. ഓർഡർ ചെയ്യേണ്ട വിഭവത്തിന്റെ പേര് പറയൂ.",
                prompt_title="ഞങ്ങളുടെ മെനു",
                prompt_subtitle="വിഭവം തിരഞ്ഞെടുക്കൂ.",
                action="SHOW_MENU"
            )

        # Check if customer stated quantity for selected product
        if extracted_qty and extracted_qty > 0 and selected_prod_obj:
            prod_out = ProductOut.model_validate(selected_prod_obj)
            added_text = format_added_item_text(extracted_qty, selected_prod_obj)
            log_pipeline_debug(transcript, "set_quantity", selected_prod_obj.name, extracted_qty, 1.0, current_state, "ASKING_ANYTHING_ELSE", "ADD_ITEM")
            return VoiceProcessOut(
                intent="set_quantity",
                next_state="ASKING_ANYTHING_ELSE",
                matched_product=prod_out,
                quantity=extracted_qty,
                confidence=1.0,
                match_type="QUANTITY",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response=added_text,
                prompt_title=f"{extracted_qty} × {get_malayalam_name(selected_prod_obj.name)} ചേർത്തു",
                prompt_subtitle="വേറെ എന്തെങ്കിലും വേണോ?",
                action="ADD_ITEM"
            )

    # 13. SELECT PRODUCT / ADD TO CART (Single or Multi-item)
    if intent in ["select_product", "add_to_cart"] or (nlu_res.items and len(nlu_res.items) > 0):
        # 13a. Check for UNKNOWN_PRODUCT or non-existent product
        unknown_entities = [it for it in nlu_res.items if it.product_name == "UNKNOWN_PRODUCT" or (it.product_name and it.product_name.lower() not in product_map)]
        if unknown_entities or matched_prod_name == "UNKNOWN_PRODUCT":
            target_state = current_state if current_state not in ["WELCOME", "END"] else "MENU"
            speech = "ക്ഷമിക്കണം, ആ വിഭവം ഞങ്ങളുടെ മെനുവിൽ ഇല്ല. വേറെ എന്തെങ്കിലും തിരഞ്ഞെടുക്കാമോ?"
            log_pipeline_debug(transcript, "unknown_product", "UNKNOWN_PRODUCT", None, 0.95, current_state, target_state, "UNKNOWN_PRODUCT")
            return VoiceProcessOut(
                intent="unknown_product",
                next_state=target_state,
                confidence=0.95,
                match_type="NONE",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response=speech,
                prompt_title="വിഭവം ലഭ്യമല്ല",
                prompt_subtitle="ദയവായി ഞങ്ങളുടെ മെനുവിൽ ഉള്ള വിഭവങ്ങൾ തിരഞ്ഞെടുക്കൂ.",
                action="UNKNOWN_PRODUCT"
            )

        # 13b. Check Multi-Item Orders (e.g. "രണ്ട് ചായയും ഒരു കാപ്പിയും വേണം")
        valid_items: List[Tuple[Product, int]] = []
        for it in nlu_res.items:
            if it.product_name and it.product_name.lower() in product_map:
                prod_db = product_map[it.product_name.lower()]
                q = it.quantity if (it.quantity and it.quantity > 0) else 1
                valid_items.append((prod_db, q))

        if len(valid_items) > 1:
            matched_items_list = [
                VoiceMatchedItem(
                    product=ProductOut.model_validate(p),
                    quantity=q,
                    confidence=1.0,
                    match_type="MULTI_ITEM"
                ) for p, q in valid_items
            ]
            first_prod = matched_items_list[0].product
            first_qty = matched_items_list[0].quantity
            speech = format_multi_added_text(valid_items)
            title = ", ".join([f"{item.quantity}× {get_malayalam_name(item.product.name)}" for item in matched_items_list])

            target_next = "CART" if current_state == "CART" else "ASKING_ANYTHING_ELSE"
            log_pipeline_debug(transcript, "select_product", first_prod.name, first_qty, 0.98, current_state, target_next, "ADD_ITEM")
            return VoiceProcessOut(
                intent="select_product",
                next_state=target_next,
                matched_product=first_prod,
                quantity=first_qty,
                confidence=0.98,
                match_type="MULTI_ITEM",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response=speech,
                prompt_title=f"{title} ചേർത്തു",
                prompt_subtitle="വേറെ എന്തെങ്കിലും വേണോ?",
                action="ADD_ITEM",
                matched_items=matched_items_list
            )

        # 13c. Single Item Order
        elif len(valid_items) == 1:
            prod_db, q = valid_items[0]
            prod_out = ProductOut.model_validate(prod_db)
            ml_name = get_malayalam_name(prod_db.name)

            # If quantity was explicitly provided in utterance ("രണ്ട് പഴംപൊരി വേണം", "ഒരു ചായ", "മൂന്ന് ചായ വേണം")
            if (nlu_res.quantity and nlu_res.quantity > 0) or (valid_items[0][1] and valid_items[0][1] > 0 and nlu_res.quantity is not None):
                final_q = nlu_res.quantity if nlu_res.quantity else valid_items[0][1]
                added_speech = format_added_item_text(final_q, prod_db)
                target_next = "CART" if current_state == "CART" else "ASKING_ANYTHING_ELSE"
                log_pipeline_debug(transcript, "select_product", prod_db.name, final_q, 0.98, current_state, target_next, "ADD_ITEM")
                return VoiceProcessOut(
                    intent="select_product",
                    next_state=target_next,
                    matched_product=prod_out,
                    quantity=final_q,
                    confidence=0.98,
                    match_type="EXACT",
                    detected_language=language_code,
                    normalized_text=transcript,
                    spoken_response=added_speech,
                    prompt_title=f"{final_q} × {ml_name} ചേർത്തു",
                    prompt_subtitle="വേറെ എന്തെങ്കിലും വേണോ?",
                    action="ADD_ITEM"
                )
            else:
                # No quantity specified yet -> Ask quantity! ("പഴംപൊരി" -> "എത്ര പഴംപൊരി വേണം?")
                q_question = format_quantity_question(prod_db)
                log_pipeline_debug(transcript, "select_product", prod_db.name, None, 0.98, current_state, "ASKING_QUANTITY", "SELECT_PRODUCT")
                return VoiceProcessOut(
                    intent="select_product",
                    next_state="ASKING_QUANTITY",
                    matched_product=prod_out,
                    confidence=0.98,
                    match_type="EXACT",
                    detected_language=language_code,
                    normalized_text=transcript,
                    spoken_response=q_question,
                    prompt_title=ml_name,
                    prompt_subtitle=f"₹{int(prod_db.price)} / {prod_db.unit} — {q_question}",
                    action="SELECT_PRODUCT"
                )

    # 14. Fallback for Numeric Response without Product
    if extracted_qty and extracted_qty > 0:
        if selected_prod_obj:
            prod_out = ProductOut.model_validate(selected_prod_obj)
            added_text = format_added_item_text(extracted_qty, selected_prod_obj)
            target_next = "CART" if current_state == "CART" else "ASKING_ANYTHING_ELSE"
            log_pipeline_debug(transcript, "set_quantity", selected_prod_obj.name, extracted_qty, 1.0, current_state, target_next, "ADD_ITEM")
            return VoiceProcessOut(
                intent="set_quantity",
                next_state=target_next,
                matched_product=prod_out,
                quantity=extracted_qty,
                confidence=1.0,
                match_type="QUANTITY",
                detected_language=language_code,
                normalized_text=transcript,
                spoken_response=added_text,
                prompt_title=f"{extracted_qty} × {get_malayalam_name(selected_prod_obj.name)} ചേർത്തു",
                prompt_subtitle="വേറെ എന്തെങ്കിലും വേണോ?",
                action="ADD_ITEM"
            )

    # 15. Default Unclear Response
    target_state = current_state if current_state not in ["WELCOME", "END"] else "MENU"
    log_pipeline_debug(transcript, "unclear", None, None, 0.0, current_state, target_state, "STAY")
    return VoiceProcessOut(
        intent="unclear",
        next_state=target_state,
        confidence=0.0,
        match_type="NONE",
        detected_language=language_code,
        normalized_text=transcript,
        spoken_response="ക്ഷമിക്കണം, എനിക്ക് അത് മനസ്സിലായില്ല. മറ്റൊരു രീതിയിൽ പറയാമോ?",
        prompt_title="വ്യക്തമായില്ല",
        prompt_subtitle="ദയവായി ഒരിക്കൽ കൂടി പറയൂ അല്ലെങ്കിൽ സ്ക്രീനിൽ തൊടൂ.",
        action="STAY"
    )
