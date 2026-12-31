import sys
import httpx

sys.stdout.reconfigure(encoding='utf-8')

def run():
    client = httpx.Client(base_url="http://127.0.0.1:8000")

    # 1. Coffee Test
    r1 = client.post("/api/voice/process", json={
        "transcript": "enikk 3 kaappi venam",
        "current_state": "MENU",
        "cart_items": []
    }).json()

    print("\n--- TEST 1: COFFEE ---")
    print(f"Transcript: enikk 3 kaappi venam")
    print(f"Intent: {r1.get('intent')}")
    print(f"Matched Product: {r1.get('matched_product', {}).get('name')}")
    print(f"Quantity: {r1.get('quantity')}")
    print(f"Action: {r1.get('action')}")
    print(f"Spoken: {r1.get('spoken_response')}")

    assert r1.get('intent') in ["select_product", "add_to_cart"]
    assert r1.get('matched_product', {}).get('name') == "Coffee"
    assert r1.get('quantity') == 3
    assert r1.get('action') == "ADD_ITEM"

    # 2. Out of Scope Test
    r2 = client.post("/api/voice/process", json={
        "transcript": "What is the capital of India?",
        "current_state": "MENU",
        "cart_items": []
    }).json()

    print("\n--- TEST 2: OUT OF SCOPE ---")
    print(f"Transcript: What is the capital of India?")
    print(f"Intent: {r2.get('intent')}")
    print(f"Action: {r2.get('action')}")
    print(f"Spoken: {r2.get('spoken_response')}")

    assert r2.get('intent') == "out_of_scope"
    assert r2.get('action') == "STAY"
    assert r2.get('spoken_response') == "ക്ഷമിക്കണം, എനിക്ക് നിങ്ങളുടെ ഓർഡറുമായി ബന്ധപ്പെട്ട ചോദ്യങ്ങൾക്ക് മാത്രമേ സഹായിക്കാനാകൂ."

    # 3. Valid in-scope inquiry
    r3 = client.post("/api/voice/process", json={
        "transcript": "What snacks do you have?",
        "current_state": "MENU",
        "cart_items": []
    }).json()

    print("\n--- TEST 3: IN-SCOPE INQUIRY ---")
    print(f"Transcript: What snacks do you have?")
    print(f"Intent: {r3.get('intent')}")
    print(f"Action: {r3.get('action')}")

    assert r3.get('intent') == "ask_menu"
    assert r3.get('action') == "SHOW_MENU"

    print("\n[SUCCESS] ALL LIVE API TESTS PASSED PERFECTLY!\n")

if __name__ == "__main__":
    run()
