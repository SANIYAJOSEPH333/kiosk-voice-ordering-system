import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database.seed import seed_database
from backend.voice.nlu import extract_product_and_quantity, match_product

client = TestClient(app)

@pytest.fixture(scope="session", autouse=True)
def setup_db():
    seed_database()

AVAILABLE_MENU = [
    "Pazham Pori", "Ulli Vada", "Parippu Vada", "Medhu Vada",
    "Mulaku Bajji", "Egg Bajji", "Chicken Cutlet", "Tea", "Coffee",
    "Paal Kappa & Fish Curry"
]

def test_phonetic_variations_pazham_pori():
    queries = [
        "banana fry",
        "two banana fry",
        "pazam pori",
        "palam pori",
        "payam pori",
        "pazham poori",
        "passion fruit",
        "possum body",
        "banana fritter",
        "ethakka appam",
        "ethakka fry"
    ]
    for q in queries:
        res, qty = extract_product_and_quantity(q, AVAILABLE_MENU)
        assert res.product_name == "Pazham Pori", f"Failed for Pazham Pori query: '{q}', got: '{res.product_name}'"
        assert res.confidence >= 0.85, f"Confidence too low for '{q}': {res.confidence}"

def test_phonetic_variations_tea():
    queries = [
        ("two d", 2),
        ("two t", 2),
        ("one d", 1),
        ("one t", 1),
        ("three d", 3),
        ("todi", 2),
        ("chai", None),
        ("chaya", None),
        ("chaaya", None),
        ("kattan chaya", None),
        ("kattan", None),
        ("sulaimani", None)
    ]
    for q, expected_qty in queries:
        res, qty = extract_product_and_quantity(q, AVAILABLE_MENU)
        assert res.product_name == "Tea", f"Failed for Tea query: '{q}', got: '{res.product_name}'"
        assert res.confidence >= 0.85, f"Confidence too low for '{q}': {res.confidence}"
        if expected_qty is not None:
            assert qty == expected_qty, f"Wrong quantity for '{q}': {qty} != {expected_qty}"

def test_phonetic_variations_coffee():
    queries = [
        ("two copy", 2),
        ("one copy", 1),
        ("kaapi", None),
        ("kappi", None),
        ("filter coffee", None),
        ("hot coffee", None),
        ("chukku kaapi", None)
    ]
    for q, expected_qty in queries:
        res, qty = extract_product_and_quantity(q, AVAILABLE_MENU)
        assert res.product_name == "Coffee", f"Failed for Coffee query: '{q}', got: '{res.product_name}'"
        assert res.confidence >= 0.85, f"Confidence too low for '{q}': {res.confidence}"
        if expected_qty is not None:
            assert qty == expected_qty, f"Wrong quantity for '{q}': {qty} != {expected_qty}"

def test_phonetic_variations_chicken_cutlet():
    queries = [
        ("cutlet", None),
        ("two cutlets", 2),
        ("katlet", None),
        ("kadlet", None),
        ("kuttlet", None),
        ("chicken cutter", None),
        ("chicken patty", None),
        ("chikkan cutlet", None)
    ]
    for q, expected_qty in queries:
        res, qty = extract_product_and_quantity(q, AVAILABLE_MENU)
        assert res.product_name == "Chicken Cutlet", f"Failed for Chicken Cutlet query: '{q}', got: '{res.product_name}'"
        assert res.confidence >= 0.85, f"Confidence too low for '{q}': {res.confidence}"
        if expected_qty is not None:
            assert qty == expected_qty, f"Wrong quantity for '{q}': {qty} != {expected_qty}"

def test_phonetic_variations_ulli_vada():
    queries = [
        "ulli vada",
        "onion vada",
        "onion fritter",
        "uli vada",
        "pallivada",
        "palli vada",
        "pyaz vada",
        "savala vada"
    ]
    for q in queries:
        res, qty = extract_product_and_quantity(q, AVAILABLE_MENU)
        assert res.product_name == "Ulli Vada", f"Failed for Ulli Vada query: '{q}', got: '{res.product_name}'"
        assert res.confidence >= 0.85, f"Confidence too low for '{q}': {res.confidence}"

def test_phonetic_variations_parippu_vada():
    queries = [
        "parippu vada",
        "dal vada",
        "paripu vada",
        "chana dal vada",
        "perry vada"
    ]
    for q in queries:
        res, qty = extract_product_and_quantity(q, AVAILABLE_MENU)
        assert res.product_name == "Parippu Vada", f"Failed for Parippu Vada query: '{q}', got: '{res.product_name}'"
        assert res.confidence >= 0.85, f"Confidence too low for '{q}': {res.confidence}"

def test_phonetic_variations_medhu_vada():
    queries = [
        "medu vada",
        "medhu vada",
        "uzhunnu vada",
        "urad vada",
        "donut vada",
        "soft vada"
    ]
    for q in queries:
        res, qty = extract_product_and_quantity(q, AVAILABLE_MENU)
        assert res.product_name == "Medhu Vada", f"Failed for Medhu Vada query: '{q}', got: '{res.product_name}'"
        assert res.confidence >= 0.85, f"Confidence too low for '{q}': {res.confidence}"

def test_phonetic_variations_mulaku_bajji():
    queries = [
        "mulaku bajji",
        "chilli bajji",
        "chilli baji",
        "mirchi bajji",
        "molagu bajji"
    ]
    for q in queries:
        res, qty = extract_product_and_quantity(q, AVAILABLE_MENU)
        assert res.product_name == "Mulaku Bajji", f"Failed for Mulaku Bajji query: '{q}', got: '{res.product_name}'"
        assert res.confidence >= 0.85, f"Confidence too low for '{q}': {res.confidence}"

def test_phonetic_variations_egg_bajji():
    queries = [
        "egg bajji",
        "mutta bajji",
        "mutta baji",
        "anda bajji",
        "egg baji",
        "boiled egg bajji"
    ]
    for q in queries:
        res, qty = extract_product_and_quantity(q, AVAILABLE_MENU)
        assert res.product_name == "Egg Bajji", f"Failed for Egg Bajji query: '{q}', got: '{res.product_name}'"
        assert res.confidence >= 0.85, f"Confidence too low for '{q}': {res.confidence}"

def test_phonetic_variations_paal_kappa():
    queries = [
        "paal kappa",
        "pal kappa",
        "tapioca and fish curry",
        "kappa fish curry",
        "kappa meen curry",
        "kappa and fish",
        "tapioca"
    ]
    for q in queries:
        res, qty = extract_product_and_quantity(q, AVAILABLE_MENU)
        assert res.product_name == "Paal Kappa & Fish Curry", f"Failed for Paal Kappa query: '{q}', got: '{res.product_name}'"
        assert res.confidence >= 0.85, f"Confidence too low for '{q}': {res.confidence}"
