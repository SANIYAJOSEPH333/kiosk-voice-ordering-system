"""
Gemini NLU Service for Natural Malayalam Voice-First Restaurant Kiosk.
Interprets customer utterances in natural Malayalam, Manglish, and English into structured JSON intents and entities.
Validates all entities strictly against the database product catalog.
"""

import json
import logging
import re
import unicodedata
from typing import Optional, Dict, Any, List, Tuple
import httpx
from pydantic import BaseModel, Field
from backend.config import settings
from backend.models.models import Product

logger = logging.getLogger("voice_pipeline")

class GeminiItemEntity(BaseModel):
    product: Optional[str] = None
    product_name: Optional[str] = None
    quantity: Optional[int] = None
    action: Optional[str] = "ADD"  # ADD or REMOVE

class GeminiNLUResult(BaseModel):
    intent: str
    items: List[GeminiItemEntity] = Field(default_factory=list)
    quantity: Optional[int] = None
    matched_product_name: Optional[str] = None
    confidence: float = 1.0
    notes: Optional[str] = None
    raw_response: Optional[str] = None

# Known 10 Menu Products Canonical Database Names
MENU_CANONICAL_NAMES = [
    "Pazham Pori",
    "Ulli Vada",
    "Parippu Vada",
    "Medhu Vada",
    "Mulaku Bajji",
    "Egg Bajji",
    "Chicken Cutlet",
    "Tea",
    "Coffee",
    "Paal Kappa & Fish Curry"
]

# Comprehensive Malayalam, Manglish, and English Aliases to Canonical Database Name
MALAYALAM_PRODUCT_ALIASES: Dict[str, str] = {
    # Paal Kappa & Fish Curry (Put longest multi-word matches first)
    "പാൽ കപ്പയും മീൻ കറിയും": "Paal Kappa & Fish Curry",
    "പാൽകപ്പയും മീൻകറിയും": "Paal Kappa & Fish Curry",
    "പാൽ കപ്പയും മീൻകറിയും": "Paal Kappa & Fish Curry",
    "പാൽകപ്പയും മീൻ കറിയും": "Paal Kappa & Fish Curry",
    "കപ്പയും മീൻ കറിയും": "Paal Kappa & Fish Curry",
    "കപ്പയും മീൻകറിയും": "Paal Kappa & Fish Curry",
    "കപ്പ മീൻ കറി": "Paal Kappa & Fish Curry",
    "കപ്പമീൻകറി": "Paal Kappa & Fish Curry",
    "കപ്പ മീൻകറി": "Paal Kappa & Fish Curry",
    "കപ്പയും മീനും": "Paal Kappa & Fish Curry",
    "പാൽ കപ്പ": "Paal Kappa & Fish Curry",
    "പാൽകപ്പ": "Paal Kappa & Fish Curry",
    "മീൻ കറി": "Paal Kappa & Fish Curry",
    "മീൻകറി": "Paal Kappa & Fish Curry",
    "കപ്പ": "Paal Kappa & Fish Curry",
    "paal kappa & fish curry": "Paal Kappa & Fish Curry",
    "paal kappa and fish curry": "Paal Kappa & Fish Curry",
    "paal kappa fish curry": "Paal Kappa & Fish Curry",
    "paal kappayum meen curry": "Paal Kappa & Fish Curry",
    "paal kappayum meen curryyum": "Paal Kappa & Fish Curry",
    "paal kappa meen curry": "Paal Kappa & Fish Curry",
    "paal kappayum fish curry": "Paal Kappa & Fish Curry",
    "paal kappayum fish curryum": "Paal Kappa & Fish Curry",
    "pal kappa fish curry": "Paal Kappa & Fish Curry",
    "pal kappa and fish curry": "Paal Kappa & Fish Curry",
    "pall kappa": "Paal Kappa & Fish Curry",
    "pal kappa": "Paal Kappa & Fish Curry",
    "palkappa": "Paal Kappa & Fish Curry",
    "paal kappa": "Paal Kappa & Fish Curry",
    "paalkappa": "Paal Kappa & Fish Curry",
    "fish curry": "Paal Kappa & Fish Curry",
    "kappa meen curry": "Paal Kappa & Fish Curry",
    "kappa meen curryyum": "Paal Kappa & Fish Curry",
    "kappa fish curry": "Paal Kappa & Fish Curry",
    "kappa and fish curry": "Paal Kappa & Fish Curry",
    "kappa with fish curry": "Paal Kappa & Fish Curry",
    "tapioca and fish curry": "Paal Kappa & Fish Curry",
    "tapioca with fish curry": "Paal Kappa & Fish Curry",
    "tapioca fish curry": "Paal Kappa & Fish Curry",
    "tapioca and fish": "Paal Kappa & Fish Curry",
    "kappa and fish": "Paal Kappa & Fish Curry",
    "tapioca": "Paal Kappa & Fish Curry",
    "kappa": "Paal Kappa & Fish Curry",

    # Chicken Cutlet
    "ചിക്കൻ കട്ട്‌ലറ്റ്": "Chicken Cutlet",
    "ചിക്കൻ കട്ട്ലറ്റ്": "Chicken Cutlet",
    "ചിക്കൻ കട്ട്‌ലെറ്റ്": "Chicken Cutlet",
    "ചിക്കൻ കട്‌ലറ്റ്": "Chicken Cutlet",
    "ചിക്കൻ കട്‌ലെറ്റ്": "Chicken Cutlet",
    "ചിക്കൻകട്ട്ലറ്റ്": "Chicken Cutlet",
    "ചിക്കൻകട്ട്‌ലറ്റ്": "Chicken Cutlet",
    "ചിക്കൻ": "Chicken Cutlet",
    "കട്ട്‌ലറ്റ്": "Chicken Cutlet",
    "കട്ട്ലറ്റ്": "Chicken Cutlet",
    "കട്‌ലറ്റ്": "Chicken Cutlet",
    "chicken cutlets": "Chicken Cutlet",
    "chicken cutlet": "Chicken Cutlet",
    "chickencutlet": "Chicken Cutlet",
    "cutlets": "Chicken Cutlet",
    "cutlet": "Chicken Cutlet",
    "chicken": "Chicken Cutlet",

    # Pazham Pori
    "പഴംപൊരി": "Pazham Pori",
    "പഴം പൊരി": "Pazham Pori",
    "ഏത്തക്കാപ്പം": "Pazham Pori",
    "ഏത്തക്ക അപ്പം": "Pazham Pori",
    "ഏത്തക്ക": "Pazham Pori",
    "പഴം": "Pazham Pori",
    "നേന്ത്രപ്പഴം": "Pazham Pori",
    "വാഴപ്പഴം": "Pazham Pori",
    "pazham poris": "Pazham Pori",
    "pazham pori": "Pazham Pori",
    "pazhampori": "Pazham Pori",
    "pazham": "Pazham Pori",
    "ethakka appam": "Pazham Pori",
    "ethakkappam": "Pazham Pori",
    "banana fritter": "Pazham Pori",
    "banana fritters": "Pazham Pori",
    "banana fry": "Pazham Pori",

    # Ulli Vada
    "ഉള്ളിവട": "Ulli Vada",
    "ഉള്ളി വട": "Ulli Vada",
    "ഉള്ളി": "Ulli Vada",
    "സവാള വട": "Ulli Vada",
    "ulli vadas": "Ulli Vada",
    "ulli vada": "Ulli Vada",
    "ullivada": "Ulli Vada",
    "ulli": "Ulli Vada",
    "onion vadas": "Ulli Vada",
    "onion vada": "Ulli Vada",
    "onion fritter": "Ulli Vada",
    "onion fritters": "Ulli Vada",

    # Parippu Vada
    "പരിപ്പുവട": "Parippu Vada",
    "പരിപ്പ് വട": "Parippu Vada",
    "പരിപ്പ്": "Parippu Vada",
    "ദാൾ വട": "Parippu Vada",
    "പരിപ്പ്വട": "Parippu Vada",
    "കടലപ്പരിപ്പ് വട": "Parippu Vada",
    "parippu vadas": "Parippu Vada",
    "parippu vada": "Parippu Vada",
    "parippuvada": "Parippu Vada",
    "parippu": "Parippu Vada",
    "dal vada": "Parippu Vada",
    "dal vadas": "Parippu Vada",
    "lentil vada": "Parippu Vada",

    # Medhu Vada / Uzhunnu Vada (Comprehensive English, Malayalam, and Manglish variations)
    "മേദു വട": "Medhu Vada",
    "മേദുവട": "Medhu Vada",
    "മേടു വട": "Medhu Vada",
    "മേടുവട": "Medhu Vada",
    "മെദു വട": "Medhu Vada",
    "മെദുവട": "Medhu Vada",
    "മെദ് വട": "Medhu Vada",
    "മെദ്വട": "Medhu Vada",
    "മെധു വട": "Medhu Vada",
    "മെധുവട": "Medhu Vada",
    "ഉഴുന്നുവട": "Medhu Vada",
    "ഉഴുന്ന് വട": "Medhu Vada",
    "ഉഴുന്നു വട": "Medhu Vada",
    "ഉഴുന്ന്വട": "Medhu Vada",
    "ഉഴുന്ന്": "Medhu Vada",
    "സാമ്പാർ വട": "Medhu Vada",
    "സാമ്പാർവട": "Medhu Vada",
    "medhu vadas": "Medhu Vada",
    "medhu vada": "Medhu Vada",
    "medhuvada": "Medhu Vada",
    "medu vadas": "Medhu Vada",
    "medu vada": "Medhu Vada",
    "meduvada": "Medhu Vada",
    "uzhunnu vadas": "Medhu Vada",
    "uzhunnu vada": "Medhu Vada",
    "uzhunnuvada": "Medhu Vada",
    "uzhunnu wada": "Medhu Vada",
    "uzhunnuwada": "Medhu Vada",
    "uzhunnu": "Medhu Vada",
    "urad dal vada": "Medhu Vada",
    "urad vada": "Medhu Vada",
    "sambar vada": "Medhu Vada",
    "ulundu vadai": "Medhu Vada",
    "ulundu vada": "Medhu Vada",
    "donut vada": "Medhu Vada",

    # Mulaku Bajji
    "മുളകുബജ്ജി": "Mulaku Bajji",
    "മുളക് ബജ്ജി": "Mulaku Bajji",
    "മുളക്ബജ്ജി": "Mulaku Bajji",
    "മുളകു ബജ്ജി": "Mulaku Bajji",
    "മുളകു് ബജ്ജി": "Mulaku Bajji",
    "മുളക്": "Mulaku Bajji",
    "പച്ചമുളക് ബജ്ജി": "Mulaku Bajji",
    "പച്ച മുളക് ബജ്ജി": "Mulaku Bajji",
    "mulaku bajjis": "Mulaku Bajji",
    "mulaku bajji": "Mulaku Bajji",
    "mulakubajji": "Mulaku Bajji",
    "mulak bajji": "Mulaku Bajji",
    "mulakubaji": "Mulaku Bajji",
    "mulaku baji": "Mulaku Bajji",
    "mulaku": "Mulaku Bajji",
    "mulak": "Mulaku Bajji",
    "molagu bajji": "Mulaku Bajji",
    "molaku bajji": "Mulaku Bajji",
    "milaku bajji": "Mulaku Bajji",
    "mulagu bajji": "Mulaku Bajji",
    "chilli bajjis": "Mulaku Bajji",
    "chilli bajji": "Mulaku Bajji",
    "chili bajji": "Mulaku Bajji",
    "chilly bajji": "Mulaku Bajji",
    "chilli baji": "Mulaku Bajji",
    "chili baji": "Mulaku Bajji",
    "chilly baji": "Mulaku Bajji",
    "chilli bhaji": "Mulaku Bajji",
    "chili bhaji": "Mulaku Bajji",
    "chilli fritter": "Mulaku Bajji",
    "mirchi bajji": "Mulaku Bajji",
    "mirchi baji": "Mulaku Bajji",
    "mirchi bhaji": "Mulaku Bajji",

    # Egg Bajji (All Malayalam, Manglish, and English aliases)
    "മുട്ടബജ്ജി": "Egg Bajji",
    "മുട്ട ബജ്ജി": "Egg Bajji",
    "മുട്ടബജി": "Egg Bajji",
    "മുട്ട ബജി": "Egg Bajji",
    "മുട്ടഭജി": "Egg Bajji",
    "മുട്ട ഭജി": "Egg Bajji",
    "മുട്ട ബാജി": "Egg Bajji",
    "മുട്ട": "Egg Bajji",
    "egg bajjis": "Egg Bajji",
    "egg bajji": "Egg Bajji",
    "eggbajji": "Egg Bajji",
    "egg bhajji": "Egg Bajji",
    "eggbhajji": "Egg Bajji",
    "egg baji": "Egg Bajji",
    "eggbaji": "Egg Bajji",
    "egg bhaji": "Egg Bajji",
    "eggbhaji": "Egg Bajji",
    "mutta bajjis": "Egg Bajji",
    "mutta bajji": "Egg Bajji",
    "muttabajji": "Egg Bajji",
    "mutta bhajji": "Egg Bajji",
    "muttabhajji": "Egg Bajji",
    "mutta baji": "Egg Bajji",
    "muttabaji": "Egg Bajji",
    "mutta bhaji": "Egg Bajji",
    "muttabhaji": "Egg Bajji",
    "anda bajji": "Egg Bajji",
    "anda baji": "Egg Bajji",
    "anda bhaji": "Egg Bajji",

    # Tea
    "ചായ": "Tea",
    "ഒരു ചായ": "Tea",
    "കട്ടൻ ചായ": "Tea",
    "പാൽ ചായ": "Tea",
    "നല്ല ചായ": "Tea",
    "കേരള ചായ": "Tea",
    "ചായയും": "Tea",
    "teas": "Tea",
    "tea": "Tea",
    "chayas": "Tea",
    "chaaya": "Tea",
    "chaya": "Tea",
    "kerala tea": "Tea",

    # Coffee
    "കാപ്പി": "Coffee",
    "ഒരു കാപ്പി": "Coffee",
    "രണ്ട് കാപ്പി": "Coffee",
    "മൂന്ന് കാപ്പി": "Coffee",
    "നാല് കാപ്പി": "Coffee",
    "അഞ്ച് കാപ്പി": "Coffee",
    "ഒരു കപ്പ് കാപ്പി": "Coffee",
    "രണ്ട് കപ്പ് കാപ്പി": "Coffee",
    "മൂന്ന് കപ്പ് കാപ്പി": "Coffee",
    "നാല് കപ്പ് കാപ്പി": "Coffee",
    "ഫിൽട്ടർ കാപ്പി": "Coffee",
    "കട്ടൻ കാപ്പി": "Coffee",
    "പാൽ കാപ്പി": "Coffee",
    "കാപ്പിയും": "Coffee",
    "കാപ്പി വേണം": "Coffee",
    "കാപ്പി തരൂ": "Coffee",
    "കോഫി": "Coffee",
    "ഒരു കോഫി": "Coffee",
    "രണ്ട് കോഫി": "Coffee",
    "മൂന്ന് കോഫി": "Coffee",
    "നാല് കോഫി": "Coffee",
    "ഒരു കപ്പ് കോഫി": "Coffee",
    "രണ്ട് കപ്പ് കോഫി": "Coffee",
    "മൂന്ന് കപ്പ് കോഫി": "Coffee",
    "നാല് കപ്പ് കോഫി": "Coffee",
    "ഫിൽട്ടർ കോഫി": "Coffee",
    "കട്ടൻ കോഫി": "Coffee",
    "പാൽ കോഫി": "Coffee",
    "കോഫിയും": "Coffee",
    "കോഫി വേണം": "Coffee",
    "കോഫി തരൂ": "Coffee",
    "ചാപ്പി": "Coffee",
    "ചാപ്പിയും": "Coffee",
    "ചാപ്പി വേണം": "Coffee",
    "coffees": "Coffee",
    "coffee": "Coffee",
    "cofee": "Coffee",
    "coffie": "Coffee",
    "koffee": "Coffee",
    "coffi": "Coffee",
    "cofi": "Coffee",
    "kopi": "Coffee",
    "coffe": "Coffee",
    "kaapi": "Coffee",
    "kaappi": "Coffee",
    "kappi": "Coffee",
    "kappii": "Coffee",
    "kaapii": "Coffee",
    "kaapie": "Coffee",
    "kaaphi": "Coffee",
    "kaafi": "Coffee",
    "copy": "Coffee",
    "copies": "Coffee",
    "filter coffee": "Coffee",
    "filter kaapi": "Coffee",
    "filter kaappi": "Coffee",
    "filter kappi": "Coffee",
    "chukku kaapi": "Coffee",
    "chukku kaappi": "Coffee",
}

