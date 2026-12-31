from backend.database.database import SessionLocal
from backend.schemas.schemas import VoiceProcessIn, VoiceCartItem
from backend.voice.state_machine import process_voice_state

db = SessionLocal()
cart = [VoiceCartItem(product_id=1, product_name='Chicken Cutlet', quantity=1, unit_price=20, unit='piece')]

tests = [
    # Clean answers
    'no', 'yes', 'nope', 'yeah', 'no view cart', 'add more', 'done', 
    'finish', 'nothing', 'no thanks', 'sure', 'ok', 'no thats all', 
    'view cart', 'na', 'venda', 'athe', 'mathi', 'i am done', 'checkout',
    # Answers with prompt echo fragments
    'would you like anything else no',
    'would you like anything else yes',
    'would you like anything else? No view cart',
    'would you like anything else? Add more items',
    'would you like anything else? Done',
    'anything else no',
    'say yes to browse more items or no to view your cart no',
    'say yes to browse more items or no to view your cart yes',
    # Direct ordering
    'two teas',
    'pazham pori',
    'one coffee'
]

passed = 0
for t in tests:
    req = VoiceProcessIn(transcript=t, current_state='ASKING_ANYTHING_ELSE', cart_items=cart)
    res = process_voice_state(req, db)
    print(f'Input: "{t}" => Action: {res.action}, NextState: {res.next_state}')
    if res.action in ['PROCEED_CART', 'SHOW_MENU', 'ADD_ITEM', 'SELECT_PRODUCT']:
        passed += 1

print(f"\nTotal passed: {passed}/{len(tests)}")
