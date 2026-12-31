from backend.voice.nlu import is_remove_from_cart, extract_product_and_quantity, match_product, extract_quantity, has_ordering_intent
from backend.database.database import get_db
from backend.models.models import Product

db = next(get_db())
products = [p.name for p in db.query(Product).all()]

variations = [
    "remove 3 pazham pori",
    "remove three pazham pori",
    "take away 3 pazham pori",
    "delete 3 pazham pori",
    "take off 3 pazham pori",
    "I don't want 3 pazham pori",
    "I don't need 3 pazham pori",
    "remove 1 pazham pori",
    "remove pazham pori",
    "remove 3 egg bajji",
    "remove three egg bajji",
    "take away 3 egg bajji",
    "delete 3 egg bajji",
    "I don't want 3 egg bajji",
    "I don't need 3 egg bajji",
    "remove 3 teas",
    "remove three teas",
    "take away 2 pazham pori",
    "delete 1 egg bajji",
    "I don't want 2 pazham pori",
    "get rid of 3 pazham pori",
    "get rid of egg bajji",
    "cancel the 3 pazham pori",
    "cancel the egg bajji",
    "cancel 3 egg bajji",
    "take out 2 teas",
    "minus 1 tea",
    "subtract 2 pazham pori",
    "reduce 2 pazham pori",
    "I do not want 3 pazham pori",
    "I do not need 3 egg bajji",
    "remove 3",
    "remove three",
    "take away 2",
    "delete 1",
    "dont want 3",
]

print("=== TESTING REMOVAL VARIATIONS ===")
for text in variations:
    is_rem = is_remove_from_cart(text)
    match_res = match_product(text, products)
    qty = extract_quantity(text)
    print(f"'{text}': is_rem={is_rem}, prod={match_res.product_name}, qty={qty}")