# Malayalam & Number Words (Digits, Words, Units)
MALAYALAM_NUMBER_MAP: Dict[str, int] = {
    # Malayalam Words & Units
    "ഒരു": 1, "ഒന്ന്": 1, "ഒരെണ്ണം": 1, "ഒന്നാമത്തെ": 1, "ഒരു എണ്ണം": 1, "ഒരു കപ്പ്": 1, "ഒരു പ്ലേറ്റ്": 1, "ഒരു കഷണം": 1, "ഒരു പീസ്": 1,
    "രണ്ട്": 2, "രണ്ടെണ്ണം": 2, "രണ്ടാമത്തെ": 2, "രണ്ടെണ്ണവും": 2, "രണ്ടും": 2, "രണ്ട് എണ്ണം": 2, "രണ്ട് കപ്പ്": 2, "രണ്ട് പ്ലേറ്റ്": 2, "രണ്ട് കഷണം": 2, "രണ്ട് പീസ്": 2,
    "മൂന്ന്": 3, "മൂന്നു": 3, "മൂന്നെണ്ണം": 3, "മൂന്നാമത്തെ": 3, "മൂന്നെണ്ണവും": 3, "മൂന്നും": 3, "മൂന്ന് എണ്ണം": 3, "മൂന്നു എണ്ണം": 3, "മൂന്ന് കപ്പ്": 3, "മൂന്ന് പ്ലേറ്റ്": 3, "മൂന്ന് കഷണം": 3, "മൂന്ന് പീസ്": 3,
    "നാല്": 4, "നാലെണ്ണം": 4, "നാലാമത്തെ": 4, "നാലെണ്ണവും": 4, "നാലും": 4, "നാല് എണ്ണം": 4, "നാല് കപ്പ്": 4, "നാല് പ്ലേറ്റ്": 4, "നാല് കഷണം": 4,
    "അഞ്ച്": 5, "അഞ്ചെണ്ണം": 5, "അഞ്ചാമത്തെ": 5, "അഞ്ചെണ്ണവും": 5, "അഞ്ചും": 5, "അഞ്ച് എണ്ണം": 5, "അഞ്ച് കപ്പ്": 5, "അഞ്ച് പ്ലേറ്റ്": 5, "അഞ്ച് കഷണം": 5,
    "ആറ്": 6, "ആറെണ്ണം": 6, "ആറും": 6, "ആറ് എണ്ണം": 6, "ആറ് കപ്പ്": 6, "ആറ് പ്ലേറ്റ്": 6,
    "ഏഴ്": 7, "ഏഴെണ്ണം": 7, "ഏഴും": 7, "ഏഴ് എണ്ണം": 7, "ഏഴ് കപ്പ്": 7, "ഏഴ് പ്ലേറ്റ്": 7,
    "എട്ട്": 8, "എട്ടെണ്ണം": 8, "എട്ടും": 8, "എട്ട് എണ്ണം": 8, "എട്ട് കപ്പ്": 8, "എട്ട് പ്ലേറ്റ്": 8,
    "ഒൻപത്": 9, "ഒമ്പത്": 9, "ഒൻപതെണ്ണം": 9, "ഒമ്പതെണ്ണം": 9, "ഒമ്പതും": 9, "ഒമ്പത് എണ്ണം": 9,
    "പത്ത്": 10, "പത്തെണ്ണം": 10, "പത്തും": 10, "പത്ത് എണ്ണം": 10,
    "പതിനൊന്ന്": 11, "പന്ത്രണ്ട്": 12, "പതിമൂന്ന്": 13, "പതിനാല്": 14, "പതിനഞ്ച്": 15,
    "ഇരുപത്": 20,

    # Manglish Words & Units
    "oru": 1, "onnu": 1, "onn": 1, "orennam": 1, "oru ennam": 1, "1 ennam": 1, "1 എണ്ണം": 1, "oru piece": 1, "oru cup": 1, "oru plate": 1,
    "randu": 2, "rendu": 2, "rand": 2, "rend": 2, "randennam": 2, "rendennam": 2, "randu ennam": 2, "2 ennam": 2, "2 എണ്ണം": 2, "randu piece": 2, "randu cup": 2, "randu plate": 2,
    "moonu": 3, "moonnu": 3, "moonn": 3, "munnu": 3, "moonennam": 3, "moonu ennam": 3, "moonnu ennam": 3, "3 ennam": 3, "3 എണ്ണം": 3, "moonu piece": 3, "moonnu piece": 3, "moonu cup": 3, "moonu plate": 3,
    "naalu": 4, "nalu": 4, "naal": 4, "nal": 4, "naalennam": 4, "naalu ennam": 4, "4 ennam": 4, "4 എണ്ണം": 4, "naalu piece": 4, "naalu cup": 4, "naalu plate": 4,
    "anchu": 5, "anji": 5, "anch": 5, "anj": 5, "anchennam": 5, "anchu ennam": 5, "5 ennam": 5, "5 എണ്ണം": 5, "anchu piece": 5, "anchu cup": 5, "anchu plate": 5,
    "aaru": 6, "aar": 6, "aarennam": 6, "aaru ennam": 6, "aaru piece": 6, "aaru cup": 6, "aaru plate": 6,
    "ezhu": 7, "yelu": 7, "ezhennam": 7, "ezhu ennam": 7, "ezhu piece": 7, "ezhu cup": 7, "ezhu plate": 7,
    "ettu": 8, "ettennam": 8, "ettu ennam": 8, "ettu piece": 8, "ettu cup": 8, "ettu plate": 8,
    "onpathu": 9, "ompathu": 9, "onpadhu": 9, "ompathennam": 9, "onpathu ennam": 9,
    "pathu": 10, "pathennam": 10, "pathu ennam": 10, "pathu piece": 10, "pathu cup": 10,

    # English Numbers
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8, "9": 9, "10": 10
}


def clean_malayalam_text(text: str) -> str:
    """Normalizes Unicode text and strips excessive punctuation."""
    if not text:
        return ""
    text = unicodedata.normalize("NFC", text)
    # Remove surrounding quotes, punctuation
    text = re.sub(r'[?.,!;:"\'\(\)]', ' ', text)
    return " ".join(text.split()).strip()


def normalize_product_name(raw_name: str) -> Optional[str]:
    """
    Clean product normalization / alias resolution layer.
    Maps variations to canonical database products (e.g. 'uzhunnu vada', 'മേടു വട', 'medu vada' -> 'Medhu Vada').
    """
    if not raw_name:
        return None
    clean = clean_malayalam_text(raw_name).lower().strip()

    # 1. Exact canonical name match
    for canon in MENU_CANONICAL_NAMES:
        if canon.lower() == clean:
            return canon

    # 2. Exact alias match
    if clean in MALAYALAM_PRODUCT_ALIASES:
        return MALAYALAM_PRODUCT_ALIASES[clean]

    # 3. Multi-word and substring alias match (longest alias first)
    for alias, canon in sorted(MALAYALAM_PRODUCT_ALIASES.items(), key=lambda x: len(x[0]), reverse=True):
        if alias in clean or clean in alias:
            return canon

    return None


def validate_and_resolve_db_product(raw_name_or_alias: str, db: Any) -> Optional[Product]:
    """
    Strict Database Validation Layer:
    1. Normalizes input alias to canonical product name.
    2. Queries database for available=True product matching canonical name or product ID.
    3. Returns the authenticated Product object or None.
    Never invents or trusts arbitrary names from LLMs without DB validation.
    """
    if not raw_name_or_alias or not db:
        return None

    canonical_name = normalize_product_name(raw_name_or_alias)
    all_available = db.query(Product).filter(Product.available == True).all()

    if canonical_name:
        for p in all_available:
            if p.name.lower() == canonical_name.lower():
                return p

    clean = clean_malayalam_text(raw_name_or_alias).lower().strip()
    for p in all_available:
        if p.name.lower() == clean or p.name.lower() in clean or clean in p.name.lower():
            return p

    return None


def extract_malayalam_quantity(text: str) -> Optional[int]:
    """Extracts spoken quantity from Malayalam, Manglish, or English text."""
    if not text:
        return None
    t_clean = clean_malayalam_text(text).lower()

    # 1. Check multi-word number phrases first (e.g. "രണ്ട് എണ്ണം", "two cups", "oru piece", "randu piece")
    for k, v in sorted(MALAYALAM_NUMBER_MAP.items(), key=lambda x: len(x[0]), reverse=True):
        if " " in k:
            if re.search(r'(?:^|\s)' + re.escape(k) + r'(?:$|\s)', t_clean):
                return v

    # 2. Check digits
    digit_match = re.search(r'\b(\d+)\b', t_clean)
    if digit_match:
        val = int(digit_match.group(1))
        if 1 <= val <= 100:
            return val

    # 3. Check individual words
    words = t_clean.split()
    for w in words:
        if w in MALAYALAM_NUMBER_MAP:
            return MALAYALAM_NUMBER_MAP[w]

    # 4. Check subphrases
    for k, v in sorted(MALAYALAM_NUMBER_MAP.items(), key=lambda x: len(x[0]), reverse=True):
        if f" {k} " in f" {t_clean} " or t_clean.startswith(f"{k} ") or t_clean.endswith(f" {k}"):
            return v

    return None


def extract_malayalam_remove_quantity(text: str) -> Optional[int]:
    """
    Extracts the exact quantity to remove from Malayalam partial removal phrases:
    Examples:
    - "നാല് ഉഴുന്നുവടയിൽ നിന്ന് രണ്ട് എണ്ണം മാറ്റൂ" -> 2
    - "നാല് വടയിൽ നിന്ന് മൂന്ന് എണ്ണം മാറ്റൂ" -> 3
    - "അതിൽ നിന്ന് മൂന്ന് എണ്ണം മാറ്റൂ" -> 3
    - "അതിൽ നിന്ന് രണ്ട് മാറ്റൂ" -> 2
    - "മൂന്ന് ചായ മാറ്റൂ" -> 3
    - "ഒരു വട മാറ്റൂ" -> 1
    - "രണ്ട് എണ്ണം മാറ്റൂ" -> 2
    - "വട വേണ്ട" -> None (Full removal)
    """
    t = clean_malayalam_text(text).lower()

    # If phrase contains 'നിന്ന്' / 'ninnu' (e.g. "നാല് വടയിൽ നിന്ന് മൂന്ന് എണ്ണം മാറ്റൂ"),
    # the target removal quantity is specified AFTER 'നിന്ന്'
    for separator in ["നിന്ന്", "നിന്നും", "ninnu", "ninnum"]:
        if separator in t:
            after_sep = t[t.find(separator) + len(separator):].strip()
            qty_after = extract_malayalam_quantity(after_sep)
            if qty_after is not None:
                return qty_after

    # If no 'നിന്ന്' pattern, extract any explicit quantity in the removal phrase
    pure_full_remove = any(t == phrase or t.endswith(phrase) for phrase in ["വേണ്ട", "മാറ്റിക്കളയൂ", "കളയൂ", "ഒഴിവാക്കൂ", "remove", "delete"])
    qty = extract_malayalam_quantity(t)
    if pure_full_remove and qty is None:
        return None
    return qty


class GeminiNLUService:
    """
    Context-Aware Gemini NLU Service for Malayalam Restaurant Kiosk with Deterministic Fallback.
    """
    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        self.api_key = api_key if api_key is not None else settings.GEMINI_API_KEY
        self.model_name = model_name or settings.GEMINI_MODEL or "gemini-1.5-flash"
        self.api_url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model_name}:generateContent"

    async def parse_utterance(
        self,
        transcript: str,
        current_state: str = "MENU",
        selected_product_name: Optional[str] = None,
        cart_summary: Optional[str] = None
    ) -> GeminiNLUResult:
        """
        Parses customer utterance using Gemini API if key is available,
        falling back seamlessly to high-accuracy local Malayalam NLU parser.
        """
        if not transcript or not transcript.strip():
            return GeminiNLUResult(intent="unclear", confidence=0.0)

        # 1. If Gemini API key is configured, call Gemini API with strict JSON schema
        if self.api_key and self.api_key.strip():
            try:
                gemini_res = await self._call_gemini_api(
                    transcript=transcript,
                    current_state=current_state,
                    selected_product_name=selected_product_name,
                    cart_summary=cart_summary
                )
                if gemini_res and gemini_res.intent != "unclear":
                    return gemini_res
            except Exception as e:
                logger.warning(f"Gemini API call notice, falling back to local Malayalam NLU: {e}")

        # 2. Local High-Accuracy Deterministic Malayalam/Manglish NLU Parser
        return self._local_malayalam_parse(
            transcript=transcript,
            current_state=current_state,
            selected_product_name=selected_product_name
        )

    def parse_utterance_sync(
        self,
        transcript: str,
        current_state: str = "MENU",
        selected_product_name: Optional[str] = None,
        cart_summary: Optional[str] = None
    ) -> GeminiNLUResult:
        """Synchronous wrapper for parse_utterance."""
        if not transcript or not transcript.strip():
            return GeminiNLUResult(intent="unclear", confidence=0.0)

        if self.api_key and self.api_key.strip():
            try:
                with httpx.Client(timeout=8.0) as client:
                    gemini_res = self._call_gemini_api_sync(
                        client=client,
                        transcript=transcript,
                        current_state=current_state,
                        selected_product_name=selected_product_name,
                        cart_summary=cart_summary
                    )
                    if gemini_res and gemini_res.intent != "unclear":
                        return gemini_res
            except Exception as e:
                logger.warning(f"Gemini sync call notice, falling back to local Malayalam NLU: {e}")

        return self._local_malayalam_parse(
            transcript=transcript,
            current_state=current_state,
            selected_product_name=selected_product_name
        )

    async def _call_gemini_api(
        self,
        transcript: str,
        current_state: str,
        selected_product_name: Optional[str],
        cart_summary: Optional[str]
    ) -> Optional[GeminiNLUResult]:
        """Calls Gemini generateContent REST API."""
        prompt = self._build_gemini_prompt(transcript, current_state, selected_product_name, cart_summary)

        headers = {
            "Content-Type": "application/json"
        }
        params = {
            "key": self.api_key.strip()
        }
        body = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt}
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.0,
                "responseMimeType": "application/json"
            }
        }

        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.post(
                self.api_url,
                headers=headers,
                params=params,
                json=body
            )
            if response.status_code == 200:
                res_json = response.json()
                text_content = res_json["candidates"][0]["content"]["parts"][0]["text"]
                return self._parse_gemini_json(text_content)
        return None

    def _call_gemini_api_sync(
        self,
        client: httpx.Client,
        transcript: str,
        current_state: str,
        selected_product_name: Optional[str],
        cart_summary: Optional[str]
    ) -> Optional[GeminiNLUResult]:
        """Synchronous Gemini REST API call."""
        prompt = self._build_gemini_prompt(transcript, current_state, selected_product_name, cart_summary)
        headers = {"Content-Type": "application/json"}
        params = {"key": self.api_key.strip()}
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.0,
                "responseMimeType": "application/json"
            }
        }
        response = client.post(self.api_url, headers=headers, params=params, json=body)
        if response.status_code == 200:
            res_json = response.json()
            text_content = res_json["candidates"][0]["content"]["parts"][0]["text"]
            return self._parse_gemini_json(text_content)
        return None

    def _build_gemini_prompt(
        self,
        transcript: str,
        current_state: str,
        selected_product_name: Optional[str],
        cart_summary: Optional[str]
    ) -> str:
        canonical_list = ", ".join(f'"{name}"' for name in MENU_CANONICAL_NAMES)
        return f"""You are the Natural Language Understanding (NLU) engine for "Vainneram" (വൈന്നേരം), a voice-first Kerala evening delicacy restaurant kiosk.
The customer speaks in conversational Malayalam, Manglish, English, or mixed languages.

ALLOWED CANONICAL MENU PRODUCTS:
[{canonical_list}]

CRITICAL PRODUCT ALIAS RULES:
- "Medhu Vada", "Medu Vada", "Medhuvada", "Meduvada", "Uzhunnu Vada", "Uzhunnuvada", "Uzhunnu", "ഉഴുന്നുവട", "ഉഴുന്ന് വട", "മേദു വട", "മേടു വട" MUST ALL resolve to "Medhu Vada".
- "Pazham Pori", "Ethakka Appam", "പഴംപൊരി", "ഏത്തക്കാപ്പം" -> "Pazham Pori".
- "Ulli Vada", "Onion Vada", "ഉള്ളിവട" -> "Ulli Vada".
- "Parippu Vada", "Dal Vada", "പരിപ്പുവട" -> "Parippu Vada".
- "Mulaku Bajji", "Mulak Bajji", "Chilli Bajji", "മുളകുബജ്ജി", "മുളക് ബജ്ജി" -> "Mulaku Bajji".
- "Egg Bajji", "Egg Bhajji", "Egg Baji", "Mutta Bajji", "Mutta Bhajji", "Mutta Baji", "mutta bajji", "mutta bhaji", "mutta baji", "മുട്ടബജ്ജി", "മുട്ട ബജ്ജി", "മുട്ട ബജി", "മുട്ട ഭജി" -> "Egg Bajji".
- "Chicken Cutlet", "ചിക്കൻ കട്ട്ലറ്റ്" -> "Chicken Cutlet".
- "Tea", "Chaya", "ചായ" -> "Tea".
- "Coffee", "Kaappi", "Kaapi", "Kappi", "Kappii", "Cofee", "Coffie", "Koffee", "Coffi", "Kaapii", "Kaapie", "Kaaphi", "Kaafi", "കാപ്പി", "കാപ്പി വേണം", "കാപ്പി തരൂ" -> "Coffee".
- "Paal Kappa & Fish Curry", "Paal Kappa", "Paal Kappayum Meen Curry", "Paal Kappayum Meen Curryyum", "Paal Kappa Meen Curry", "Pall Kappa", "Pal Kappa", "Kappa", "കപ്പയും മീൻ കറിയും", "പാൽ കപ്പയും മീൻ കറിയും", "കപ്പ മീൻ കറി" -> "Paal Kappa & Fish Curry".

ALLOWED INTENTS:
- "greeting": Customer greeting (ഹലോ, നമസ്കാരം, ഹായ്, hello)
- "select_product": Customer selects or orders item(s) without or with quantity (e.g. "എനിക്ക് രണ്ട് ഉഴുന്നുവട വേണം", "ഒരു ചായ", "ഉഴുന്നുവട വേണം", "3 kaappi venam", "3 kaapi venam", "3 kappi venam", "3 coffee venam", "enikk 3 kaappi venam", "enikku 3 kaappi venam", "moonnu kaappi venam", "naalu kaappi venam", "randu kaappi venam", "oru kaappi venam", "anchu kaappi venam", "enikk 3 mutta bajji venam", "3 mutta bajji venam", "4 mutta bajji venam", "moonnu mutta bajji venam", "naalu mutta bajji venam", "randu mutta bajji venam", "oru mutta bajji venam", "enikk egg bajji venam", "enikk 3 egg bajji venam", "മുട്ട ബജി", "മുട്ട ബജ്ജി", "മുട്ട ഭജി", "Can I get three coffees?", "I want four coffees.")
- "add_to_cart": Customer adds more items (e.g. "ഒരു ചായ കൂടി ചേർക്കൂ", "രണ്ട് ഉഴുന്നുവട കൂടി വേണം")
- "set_quantity": Customer specifies quantity in ASKING_QUANTITY state (e.g. "രണ്ട്", "മൂന്ന്", "ഒന്ന്", "two", "three", "four")
- "change_quantity": Customer adjusts quantity
- "remove_from_cart": Customer wants to remove an item or reduce quantity (e.g. "paal kappayum meen curryyum maatanam", "paal kappa maatanam", "coffee maatanam", "kaappi maatanam", "tea maatanam", "3 kaappi maatanam", "3 tea maatanam", "3 mutta bajji maatanam", "3 mulaku bajji maatuka", "3 mulaku bajji maattuka", "3 mulaku bajji kalayuka", "3 mulaku bajji kalayu", "moonnu mulaku bajji maatuka", "mulaku bajji 3 ennam maatuka", "3 മുളക് ബജ്ജി മാറ്റുക", "3 മുളക് ബജ്ജി കളയുക", "മൂന്ന് ചായ മാറ്റൂ", "വട വേണ്ട", "നാല് ഉഴുന്നുവടയിൽ നിന്ന് രണ്ട് എണ്ണം മാറ്റൂ")
- "view_cart": Customer asks what items were ordered or asks to see/list cart items (e.g. "entokkeyanu order cheythath?", "എന്തൊക്കെയാണ് ഓർഡർ ചെയ്തത്?", "What did I order?", "What's in my cart?", "എന്റെ ഓർഡർ ഒന്ന് പറയാമോ?", "ഞാൻ എന്തൊക്കെയാണ് ഓർഡർ ചെയ്തത്?", "ente cart il enthokkeyanu?", "order onnu parayamo?", "cart il enthokkeyundu?", "എന്റെ ഓർഡർ എന്താണ്?", "എന്റെ കാർട്ടിൽ എന്തൊക്കെയുണ്ട്?")
- "finish_ordering": Customer is done ordering or wants to proceed with current order when asked if they want anything else (e.g. "വേണ്ട", "വേണ്ടാ", "വേണ്ട, അത്ര മതി", "ഇനി വേണ്ട", "ഒന്നും വേണ്ട", "മതി", "അത്രയും മതി", "അത്ര മതി", "അത് മതി", "Venda", "mathi", "athrayum mathi", "athra mathi", "vendaa mathi", "no", "that's all", "nothing else", "I'm done", "no more", "bill please")
- "continue_ordering": Customer wants to browse/add more (e.g. "അതെ", "വേണം", "yes")
- "confirm_order": Customer confirms order at final confirmation / cart stage (e.g. "അതെ", "ശരി", "തുടങ്ങാം", "ചെയ്യാം", "ഓക്കേ", "ആ മതി", "ആഹ് മതി", "മതി", "ഇത്രയും മതി", "ഓർഡർ ചെയ്തോ", "ഓർഡർ ഇട്ടോ", "ഓർഡർ ചെയ്യുക", "ഓർഡർ ചെയ്യാം", "aah mathi", "aa mathi", "mathi", "mathi ithrayum", "ithrayum mathi", "order cheyyuka", "order cheytho", "order cheyyu", "order itto", "order ittu", "order cheytholu", "cheytholu", "sheri", "yes", "confirm", "okay", "go ahead", "proceed", "place the order")
- "reject_order_confirmation": Customer rejects confirmation or wants changes (e.g. "വേണ്ട", "ഇല്ല", "മാറ്റണം", "no", "change")
- "cancel_order": Customer cancels order (e.g. "ക്യാൻസൽ", "റദ്ദാക്കുക", "cancel")
- "ask_menu": Customer asks about menu or category items (e.g. "എന്തൊക്കെയാണ് മെനുവിൽ ഉള്ളത്?", "മെനുവിൽ എന്തുണ്ട്?", "എന്തൊക്കെയുണ്ട്?", "what is on the menu?", "What snacks do you have?", "What beverages do you have?")
- "ask_product_price": Customer asks price of item (e.g. "ഉഴുന്നുവട എത്ര രൂപയാണ്?", "Medhu Vada price?", "വില എത്ര?", "What is the price of Coffee?", "How much is Tea?", "How much is Coffee?") -> DO NOT add item
- "ask_product_info": Customer asks details or availability (e.g. "ഉഴുന്നുവട ഉണ്ടോ?", "is it available?") -> DO NOT add item
- "ask_product_availability": Customer asks if product is available (e.g. "Do you have Coffee?", "Is Coffee available?", "ചായ ഉണ്ടോ?") -> DO NOT add item
- "out_of_scope": The customer asks general questions or anything unrelated to the restaurant order/menu (e.g. general knowledge, "What is the capital of India?", "What is the capital of India", weather, "What is the weather today?", "What's the weather today?", politics, "Who is the Prime Minister of India?", "Who is the president of India?", jokes, "Tell me a joke", "Can you tell me a joke?", "Tell me a story", "What time is it?", "Who won the match?", "How old are you?", "Explain Python", "What is artificial intelligence?", "Can you help me with my homework?", math calculations, coding, chit-chat, personal questions, opinions, life advice, history, geography). The kiosk is ONLY an ordering assistant. You MUST return "out_of_scope" for ALL unrelated queries. Do NOT answer the question.
- "unclear": Inaudible or unclear speech

CONVERSATION CONTEXT:
- CURRENT STATE: {current_state}
- ACTIVE PRODUCT DISCUSSED: {selected_product_name or 'None'}
- CART ITEMS: {cart_summary or 'Empty'}

CONTEXT RULES:
1. If CURRENT STATE == "ASKING_QUANTITY" and customer says a number (e.g. "രണ്ട്", "2", "two", "three", "four"), return intent: "set_quantity", quantity: 2 for the active product.
2. If CURRENT STATE == "ASKING_ANYTHING_ELSE" and customer says a finish/proceed phrase (e.g. "മതി", "അത്രയും മതി", "അത്ര മതി", "അത് മതി", "വേണ്ട", "വേണ്ടാ", "ഒന്നും വേണ്ട", "ഇനി വേണ്ട", "mathi", "athrayum mathi", "athra mathi", "venda", "vendaa", "onnum venda", "ini venda", "vendaa mathi", "no", "that's all", "nothing else", "I'm done", "done", "finish"), return intent: "finish_ordering".
3. If CURRENT STATE in ["ASKING_ORDER_CONFIRMATION", "CART"] and customer says a confirmation phrase (e.g. "aah mathi", "aa mathi", "mathi", "mathi ithrayum", "ithrayum mathi", "order cheyyuka", "order cheytho", "order cheyyu", "order itto", "order ittu", "order cheytholu", "cheytholu", "sheri", "ശരി", "ആ മതി", "ആഹ് മതി", "മതി", "ഇത്രയും മതി", "ഓർഡർ ചെയ്തോ", "ഓർഡർ ഇട്ടോ", "ഓർഡർ ചെയ്യാം", "ശരി ഓർഡർ ചെയ്യാം", "ഓർഡർ ചെയ്തോളൂ", "ചെയ്തോളൂ", "yes", "yes please", "okay", "ok", "sure", "go ahead", "confirm", "proceed", "place the order", "yes place it", "thats correct"), return intent: "confirm_order".
4. If customer asks what was ordered or asks to view/list cart items (e.g. "entokkeyanu order cheythath?", "എന്തൊക്കെയാണ് ഓർഡർ ചെയ്തത്?", "What did I order?", "What's in my cart?", "എന്റെ ഓർഡർ ഒന്ന് പറയാമോ?", "ente cart il enthokkeyanu?"), return intent: "view_cart".
5. If CURRENT STATE == "ASKING_ANYTHING_ELSE" and customer orders items (e.g. "അതെ, രണ്ട് ഉഴുന്നുവട കൂടി വേണം"), return intent: "add_to_cart" or "select_product".
6. If customer asks price ("ഉഴുന്നുവട എത്ര രൂപയാണ്?", "How much is Coffee?") or availability ("ഉഴുന്നുവട ഉണ്ടോ?", "Do you have Coffee?"), return "ask_product_price" or "ask_product_availability". DO NOT treat as an order.
7. If customer says "ചായ വേണ്ട, കാപ്പി വേണം", recognize that customer rejects Tea and orders Coffee.
8. CRITICAL REMOVAL PRIORITY: When a product name appears with removal/modification expressions ("maatanam", "maattanam", "maattuka", "maatti", "kalayuka", "kalayanam", "ozhivakkanam", "remove", "remove cheyyuka", "vendathilla", "venda", "മാറ്റുക", "മാറ്റണം", "കളയുക", "കളയണം", "ഒഴിവാക്കുക", "ഒഴിവാക്കണം", "കുറയ്ക്കുക"), REMOVE intent MUST ALWAYS take priority over ADD intent. Return intent: "remove_from_cart", product: "<canonical_product_name>", quantity: <quantity_to_remove>. DO NOT interpret as "add_to_cart" or "select_product".
9. STRICT ORDERING ASSISTANT ONLY: If customer asks ANY question or speaks about anything unrelated to ordering/menu (such as "What is the capital of India?", "What is the weather today?", "Who is the Prime Minister of India?", "Who is the president of India?", "Tell me a joke", "Can you tell me a joke?", "What time is it?", "Tell me a story", "Who won the match?", "How old are you?", "Explain Python", "What is artificial intelligence?", "Can you help me with my homework?", math, news, sports, politics, chit-chat), return intent: "out_of_scope". NEVER classify an unrelated question as select_product, add_to_cart, ask_menu, ask_product_info, finish_ordering, confirm_order, cancel_order, change_quantity, set_quantity, or unclear.
10. MANGLISH / MALAYALAM COFFEE & EGG BAJJI ORDERS: Natural requests like "3 kaappi venam", "3 kaapi venam", "3 kappi venam", "3 coffee venam", "enikk 3 kaappi venam", "enikku 3 kaappi venam", "moonnu kaappi venam", "randu kaappi venam", "naalu kaappi venam", "oru kaappi venam", "anchu kaappi venam", "enikk 3 mutta bajji venam", "3 mutta bajji venam", "4 mutta bajji venam", "moonnu mutta bajji venam", "naalu mutta bajji venam", "randu mutta bajji venam", "oru mutta bajji venam", "enikk egg bajji venam", "enikk 3 egg bajji venam", "മുട്ട ബജി", "മുട്ട ബജ്ജി", "മുട്ട ഭജി" MUST return intent: "select_product" (or "add_to_cart") with the exact canonical product and extracted quantity. NEVER return "unclear" for valid product requests.
11. IN-SCOPE RESTAURANT INQUIRIES: Inquiries about menu ("What snacks do you have?", "What beverages do you have?"), pricing ("How much is Coffee?", "What is the price of Coffee?"), availability ("Do you have Coffee?", "Is Coffee available?"), or current order ("What did I order?", "What's in my cart?") are valid IN-SCOPE questions. Do NOT classify them as out_of_scope.

CUSTOMER UTTERANCE: "{transcript}"

Return ONLY a valid JSON object strictly matching this schema:
{{
  "intent": "<intent_name>",
  "items": [
    {{
      "product": "<canonical_menu_name_or_null>",
      "quantity": <int_or_null>
    }}
  ],
  "quantity": <int_or_null>,
  "confidence": <float_between_0_and_1>,
  "notes": "<short explanation>"
}}
"""

    def _parse_gemini_json(self, raw_text: str) -> Optional[GeminiNLUResult]:
        try:
            clean = raw_text.strip()
            if clean.startswith("```json"):
                clean = clean[7:]
            if clean.startswith("```"):
                clean = clean[3:]
            if clean.endswith("```"):
                clean = clean[:-3]
            clean = clean.strip()
            data = json.loads(clean)

            items = []
            for it in data.get("items", []):
                raw_p_name = it.get("product") or it.get("product_name")
                canon_name = normalize_product_name(raw_p_name) if raw_p_name else None

                items.append(GeminiItemEntity(
                    product=canon_name,
                    product_name=canon_name,
                    quantity=it.get("quantity"),
                    action=it.get("action", "ADD")
                ))

            main_qty = data.get("quantity")
            if main_qty is None and items and items[0].quantity is not None:
                main_qty = items[0].quantity

            matched_p = items[0].product if items and items[0].product else None

            return GeminiNLUResult(
                intent=data.get("intent", "unclear"),
                items=items,
                quantity=main_qty,
                matched_product_name=matched_p,
                confidence=float(data.get("confidence", 0.95)),
                notes=data.get("notes"),
                raw_response=raw_text
            )
        except Exception as e:
            logger.warning(f"Error parsing Gemini JSON output: {e}")
            return None

    def _local_malayalam_parse(
        self,
        transcript: str,
        current_state: str = "IDLE",
        selected_product_name: Optional[str] = None
    ) -> GeminiNLUResult:
        """
        Deterministic, local Malayalam & Manglish semantic parser.
        Handles all natural variations, multi-item orders, quantity extraction, questions, and cart removals.
        """
        from backend.voice.nlu import (
            is_out_of_scope as legacy_is_out_of_scope,
            is_ask_menu as legacy_is_ask_menu,
            is_ask_price as legacy_is_ask_price,
            is_ask_availability as legacy_is_ask_availability,
            is_ask_info as legacy_is_ask_info,
            is_ask_recommendation as legacy_is_ask_recommendation,
            is_ask_pairing as legacy_is_ask_pairing,
            is_ask_budget as legacy_is_ask_budget,
            is_ask_cart as legacy_is_ask_cart,
            is_ask_total as legacy_is_ask_total,
            is_remove_from_cart as legacy_is_remove_from_cart,
            is_order_confirmed as legacy_is_order_confirmed,
            is_confirmation_rejected as legacy_is_confirmation_rejected,
            is_affirmative as legacy_is_affirmative,
            is_negative as legacy_is_negative,
            is_cancel as legacy_is_cancel,
            match_product as legacy_match_product,
        )

        t = clean_malayalam_text(transcript).lower()
        extracted_qty = extract_malayalam_quantity(transcript)

        # 1. Global CANCEL
        if legacy_is_cancel(transcript) or any(w in t for w in ["cancel", "ക്യാൻസൽ", "റദ്ദാക്കുക", "ക്യാൻസൽ ചെയ്യുക", "റദ്ദാക്കൂ", "വേണ്ട വേണ്ട"]):
            return GeminiNLUResult(intent="cancel_order", confidence=1.0)

        # 2. Greeting / Start (Standalone word checks to avoid false positives on 'chicken', 'something')
        greeting_words = {"ഹലോ", "ഹായ്", "നമസ്കാരം", "സുപ്രഭാതം", "ഗുഡ് മോണിംഗ്", "hello", "hi", "hey", "namaskaram", "good morning", "good afternoon", "good evening", "start"}
        is_standalone_greet = any(w == t or t.startswith(w + " ") or t.endswith(" " + w) or f" {w} " in f" {t} " for w in greeting_words)
        if is_standalone_greet:
            food_tokens = ["ചായ", "കാപ്പി", "പഴം", "വട", "ബജ്ജി", "കട്ട്ലറ്റ്", "കപ്പ", "tea", "coffee", "cutlet", "cutlets", "chicken", "pazham", "vada", "bajji", "kappa", "two", "one", "three", "four"]
            if not any(f in t for f in food_tokens):
                return GeminiNLUResult(intent="greeting", confidence=1.0)

        # 3. Pure Out-of-Scope Detection (Weather, Politics, Jokes, General Trivia, Programming, Sports, Math, Homework, Time, etc.)
        out_of_scope_patterns = [
            "python", "python script", "script", "write a python", "write a script", "write code", "പൈത്തൺ", "programming", "പ്രോഗ്രാമിംഗ്", "coding", "കോഡിംഗ്", "explain python", "what is python",
            "joke", "jokes", "തമാശ", "ഒരു തമാശ", "tell me a joke", "can you tell me a joke", "tell a joke",
            "weather", "കാലാവസ്ഥ", "rain", "മഴ", "temperature", "forecast", "what is the weather", "whats the weather", "what's the weather", "weather today",
            "politics", "രാഷ്ട്രീയം", "who are you", "നീ ആരാണ്", "what is your name", "നിന്റെ പേരെന്താണ്", "നിന്റെ പേര്", "വാട്ട് ഈസ് യുവർ നെയിം", "വാട്ട് ഈസ് യുവർ നെയിം?",
            "സുഖമാണോ", "സുഖം ആണോ", "സുഖമാണോ?", "വിശേഷങ്ങൾ", "വിശേഷം", "എന്തൊക്കെയുണ്ട് വിശേഷം", "sukhamano", "vishesham",
            "prime minister", "പ്രധാനമന്ത്രി", "president", "രാഷ്ട്രപതി", "chief minister", "മുഖ്യമന്ത്രി", "who is the prime minister", "who is the president", "president of india", "prime minister of india",
            "narendra modi", "modi", "മോദി", "poem", "കവിത", "story", "stories", "കഥ", "tell me a story", "tell a story", "movie", "സിനിമ",
            "cricket", "ക്രിക്കറ്റ്", "football", "ഫുട്ബോൾ", "who won", "who won the match", "who won the game", "ആര് ജയിച്ചു", "ആരാണ് ജയിച്ചത്", "ഇന്നലത്തെ കളി", "ഇന്നലത്തെ മാച്ച്",
            "capital of", "തലസ്ഥാനം", "capital of india", "what is the capital of india", "what is the capital", "artificial intelligence", "what is artificial intelligence", "what is ai",
            "search", "how are you", "how old are you", "how old r u", "favorite",
            "how to make", "recipe", "breaking news", "വാർത്ത", "parliament", "did you watch", "tell me about yourself",
            "search something", "search google", "where is", "life advice", "java", "learn java",
            "square root", "cube root", "math", "algebra", "calculate", "solve", "math problem", "who won yesterday",
            "homework", "help me with my homework", "can you help me with my homework", "help with my homework", "help with homework",
            "what time is it", "what time", "what is the time", "whats the time", "what's the time", "time is it", "current time", "what date", "todays date"
        ]
        is_ordering_word_in_t = any(w in t.split() for w in ["mathi", "venda", "vendaa", "sheri", "athe", "illa", "order"])
        is_pure_oos = (legacy_is_out_of_scope(transcript) or any(p in t for p in out_of_scope_patterns)) and not is_ordering_word_in_t
        has_food_order_intent = any(w in t for w in ["give me", "i want", "വേണം", "തരൂ", "ചേർക്കൂ"]) and any(f in t for f in ["ചായ", "കാപ്പി", "പഴം", "വട", "ബജ്ജി", "കട്ട്ലറ്റ്", "കപ്പ", "tea", "coffee", "cutlet", "chicken", "pazham", "vada", "bajji", "kappa", "uzhunnu", "medu", "medhu"])
        
        if is_pure_oos and not has_food_order_intent:
            return GeminiNLUResult(intent="out_of_scope", confidence=1.0)

        # 3b. Contextual general question check (e.g. "What is X?", "Who is Y?", "Explain Z", "Can you help me with W?")
        general_q_starters = [
            "what is", "whats", "what's", "who is", "who was", "who won", "how is", "how are", "how old",
            "where is", "why is", "tell me", "can you tell me", "can you help me with", "explain", "describe"
        ]
        is_general_q = any(t.startswith(prefix) for prefix in general_q_starters)
        has_restaurant_keywords = any(w in t for w in [
            "tea", "coffee", "kaapi", "kaappi", "kappi", "chaya", "chaaya", "pazham", "pori", "vada", "bajji", "cutlet", "kappa", "fish",
            "snack", "snacks", "beverage", "beverages", "drink", "drinks", "food", "dish", "dishes", "item", "items",
            "menu", "cart", "order", "bill", "total", "price", "cost", "rate", "available", "stock", "have", "serve",
            "recommend", "suggest", "much", "many", "pair", "pairings", "cup", "cups", "plate", "plates", "piece", "pieces",
            "mathi", "venda", "sheri", "athe", "illa", "venam", "tharu", "undo", "undoo"
        ])
        if is_general_q and not has_restaurant_keywords:
            return GeminiNLUResult(intent="out_of_scope", confidence=1.0)

        # 4. Disambiguation check for generic category terms (e.g. "vada", "വട", "bajji", "ബജ്ജി")
        if t in ["vada", "വട", "wada", "vadas", "vadai"]:
            return GeminiNLUResult(intent="disambiguate_category", notes="vada", confidence=1.0)
        if t in ["bajji", "ബജ്ജി", "baji", "bhaji", "bajjis"]:
            return GeminiNLUResult(intent="disambiguate_category", notes="bajji", confidence=1.0)

        # 5. Resolve Canonical Product via strict alias mapping
        strict_prod = normalize_product_name(t)

        # 6. Contextual Rejection & Ordering (e.g. "ചായ വേണ്ട, കാപ്പി വേണം", "no tea, give me coffee")
        has_rejection_word = any(w in t for w in ["വേണ്ട", "venda", "dont want", "no"])
        has_ordering_word = any(w in t for w in ["വേണം", "തരൂ", "തരൂവോ", "ചേർക്കൂ", "ഇട്ടോളൂ", "give me", "i want", "venam", "tharu", "add"])

        if has_rejection_word and has_ordering_word:
            for alias, canon in sorted(MALAYALAM_PRODUCT_ALIASES.items(), key=lambda x: len(x[0]), reverse=True):
                if alias in t:
                    alias_idx = t.find(alias)
                    after_alias = t[alias_idx + len(alias):]
                    before_alias = t[:alias_idx]
                    if any(ow in after_alias[:25] for ow in ["വേണം", "തരൂ", "venam", "tharu", "koodi"]) or any(ow in before_alias[-25:] for ow in ["give me", "i want", "add"]):
                        strict_prod = canon
                        is_add = any(w in t for w in ["കൂടി", "കൂടി ചേർക്കൂ", "ഒന്ന് കൂടി", "add more", "one more", "koodi"])
                        return GeminiNLUResult(
                            intent="add_to_cart" if is_add else "select_product",
                            items=[GeminiItemEntity(product=canon, product_name=canon, quantity=extracted_qty)],
                            quantity=extracted_qty,
                            matched_product_name=canon,
                            confidence=0.98
                        )

        # 7. Cart Removal / Modification (TOP PRIORITY: Explicit removal verbs OR "venda" with product/quantity)
        is_explicit_remove = legacy_is_remove_from_cart(transcript) or any(w in t for w in [
            "മാറ്റൂ", "മാറ്റുക", "മാറ്റിക്കളയൂ", "മാറ്റിക്കളയുക", "മാറ്റണം", "മാറ്റിക്കോളൂ", "മാറ്റിക്കോ",
            "കളയൂ", "കളയുക", "കളയണം", "കളഞ്ഞോളൂ", "കളഞ്ഞേക്ക്",
            "എടുത്തു മാറ്റുക", "എടുത്തു കളയുക", "എടുത്തു മാറ്റൂ", "എടുത്തു കളയൂ",
            "ഒഴിവാക്കൂ", "ഒഴിവാക്കുക", "ഒഴിവാക്കണം",
            "കുറയ്ക്കൂ", "കുറയ്ക്കുക", "കുറയ്ക്കണം",
            "remove", "delete", "take away", "minus", "drop",
            "remove cheyyuka", "remove cheyyu", "remove cheyyo",
            "maatuka", "maattuka", "maatu", "maattu", "maatanam", "maattanam", "maattenam", "maatti", "maatuk", "maattuk", "maatey", "maattey", "maattikolloo", "maattiko",
            "mattuka", "mattanam",
            "kalayuka", "kalayu", "kalayanam", "kalayoo", "kalayuk", "eduthu kalayuka", "eduthu maatuka", "eduthu maattuka", "eduthu kalayu", "eduthu maattu",
            "kurakkuka", "kurakku", "kurakkanam", "kurakkoo",
            "ozhivaakkuka", "ozhivakku", "ozhivakkuka", "ozhivakkanam", "ozhivaakkoo",
            "vendathilla"
        ])
        has_venda = any(w in t for w in ["venda", "വേണ്ട", "dont want", "do not want"])
        has_product_or_target = strict_prod is not None or selected_product_name is not None

        if is_explicit_remove or (has_venda and has_product_or_target):
            rem_qty = extract_malayalam_remove_quantity(transcript)
            target_p = strict_prod or selected_product_name
            return GeminiNLUResult(
                intent="remove_from_cart",
                items=[GeminiItemEntity(
                    product=target_p,
                    product_name=target_p,
                    quantity=rem_qty,
                    action="REMOVE"
                )] if target_p else [],
                quantity=rem_qty,
                matched_product_name=target_p,
                confidence=0.98
            )

        # 8. State: ASKING_ANYTHING_ELSE (Negative / Finish vs. Continue vs. Direct Order)
        if current_state == "ASKING_ANYTHING_ELSE":
            has_explicit_food = strict_prod is not None or any(k in t for k in ["ചായ", "കാപ്പി", "പഴം", "വട", "ബജ്ജി", "കട്ട്ലറ്റ്", "കപ്പ", "tea", "coffee", "cutlet", "chicken", "pazham", "vada", "bajji", "kappa", "uzhunnu", "medu", "medhu"])

            if not has_explicit_food:
                # Check for questions first if any
                is_menu_query = legacy_is_ask_menu(transcript) or any(w in t for w in [
                    "എന്തൊക്കെയുണ്ട്", "എന്തൊക്കെ ഉണ്ട്", "മെനുവിൽ എന്തുണ്ട്", "മെനുവിൽ എന്തൊക്കെയുണ്ട്", "മെനു എന്താണ്", "മെനു കാണിക്കൂ",
                    "enthokkeyundu", "enthundu", "what do you have", "what is on the menu", "show menu"
                ])
                if is_menu_query:
                    return GeminiNLUResult(intent="ask_menu", confidence=1.0)

                finish_patterns = [
                    # Malayalam script
                    "മതി", "അത്രയും മതി", "അത്ര മതി", "അത് മതി", "മതി മതി", "മാതി", "അത്രയുമതി", "അത്രമതി", "അതുമതി",
                    "ഇത്രയും മതി", "ഇത്ര മതി", "ഇത്രയുംമതി", "ഇത്രമതി", "ആഹ് മതി", "ആ മതി", "അതെ മതി", "ശരി മതി",
                    "വേണ്ട", "വേണ്ടാ", "വേണ്ടാം", "വേണ്ട അത്ര മതി", "വേണ്ട, അത്ര മതി", "വേണ്ട അത്രയും മതി", "വേണ്ട, അത്രയും മതി", "വേണ്ട നന്ദി",
                    "ഇനി വേണ്ട", "ഒന്നും വേണ്ട", "ഇനി ഒന്നും വേണ്ട", "വേറെ ഒന്നും വേണ്ട", "അതൊന്നും വേണ്ട",
                    "ഓർഡർ ചെയ്യുക", "ഓർഡർ ചെയ്യാം", "ഓർഡർ ചെയ്യൂ", "ഓർഡർ ചെയ്യണം", "ഓർഡർ ചെയ്തോ", "ഓർഡർ ഇട്ടോ", "ഓർഡർ ചെയ്തോളൂ", "ചെയ്തോളൂ",
                    "ഓർഡർ പ്ലേസ് ചെയ്യുക", "ഓർഡർ പ്ലേസ് ചെയ്യാം", "ഓർഡർ പ്ലേസ് ചെയ്യൂ", "ഓർഡർ നൽകാം", "ഓർഡർ പൂർത്തിയാക്കാം",
                    "ബിൽ തരൂ", "ബിൽ കാണിക്കൂ", "ബിൽ തരിക", "ബിൽ പ്ലീസ്",
                    "കാർട്ട് കാണിക്കൂ", "കാർട്ട് ഒന്ന് കാണിക്കൂ", "കാർട്ട് കാണിക്കുക", "കാർട്ടിലേക്ക് പോകാം", "ഇല്ല കാർട്ട് കാണിക്കൂ", "ഇല്ല, കാർട്ട് കാണിക്കൂ",
                    # Manglish & Variations
                    "mathi", "maathi", "mathii", "mathi mathi",
                    "ithrayum mathi", "itrayum mathi", "ithra mathi", "itra mathi", "ithrayummathi", "itrayummathi",
                    "mathi ithrayum", "mathi itrayum",
                    "aah mathi", "aah mathii", "aa mathi", "aa mathii", "athe mathi", "sheri mathi", "shari mathi",
                    "athrayum mathi", "athra mathi", "athre mathi", "athu mathi", "athramathi", "athrayummathi", "athremathi", "athumathi",
                    "venda", "vendaa", "vendam", "vendaaa", "onnum venda", "ini venda", "ini onnum venda", "vendaa mathi", "venda mathi", "venda, mathi", "vendaa, mathi",
                    "order cheyyuka", "order cheyyam", "order cheyyu", "order cheyyanam", "order cheytho", "order itto", "order ittu", "order cheytholu", "cheytholu", "order cheythaal mathi",
                    "order place cheyyuka", "order place cheyyam", "order place cheyyu", "order place cheyyanam", "place order",
                    # English & Common expressions
                    "no", "no thanks", "nothing else", "that's all", "thats all", "that is all", "that's everything", "thats everything",
                    "i'm done", "im done", "no more", "done", "finish", "checkout", "finish and checkout", "illa",
                    "nothing to add", "no that's all", "thats it", "that's it", "i don't need anything else", "i dont need anything else", "nothing more", "no nothing",
                    "bill please", "bill", "proceed to cart", "proceed", "go to cart", "show cart"
                ]
                if any(p == t or t.startswith(p + " ") or f" {p} " in f" {t} " or t.endswith(" " + p) for p in finish_patterns) or legacy_is_negative(transcript):
                    return GeminiNLUResult(intent="finish_ordering", confidence=1.0)

                continue_patterns = [
                    "അതെ", "വേണം", "വേറെ വേണം", "കൂടുതൽ വേണം", "yes", "yeah", "yep", "sure", "more", "athe", "aam", "venam",
                    "something else", "i want something else", "add another item", "yes please", "yes, please", "yes add more",
                    "add more", "browse menu", "browse full menu", "more items", "add items"
                ]
                if any(p == t or t.startswith(p + " ") or f" {p} " in f" {t} " or t.endswith(" " + p) for p in continue_patterns) or legacy_is_affirmative(transcript):
                    return GeminiNLUResult(intent="continue_ordering", confidence=1.0)

        # 9. State: ASKING_ORDER_CONFIRMATION / CART
        if current_state in ["ASKING_ORDER_CONFIRMATION", "CART"]:
            has_food_order = strict_prod is not None or any(k in t for k in ["ചായ", "കാപ്പി", "പഴം", "വട", "ബജ്ജി", "കട്ട്ലറ്റ്", "കപ്പ", "tea", "coffee", "cutlet", "chicken", "uzhunnu", "medu", "medhu"])
            if not has_food_order:
                confirm_patterns = [
                    # Malayalam script
                    "ശരി", "ശരിയാ", "ശരിയാണ്", "അതെ", "അതെ ചെയ്യൂ", "അതെ, ചെയ്യൂ", "ഓക്കേ", "തുടങ്ങാം", "ചെയ്യാം",
                    "സ്ഥിരീകരിക്കാം", "മുന്നോട്ട് പോകാം",
                    "ഇത്രയും മതി", "ഇത്ര മതി", "ഇത്രയുംമതി", "ഇത്രമതി", "ആഹ് മതി", "ആ മതി", "മതി", "മതി മതി", "അതെ മതി",
                    "ഓർഡർ ചെയ്യുക", "ഓർഡർ ചെയ്യാം", "ഓർഡർ ചെയ്യൂ", "ഓർഡർ ചെയ്യണം", "ഓർഡർ ചെയ്തോ", "ഓർഡർ ഇട്ടോ", "ശരി ഓർഡർ ചെയ്യാം", "ഓർഡർ ചെയ്തോളൂ", "ചെയ്തോളൂ",
                    "ഓർഡർ പ്ലേസ് ചെയ്യുക", "ഓർഡർ പ്ലേസ് ചെയ്യാം", "ഓർഡർ പ്ലേസ് ചെയ്യൂ",
                    # Manglish & Variations
                    "sheri", "shari", "sari", "sheriyanu", "shariyaanu", "shariya", "athu sheri", "athusheri",
                    "athe", "athe sheri", "athe order cheyyuka", "athe cheyyu",
                    "ithrayum mathi", "itrayum mathi", "ithra mathi", "itra mathi", "ithrayummathi", "itrayummathi",
                    "mathi ithrayum", "mathi itrayum", "mathiithrayum",
                    "aah mathi", "aah mathii", "aa mathi", "aa mathii", "athe mathi",
                    "mathi", "mathii", "mathi mathi",
                    "okay", "oke", "okke", "ok", "k", "yes", "yes please", "sure", "go ahead", "proceed", "confirm", "confirm order", "place the order", "place order", "yes place it", "thats correct", "that is correct",
                    "order cheyyuka", "order cheyyam", "order cheyyu", "order cheyyanam", "order cheytho", "order itto", "order ittu", "order cheytholu", "cheytholu",
                    "order place cheyyuka", "order place cheyyam", "order place cheyyu", "order place cheyyanam"
                ]
                if legacy_is_order_confirmed(transcript) or any(p == t or t.startswith(p + " ") or f" {p} " in f" {t} " or t.endswith(" " + p) for p in confirm_patterns):
                    return GeminiNLUResult(intent="confirm_order", confidence=1.0)

                if legacy_is_confirmation_rejected(transcript) or any(w in t for w in ["വേണ്ട", "ഇല്ല", "ഇപ്പോൾ വേണ്ട", "മാറ്റണം", "no", "modify", "change", "venda", "illa"]):
                    return GeminiNLUResult(intent="reject_order_confirmation", confidence=1.0)

        # 10. State: ASKING_QUANTITY
        if current_state == "ASKING_QUANTITY":
            if extracted_qty is not None and extracted_qty > 0:
                target_p = selected_product_name or strict_prod
                return GeminiNLUResult(
                    intent="set_quantity",
                    quantity=extracted_qty,
                    matched_product_name=target_p,
                    items=[GeminiItemEntity(
                        product=target_p,
                        product_name=target_p,
                        quantity=extracted_qty
                    )] if target_p else [],
                    confidence=1.0
                )
            if any(w in t for w in ["വേണ്ട", "cancel", "മാറ്റണം", "no", "venda"]):
                return GeminiNLUResult(intent="reject_order_confirmation", confidence=1.0)

        # Resolve matched product for general inquiries / ordering
        matched_prod_mixed = strict_prod
        if not matched_prod_mixed:
            mp = legacy_match_product(transcript, MENU_CANONICAL_NAMES)
            if mp and mp.product_name and mp.confidence >= 0.9:
                matched_prod_mixed = mp.product_name

        # 11. In-Scope Inquiries (Ask Menu, Ask Price, Ask Availability, Ask Info, Ask Cart, Recommendation, Budget)
        # 11a. Ask Menu
        if legacy_is_ask_menu(transcript) or any(w in t for w in [
            "what food do you have", "what food have you got", "what do you have", "what items do you have",
            "what snacks do you have", "what beverages do you have", "what drinks do you have", "what snacks have you got", "what beverages have you got",
            "what snacks", "what beverages", "what drinks",
            "show menu", "view menu", "list menu", "what is on the menu", "menu onnu kaanikkamo", "what can i order",
            "എന്തൊക്കെയാണ് മെനുവിൽ ഉള്ളത്", "മെനു കാണിക്കൂ", "മെനുവിൽ എന്തൊക്കെയുണ്ട്", "മെനു എന്താണ്", "മെനു",
            "എന്തൊക്കെയുണ്ട്", "എന്തൊക്കെ ഉണ്ട്", "മെനുവിൽ എന്തുണ്ട്", "എന്തുണ്ട്", "enthokkeyundu", "enthundu"
        ]):
            return GeminiNLUResult(intent="ask_menu", confidence=1.0)

        # 11b. View Cart / Order Summary
        view_cart_patterns = [
            "entokkeyanu order cheythath", "enthokkeyanu order cheythath", "enthellam order cheythu",
            "njan entha order cheythath", "njan enthokke order cheythu", "njan enthellam order cheythu",
            "ente order entha", "ente order enthokkeyanu", "ente cart il enthokkeyundu", "ente cart il enthokkeyanu",
            "cart il enthokkeyundu", "cart il enthokkeyanu", "order onnu parayamo", "order parayamo", "ente order onnu parayamo",
            "ഞാൻ എന്തൊക്കെയാണ് ഓർഡർ ചെയ്തത്", "എന്തൊക്കെയാണ് ഓർഡർ ചെയ്തത്", "എന്താണ് ഞാൻ ഓർഡർ ചെയ്തത്", "എന്തെല്ലാം ഓർഡർ ചെയ്തു",
            "എന്റെ ഓർഡർ എന്താണ്", "എന്റെ ഓർഡർ എന്തൊക്കെയാണ്", "എന്റെ കാർട്ടിൽ എന്തൊക്കെയുണ്ട്", "എന്റെ ഓർഡർ ഒന്ന് പറയാമോ",
            "ഓർഡർ ഒന്ന് പറയാമോ", "ഓർഡർ പറയാമോ", "കാർട്ടിൽ എന്തൊക്കെയുണ്ട്", "കാർട്ടിലുള്ളത് കാണിക്കാമോ",
            "what did i order", "what have i ordered", "what did we order", "whats in my cart", "what is in my cart",
            "whats in the cart", "what is in the cart",
            "check my order", "check my cart", "my order items", "cartil entha", "orderil entha", "enthaanu order cheythathu"
        ]
        if legacy_is_ask_cart(transcript) or any(p in t for p in view_cart_patterns):
            return GeminiNLUResult(intent="view_cart", confidence=1.0)

        # 11c. Ask Cart Total / Item Cart Count
        total_patterns = [
            "ആകെ എത്രയാണ്", "ആകെ തുക എത്ര", "ആകെ എത്ര", "ആകെ എത്ര രൂപ", "ആകെ തുക", "ആകെ എത്രയാ", "ആകെ തുക എത്രയാണ്",
            "aake ethrayanu", "aake ethra", "aake ethra roopa", "total ethra", "total ethrayanu",
            "what is my total", "whats my total", "how much is my total", "how much is the total",
            "what is the total", "whats the total", "total amount", "bill amount", "total price"
        ]
        if legacy_is_ask_total(transcript) or any(p in t for p in total_patterns):
            return GeminiNLUResult(
                intent="ask_cart_info",
                matched_product_name=matched_prod_mixed,
                items=[GeminiItemEntity(product=matched_prod_mixed, product_name=matched_prod_mixed)] if matched_prod_mixed else [],
                confidence=1.0
            )

        # 11c2. Ask specific item count in cart (e.g. "How many teas did I order?", "How many teas in cart?", "എത്ര ചായ ഓർഡർ ചെയ്തു?")
        is_item_count_query = (
            any(w in t for w in ["how many", "how much", "ethra", "എത്ര"]) and
            any(w in t for w in ["did i order", "did we order", "ordered", "in my cart", "in the cart", "in cart", "ഓർഡർ ചെയ്തു", "ഓർഡർ ചെയ്തത്", "കാർട്ടിൽ"])
        )
        if is_item_count_query and matched_prod_mixed:
            return GeminiNLUResult(
                intent="ask_cart_info",
                matched_product_name=matched_prod_mixed,
                items=[GeminiItemEntity(product=matched_prod_mixed, product_name=matched_prod_mixed)],
                confidence=1.0
            )

        # 11d. Ask Price
        is_price_query = legacy_is_ask_price(transcript) or any(w in t for w in [
            "price", "rate", "cost", "how much", "how much is", "what is the price", "price of", "cost of",
            "എത്ര രൂപയാണ്", "എത്ര രൂപ", "വില എത്രയാണ്", "വില എത്ര", "എത്രയാണ് വില", "വില", "എത്രയാ",
            "ചായയ്ക്ക് എത്ര", "കാപ്പിക്ക് എത്ര", "പഴംപൊരിക്ക് എത്ര", "ഉഴുന്നുവട എത്ര", "എത്ര വില"
        ])
        if is_price_query and not any(w in t for w in ["give me", "i want", "തരൂ", "വേണം", "രണ്ട്", "മൂന്ന്", "ഒരു"]) and not any(tp in t for tp in total_patterns) and not any(vp in t for vp in view_cart_patterns):
            return GeminiNLUResult(
                intent="ask_product_price",
                matched_product_name=matched_prod_mixed,
                items=[GeminiItemEntity(product=matched_prod_mixed, product_name=matched_prod_mixed)] if matched_prod_mixed else [],
                confidence=1.0
            )

        # 11e. Ask Availability
        is_avail_query = legacy_is_ask_availability(transcript) or any(w in t for w in [
            "undo", "undoo", "available", "is it available", "in stock",
            "ഉണ്ടോ", "ലഭ്യമാണോ", "കിട്ടുമോ", "സ്റ്റോക്ക് ഉണ്ടോ"
        ]) or any(w in t for w in ["do you have", "have you got", "do u have", "got any"])
        if is_avail_query and not any(w in t for w in ["give me", "i want", "വേണം", "തരൂ"]):
            if matched_prod_mixed:
                return GeminiNLUResult(
                    intent="ask_product_availability",
                    matched_product_name=matched_prod_mixed,
                    items=[GeminiItemEntity(product=matched_prod_mixed, product_name=matched_prod_mixed)],
                    confidence=1.0
                )
            elif any(uf in t for uf in ["ബിരിയാണി", "ബർഗർ", "പിസ്സ", "ദോശ", "ഇഡ്ഡലി", "പൊറോട്ട", "നൂഡിൽസ്", "സാൻഡ്‌വിച്ച്", "ഫ്രൈസ്", "ഐസ്ക്രീം", "ഷവർമ", "biryani", "burger", "burgers", "pizza", "pizzas", "dosa", "idli", "porotta", "noodles", "sandwich", "fries", "ice cream", "shawarma", "pepperoni"]):
                return GeminiNLUResult(
                    intent="unknown_product",
                    items=[GeminiItemEntity(product="UNKNOWN_PRODUCT", product_name="UNKNOWN_PRODUCT", quantity=extracted_qty or 1)],
                    matched_product_name="UNKNOWN_PRODUCT",
                    confidence=0.95
                )
            else:
                return GeminiNLUResult(
                    intent="ask_product_availability",
                    matched_product_name=None,
                    items=[],
                    confidence=1.0
                )

        # 11f. Ask Product Info / Nutrition / Calories
        is_info_query = (
            (legacy_is_ask_info(transcript) and (matched_prod_mixed or any(f in t for f in ["spicy", "calorie", "sugar", "sweet"]))) or
            any(w in t for w in ["calories", "calorie", "sugar", "diet", "fat", "nutrition", "വിവരം", "ചേരുവകൾ"])
        )
        if is_info_query and not any(w in t for w in ["give me", "i want", "വേണം", "തരൂ"]):
            return GeminiNLUResult(
                intent="ask_product_info",
                matched_product_name=matched_prod_mixed,
                items=[GeminiItemEntity(product=matched_prod_mixed, product_name=matched_prod_mixed)] if matched_prod_mixed else [],
                confidence=1.0
            )

        # 11f. Ask Pairing & Related Item Recommendations
        if legacy_is_ask_pairing(transcript) or any(w in t for w in ["what pairs with", "what goes with", "what goes well with", "best combination with", "snacks go with", "snacks with", "koode entha", "koode kazhikkan", "ചായയുടെ കൂടെ", "കാപ്പിയുടെ കൂടെ", "പഴംപൊരിയുടെ കൂടെ"]):
            return GeminiNLUResult(
                intent="ask_pairing",
                matched_product_name=matched_prod_mixed,
                items=[GeminiItemEntity(product=matched_prod_mixed, product_name=matched_prod_mixed)] if matched_prod_mixed else [],
                confidence=1.0
            )

        # 11g. Ask Recommendation
        if legacy_is_ask_recommendation(transcript) or any(w in t for w in ["നിർദ്ദേശിക്കാമോ", "നല്ലത് എന്താണ്", "recommend", "hungry", "can you recommend"]):
            return GeminiNLUResult(intent="ask_recommendation", confidence=1.0)

        # 11h. Ask Budget Items
        if legacy_is_ask_budget(transcript) or any(w in t for w in ["കുറഞ്ഞ വില", "ചീപ്പസ്റ്റ്", "cheapest", "budget"]):
            return GeminiNLUResult(intent="ask_budget_items", confidence=1.0)

        # 12. Multi-Item Order Extraction (e.g. "രണ്ട് ചായയും ഒരു ഉള്ളിവടയും തരൂ", "2 teas and 1 coffee")
        multi_items = self._extract_multi_items_malayalam(transcript)
        if len(multi_items) > 1:
            return GeminiNLUResult(
                intent="select_product",
                items=[GeminiItemEntity(product=p, product_name=p, quantity=q) for p, q in multi_items],
                quantity=multi_items[0][1],
                matched_product_name=multi_items[0][0],
                confidence=0.98
            )

        # 13. Single Product Match Resolution (Order / Add to Cart)
        if matched_prod_mixed:
            is_add_more = any(w in t for w in ["കൂടി", "കൂടി ചേർക്കൂ", "ഒന്ന് കൂടി", "add more", "one more", "koodi"])
            intent = "add_to_cart" if is_add_more else "select_product"
            return GeminiNLUResult(
                intent=intent,
                items=[GeminiItemEntity(
                    product=matched_prod_mixed,
                    product_name=matched_prod_mixed,
                    quantity=extracted_qty
                )],
                quantity=extracted_qty,
                matched_product_name=matched_prod_mixed,
                confidence=0.98
            )

        # 14. Unknown Product Detection (e.g. "ബിരിയാണി വേണം", "ബർഗർ വേണം", "pizza")
        unknown_food_indicators = [
            "ബിരിയാണി", "ബർഗർ", "പിസ്സ", "ദോശ", "ഇഡ്ഡലി", "പൊറോട്ട", "നൂഡിൽസ്", "സാൻഡ്‌വിച്ച്", "ഫ്രൈസ്", "ഐസ്ക്രീം", "ഷവർമ",
            "biryani", "burger", "pizza", "dosa", "idli", "porotta", "noodles", "sandwich", "fries", "ice cream", "shawarma", "pepperoni"
        ]
        if any(uf in t for uf in unknown_food_indicators):
            return GeminiNLUResult(
                intent="unknown_product",
                items=[GeminiItemEntity(product="UNKNOWN_PRODUCT", product_name="UNKNOWN_PRODUCT", quantity=extracted_qty or 1)],
                matched_product_name="UNKNOWN_PRODUCT",
                confidence=0.95
            )

        # 15. General Cart Navigation (e.g. "കാർട്ട് കാണിക്കൂ", "show cart", "view cart", "go to cart")
        if any(p in t for p in ["കാർട്ട് കാണിക്കൂ", "കാർട്ട് ഒന്ന് കാണിക്കൂ", "കാർട്ട് കാണിക്കുക", "കാർട്ടിലേക്ക് പോകാം", "show cart", "view cart", "go to cart", "proceed to cart", "take me to cart"]):
            return GeminiNLUResult(intent="finish_ordering", confidence=1.0)

        # 16. Fallback check for single number without product in general state
        if extracted_qty is not None and extracted_qty > 0:
            return GeminiNLUResult(
                intent="set_quantity",
                quantity=extracted_qty,
                confidence=0.85
            )

        return GeminiNLUResult(intent="unclear", confidence=0.0)

    def _extract_multi_items_malayalam(self, text: str) -> List[tuple[str, int]]:
        """Extracts multiple items from compound Malayalam sentences (e.g. 'രണ്ട് ചായയും ഒരു കാപ്പിയും')."""
        t = clean_malayalam_text(text).lower()
        items: List[tuple[str, int]] = []

        # If text is exclusively Paal Kappa & Fish Curry, do not split
        for pk_alias in ["പാൽ കപ്പയും മീൻ കറിയും", "പാൽകപ്പയും മീൻകറിയും", "കപ്പയും മീൻ കറിയും", "കപ്പയും മീൻകറിയും", "കപ്പയും മീനും"]:
            if pk_alias in t and not any(other in t for other in ["ചായ", "കാപ്പി", "വട", "ബജ്ജി", "കട്ട്ലറ്റ്"]):
                qty = extract_malayalam_quantity(t) or 1
                return [("Paal Kappa & Fish Curry", qty)]

        # Find all distinct food items mentioned
        matched_positions = []
        sorted_aliases = sorted(MALAYALAM_PRODUCT_ALIASES.keys(), key=len, reverse=True)
        used_spans = []

        for alias in sorted_aliases:
            start_pos = 0
            while True:
                pos = t.find(alias, start_pos)
                if pos == -1:
                    break
                end_pos = pos + len(alias)
                # Check if this span overlaps with already matched span
                if not any(max(pos, s) < min(end_pos, e) for s, e in used_spans):
                    used_spans.append((pos, end_pos))
                    canon = MALAYALAM_PRODUCT_ALIASES[alias]
                    matched_positions.append((pos, end_pos, canon))
                start_pos = pos + 1

        # Sort matches by position in text
        matched_positions.sort(key=lambda x: x[0])

        for i, (pos, end_pos, canon) in enumerate(matched_positions):
            # Extract quantity from substring preceding this item up to previous item
            prev_end = matched_positions[i - 1][1] if i > 0 else 0
            preceding_text = t[prev_end:pos].strip()
            qty = extract_malayalam_quantity(preceding_text)

            # If no preceding quantity, check immediately following word (e.g. "ചായ രണ്ട്")
            if qty is None:
                next_start = matched_positions[i + 1][0] if i + 1 < len(matched_positions) else len(t)
                following_text = t[end_pos:next_start].strip()
                qty = extract_malayalam_quantity(following_text)

            final_q = qty if (qty is not None and qty > 0) else 1
            if not any(p == canon for p, _ in items):
                items.append((canon, final_q))

        return items


def match_canonical_product(raw_name: str, db: Any) -> Optional[Product]:
    """Matches a spoken Malayalam, Manglish, or English product name/alias against the database."""
    return validate_and_resolve_db_product(raw_name, db)

match_product = match_canonical_product
gemini_nlu = GeminiNLUService()
