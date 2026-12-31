import re
import difflib
import unicodedata
from typing import Optional, Tuple, Dict, Any, List
from pydantic import BaseModel
from backend.config import settings
from backend.voice.product_knowledge import (
    PRODUCT_KNOWLEDGE_BASE,
    GENERIC_CATEGORY_DISAMBIGUATION,
    VAGUE_TASTE_INDICATORS
)

class ProductCandidate(BaseModel):
    product_name: str
    confidence: float
    match_type: str
    matched_phrase: Optional[str] = None

class ProductMatchResult(BaseModel):
    product_name: Optional[str] = None
    confidence: float = 0.0
    match_type: str = "NONE"  # EXACT, ALIAS_EXACT, ALIAS_PHRASE, TOKEN_KEYWORD, CONVERSATIONAL_SEMANTIC, PHONETIC_FUZZY, AMBIGUOUS_CATEGORY, NONE
    matched_phrase: Optional[str] = None
    normalized_query: str = ""
    is_ambiguous: bool = False
    candidate_products: List[ProductCandidate] = []

# Comprehensive Unambiguous Word to Number Mapping (English, Manglish, Malayalam, Idiomatic)
EXACT_NUMBERS: Dict[str, int] = {
    # Digits 1 to 50
    **{str(i): i for i in range(1, 51)},

    # English Number Words
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
    "twenty one": 21, "twenty two": 22, "twenty three": 23, "twenty four": 24, "twenty five": 25,
    "twenty six": 26, "twenty seven": 27, "twenty eight": 28, "twenty nine": 29, "thirty": 30,
    "thirty one": 31, "thirty two": 32, "thirty three": 33, "thirty four": 34, "thirty five": 35,
    "thirty six": 36, "thirty seven": 37, "thirty eight": 38, "thirty nine": 39, "forty": 40,
    "forty one": 41, "forty two": 42, "forty three": 43, "forty four": 44, "forty five": 45,
    "forty six": 46, "forty seven": 47, "forty eight": 48, "forty nine": 49, "fifty": 50,

    # English Idiomatic & Quantifier Counts
    "a": 1, "an": 1,
    "single": 1, "just one": 1, "only one": 1, "a single": 1, "one only": 1, "1 only": 1, "single one": 1,
    "one piece": 1, "1 piece": 1, "one peace": 1, "1 peace": 1, "one peice": 1, "1 peice": 1,
    "one cup": 1, "1 cup": 1, "one plate": 1, "1 plate": 1, "one portion": 1, "1 portion": 1,
    "one glass": 1, "1 glass": 1, "one set": 1, "1 set": 1, "one packet": 1, "1 packet": 1, "one parcel": 1, "1 parcel": 1,
    "double": 2, "couple": 2, "a couple": 2, "pair": 2, "a pair": 2, "couple of": 2, "a couple of": 2, "two only": 2, "2 only": 2,
    "two pieces": 2, "2 pieces": 2, "two peace": 2, "2 peace": 2, "two peice": 2, "2 peice": 2,
    "two cups": 2, "2 cups": 2, "two plates": 2, "2 plates": 2, "two portions": 2, "2 portions": 2,
    "two glasses": 2, "2 glasses": 2, "two sets": 2, "2 sets": 2, "two parcels": 2, "2 parcels": 2,
    "triple": 3, "tripple": 3, "three pieces": 3, "3 pieces": 3, "three peace": 3, "3 peace": 3,
    "three cups": 3, "3 cups": 3, "three plates": 3, "3 plates": 3, "three glasses": 3, "3 glasses": 3,
    "four pieces": 4, "4 pieces": 4, "four peace": 4, "4 peace": 4, "four cups": 4, "4 cups": 4, "four plates": 4, "4 plates": 4,
    "five pieces": 5, "5 pieces": 5, "five peace": 5, "5 peace": 5, "five cups": 5, "5 cups": 5, "five plates": 5, "5 plates": 5,
    "half dozen": 6, "half-dozen": 6, "half a dozen": 6, "six pieces": 6, "6 pieces": 6,
    "dozen": 12, "a dozen": 12, "1 dozen": 12, "one dozen": 12, "twelve pieces": 12,

    # Malayalam & Manglish Numbers (Digits & Words)
    "oru": 1, "onnu": 1, "onn": 1, "orennam": 1, "onnam": 1, "onnamathe": 1,
    "oru piece": 1, "oru cup": 1, "oru plate": 1, "oru glass": 1, "oru ennam": 1, "oru set": 1, "oru parcel": 1,
    "randu": 2, "rendu": 2, "rand": 2, "rend": 2, "randennam": 2, "rendennam": 2, "randu ennam": 2, "rendu ennam": 2, "rande": 2, "rende": 2,
    "randu piece": 2, "rendu piece": 2, "randu cup": 2, "rendu cup": 2, "randu plate": 2, "rendu plate": 2, "randu glass": 2, "rendu glass": 2,
    "moonu": 3, "moonnu": 3, "moonn": 3, "munnu": 3, "moonennam": 3, "munnennam": 3, "moonnu ennam": 3, "moonu ennam": 3, "moone": 3,
    "moonu piece": 3, "moonnu piece": 3, "moonu cup": 3, "moonnu cup": 3, "moonu plate": 3, "moonnu plate": 3, "moonu glass": 3,
    "naalu": 4, "nalu": 4, "naal": 4, "nal": 4, "naalennam": 4, "nalennam": 4, "naalu ennam": 4, "nalu ennam": 4, "naale": 4,
    "naalu piece": 4, "nalu piece": 4, "naalu cup": 4, "nalu cup": 4, "naalu plate": 4, "nalu plate": 4,
    "anchu": 5, "anji": 5, "anch": 5, "anj": 5, "anchennam": 5, "anjennam": 5, "anchu ennam": 5, "anji ennam": 5, "anche": 5,
    "anchu piece": 5, "anji piece": 5, "anchu cup": 5, "anji cup": 5, "anchu plate": 5, "anji plate": 5,
    "aaru": 6, "aar": 6, "aarennam": 6, "aaru ennam": 6, "aaru piece": 6, "aaru cup": 6, "aaru plate": 6, "aare": 6,
    "ezhu": 7, "yelu": 7, "yezhu": 7, "elu": 7, "ezhennam": 7, "ezhu ennam": 7, "ezhu piece": 7, "ezhu cup": 7, "ezhu plate": 7,
    "ettu": 8, "yettu": 8, "yett": 8, "ettennam": 8, "ettu ennam": 8, "ettu piece": 8, "ettu cup": 8, "ettu plate": 8,
    "onpathu": 9, "onpadhu": 9, "ompathu": 9, "ombathu": 9, "onpathennam": 9, "onpathu ennam": 9, "onpathu piece": 9, "onpathu cup": 9, "onpathu plate": 9,
    "pathu": 10, "padhu": 10, "path": 10, "pathennam": 10, "pathu ennam": 10, "pathu piece": 10, "pathu cup": 10, "pathu plate": 10,
    "pathinonnu": 11, "pathinonn": 11, "panrandu": 12, "pannrandu": 12, "panrendu": 12, "pannrendu": 12,
    "pathimoonnu": 13, "pathimoonu": 13, "pathinaalu": 14, "pathinalu": 14, "pathinanchu": 15, "pathinanji": 15,
    "pathinaaru": 16, "pathinaar": 16, "pathinezhu": 17, "pathinettu": 18, "pathinonpathu": 19, "pathinombathu": 19,
    "irupathu": 20, "iruvathu": 20, "irupathanchu": 25, "muppathu": 30, "nalpathu": 40, "naalpathu": 40, "ambathu": 50, "anpathu": 50,
    
    # Malayalam Script
    "ഒരു": 1, "ഒന്ന്": 1, "ഒരെണ്ണം": 1, "രണ്ട്": 2, "രണ്ടെണ്ണം": 2, "മൂന്ന്": 3, "മൂന്നെണ്ണം": 3,
    "നാല്": 4, "നാലെണ്ണം": 4, "അഞ്ച്": 5, "അഞ്ചെണ്ണം": 5, "ആറ്": 6, "ആറെണ്ണം": 6,
    "ഏഴ്": 7, "ഏഴെണ്ണം": 7, "എട്ട്": 8, "എട്ടെണ്ണം": 8, "ഒൻപത്": 9, "ഒമ്പത്": 9, "ഒൻപതെണ്ണം": 9,
    "പത്ത്": 10, "പത്തെണ്ണം": 10, "പതിനൊന്ന്": 11, "പന്ത്രണ്ട്": 12, "പതിമൂന്ന്": 13, "പതിനാല്": 14,
    "പതിനഞ്ച്": 15, "പതിനാറ്": 16, "പതിനേഴ്": 17, "പതിനെട്ട്": 18, "പത്തൊൻപത്": 19, "പത്തൊമ്പത്": 19,
    "ഇരുപത്": 20, "ഇരുപത്തഞ്ച്": 25, "മുപ്പത്": 30, "നാല്പത്": 40, "നാൽപ്പത്": 40, "അമ്പത്": 50, "അൻപത്": 50
}

# STT Homophones and Common Voice Recognition Mappings
HOMOPHONE_NUMBERS: Dict[str, int] = {
    "won": 1, "wan": 1, "van": 1, "onee": 1, "wun": 1,
    "to": 2, "too": 2, "tu": 2, "tow": 2, "twoo": 2, "tvo": 2, "tod": 2, "todi": 2, "toti": 2,
    "tree": 3, "free": 3, "tri": 3, "thre": 3, "thee": 3, "thri": 3,
    "for": 4, "fore": 4, "fo": 4, "phour": 4, "fourr": 4, "fur": 4,
    "fiv": 5, "fyve": 5, "fivee": 5, "faiv": 5,
    "sex": 6, "siks": 6, "sixx": 6, "sik": 6,
    "sevn": 7, "sevan": 7, "saven": 7,
    "ate": 8, "eigt": 8, "ait": 8, "eightt": 8, "ayt": 8,
    "nin": 9, "nyne": 9, "nayen": 9, "nain": 9,
    "tin": 10, "tenn": 10, "than": 10,
    "elven": 11, "elevan": 11,
    "twelv": 12, "twelvee": 12,
}

NUMBER_WORDS: Dict[str, int] = {**HOMOPHONE_NUMBERS, **EXACT_NUMBERS}

# Comprehensive English, Malayalam, and Manglish Alias Mapping for All 10 Menu Products
PRODUCT_ALIASES: Dict[str, List[str]] = {
    name: (
        profile.exact_aliases
        + profile.malayalam_terms
        + profile.english_terms
        + profile.stt_variations
    )
    for name, profile in PRODUCT_KNOWLEDGE_BASE.items()
}

# Unique Primary Discriminators for Level 3 Token Matching
UNIQUE_PRODUCT_TOKENS: Dict[str, str] = {}
for name, profile in PRODUCT_KNOWLEDGE_BASE.items():
    for token in profile.strong_discriminators + profile.phonetic_tokens + profile.ingredient_references:
        token_clean = token.lower().strip()
        if " " not in token_clean and len(token_clean) >= 3:
            UNIQUE_PRODUCT_TOKENS[token_clean] = name

# Generic Category Words that Require Disambiguation
AMBIGUOUS_CATEGORY_WORDS: Dict[str, List[str]] = dict(GENERIC_CATEGORY_DISAMBIGUATION)

# Phonetic & Transliteration Normalization Mappings (Extensive Sound-Alike & Mishearing Rules)
PHONETIC_REPLACEMENTS = [
    # STT Number Homophones before food items and order keywords
    (r"\b(won|wan|van)\s+(tea|chai|chaya|kaapi|coffee|pazham|pazhampori|cutlet|kadlet|vada|bajji|kappa|plate|plates|cup|cups|piece|pieces|pcs|glass|glasses|portion|set|parcel|packet)\b", r"one \2"),
    (r"\b(to|too|tu|tow|tvo)\s+(tea|chai|chaya|kaapi|coffee|pazham|pazhampori|cutlet|kadlet|vada|bajji|kappa|plate|plates|cup|cups|piece|pieces|pcs|glass|glasses|portion|set|parcel|packet)\b", r"two \2"),
    (r"\b(tree|tri|thre|thee|thri)\s+(tea|chai|chaya|kaapi|coffee|pazham|pazhampori|cutlet|kadlet|vada|bajji|kappa|plate|plates|cup|cups|piece|pieces|pcs|glass|glasses|portion|set|parcel|packet)\b", r"three \2"),
    (r"\b(for|fore|fo|phour|fur)\s+(tea|chai|chaya|kaapi|coffee|pazham|pazhampori|cutlet|kadlet|vada|bajji|kappa|plate|plates|cup|cups|piece|pieces|pcs|glass|glasses|portion|set|parcel|packet)\b", r"four \2"),
    (r"\b(fiv|fyve|faiv)\s+(tea|chai|chaya|kaapi|coffee|pazham|pazhampori|cutlet|kadlet|vada|bajji|kappa|plate|plates|cup|cups|piece|pieces|pcs|glass|glasses|portion|set|parcel|packet)\b", r"five \2"),
    (r"\b(siks|sixx|sik)\s+(tea|chai|chaya|kaapi|coffee|pazham|pazhampori|cutlet|kadlet|vada|bajji|kappa|plate|plates|cup|cups|piece|pieces|pcs|glass|glasses|portion|set|parcel|packet)\b", r"six \2"),
    (r"\b(sevn|sevan|saven)\s+(tea|chai|chaya|kaapi|coffee|pazham|pazhampori|cutlet|kadlet|vada|bajji|kappa|plate|plates|cup|cups|piece|pieces|pcs|glass|glasses|portion|set|parcel|packet)\b", r"seven \2"),
    (r"\b(ate|ait|eigt|ayt)\s+(tea|chai|chaya|kaapi|coffee|pazham|pazhampori|cutlet|kadlet|vada|bajji|kappa|plate|plates|cup|cups|piece|pieces|pcs|glass|glasses|portion|set|parcel|packet)\b", r"eight \2"),
    (r"\b(nin|nyne|nayen|nain)\s+(tea|chai|chaya|kaapi|coffee|pazham|pazhampori|cutlet|kadlet|vada|bajji|kappa|plate|plates|cup|cups|piece|pieces|pcs|glass|glasses|portion|set|parcel|packet)\b", r"nine \2"),
    (r"\b(tin|tenn|than)\s+(tea|chai|chaya|kaapi|coffee|pazham|pazhampori|cutlet|kadlet|vada|bajji|kappa|plate|plates|cup|cups|piece|pieces|pcs|glass|glasses|portion|set|parcel|packet)\b", r"ten \2"),

    # Pazham Pori sound-alikes & mishearings
    (r"\bayampuri\b", "pazham pori"),
    (r"\bayamburi\b", "pazham pori"),
    (r"\bayampori\b", "pazham pori"),
    (r"\bayambori\b", "pazham pori"),
    (r"\bpayampori\b", "pazham pori"),
    (r"\bpayampuri\b", "pazham pori"),
    (r"\bpayampoli\b", "pazham pori"),
    (r"\bpassion\s+fruit\b", "pazham pori"),
    (r"\bpossum\s+body\b", "pazham pori"),
    (r"\bpass\s+on\s+body\b", "pazham pori"),
    (r"\bperson\s+body\b", "pazham pori"),
    (r"\bpassion\s+poly\b", "pazham pori"),
    (r"\bpassion\s+pori\b", "pazham pori"),
    (r"\bpazam\s+body\b", "pazham pori"),
    (r"\bpalam\s+body\b", "pazham pori"),
    (r"\bpazham\s+body\b", "pazham pori"),
    (r"\bpazhamporis\b", "pazham pori"),
    (r"\bpazham\s+poris\b", "pazham pori"),
    (r"\bpazampori\b", "pazham pori"),
    (r"\bpalampori\b", "pazham pori"),
    (r"\bpazam\s+pori\b", "pazham pori"),
    (r"\bpalam\s+pori\b", "pazham pori"),
    (r"\bderampuri\b", "pazham pori"),
    (r"\bderampori\b", "pazham pori"),
    (r"\bdharampuri\b", "pazham pori"),
    (r"\bdharampori\b", "pazham pori"),
    (r"\bpalampuri\b", "pazham pori"),
    (r"\bparampudi\b", "parippu vada"),
    (r"\bparampuri\b", "parippu vada"),
    (r"\bpalam\b", "pazham"),
    (r"\bpazam\b", "pazham"),
    (r"\bpayam\b", "pazham"),
    (r"\bpazhampuri\b", "pazham pori"),
    (r"\bpazham\s+puri\b", "pazham pori"),
    (r"\bpazham\s+poli\b", "pazham pori"),
    (r"\bpazhampoli\b", "pazham pori"),
    (r"\bpazham\s+bori\b", "pazham pori"),
    (r"\bpazham\s+poori\b", "pazham pori"),
    (r"\bpazham\s+poree\b", "pazham pori"),
    (r"\bpazham\s+porri\b", "pazham pori"),
    (r"\bbanana\s+fritters?\b", "pazham pori"),
    (r"\bbanana\s+fry\b", "pazham pori"),
    (r"\bbanana\s+fries\b", "pazham pori"),
    (r"\bbanana\s+fried\b", "pazham pori"),
    (r"\bbanana\s+appam\b", "pazham pori"),
    (r"\bbanana\s+baji\b", "pazham pori"),
    (r"\bbanana\s+bajji\b", "pazham pori"),
    (r"\bethakka\s+appam\b", "pazham pori"),
    (r"\bethakkappam\b", "pazham pori"),
    (r"\bethakka\s+fry\b", "pazham pori"),
    (r"\bethakkaya\s+appam\b", "pazham pori"),
    (r"\bethaka\s+appam\b", "pazham pori"),

    # Tea sound-alikes & mishearings
    (r"\b(two|one|three|four|five|six|seven|eight|nine|ten|2|1|3|4|5|6|7|8|9|10|oru|randu|moonnu|a|give\s+me|i\s+want|can\s+i\s+get|take)\s+(?:t|d|tee|dee|ti|they|day|da)\b", r"\1 tea"),
    (r"\b(two\s+d|to\s+d|tu\s+d|2\s*d|two\s+t|to\s+t|tu\s+t|2\s*t)\b", "two tea"),
    (r"\b(one\s+d|won\s+d|1\s*d|one\s+t|won\s+t|1\s*t)\b", "one tea"),
    (r"\b(three\s+d|tree\s+d|3\s*d|three\s+t|tree\s+t|3\s*t)\b", "three tea"),
    (r"\b(four\s+d|for\s+d|4\s*d|four\s+t|for\s+t|4\s*t)\b", "four tea"),
    (r"\b(five\s+d|5\s*d|five\s+t|5\s*t)\b", "five tea"),
    (r"\b(todi|toti)\b", "two tea"),
    (r"^(?:t|tee|de|dee|ti|tia|teaa)$", "tea"),
    (r"\bchaaya\b", "tea"),
    (r"\bchaya\b", "tea"),
    (r"\bchaye\b", "tea"),
    (r"\bchai\b", "tea"),
    (r"\bchaiya\b", "tea"),
    (r"\bchaha\b", "tea"),
    (r"\bteas\b", "tea"),
    (r"\bkattan\s+chaya\b", "tea"),
    (r"\bkattan\b", "tea"),
    (r"\bkadum\s+chaya\b", "tea"),
    (r"\bsulaimani\b", "tea"),

    # Coffee sound-alikes & mishearings
    (r"\b(two|one|three|four|five|2|1|3|4|5|oru|randu|moonnu|a|give\s+me|i\s+want)\s+(?:copy|copies|coppy|cuppy)\b", r"\1 coffee"),
    (r"\b(two\s+copy|to\s+copy|tu\s+copy|2\s*copy|two\s+copies)\b", "two coffee"),
    (r"\b(one\s+copy|won\s+copy|1\s*copy|a\s+copy)\b", "one coffee"),
    (r"\bkaappi\b", "coffee"),
    (r"\bkaapi\b", "coffee"),
    (r"\bkappi\b", "coffee"),
    (r"\bkappii\b", "coffee"),
    (r"\bkaapii\b", "coffee"),
    (r"\bkaapie\b", "coffee"),
    (r"\bkaaphi\b", "coffee"),
    (r"\bkaafi\b", "coffee"),
    (r"\bkaffee\b", "coffee"),
    (r"\bkopi\b", "coffee"),
    (r"\bcoffe\b", "coffee"),
    (r"\bcofee\b", "coffee"),
    (r"\bcoffie\b", "coffee"),
    (r"\bkoffee\b", "coffee"),
    (r"\bcoffi\b", "coffee"),
    (r"\bcoffees\b", "coffee"),
    (r"\bcofi\b", "coffee"),
    (r"\bcoppy\b", "coffee"),
    (r"\bcuppy\b", "coffee"),
    (r"\bcoughing\b", "coffee"),
    (r"\bchukku\s+kaapi\b", "coffee"),
    (r"\bchukku\s+kaappi\b", "coffee"),
    (r"\bfilter\s+coffee\b", "coffee"),
    (r"\bfilter\s+kaapi\b", "coffee"),
    (r"\bfilter\s+kaappi\b", "coffee"),
    (r"\bfilter\s+kappi\b", "coffee"),

    # Medhu Vada sound-alikes & mishearings
    (r"\buzhunnu\s+vada\b", "medhu vada"),
    (r"\buzhunnuvada\b", "medhu vada"),
    (r"\buzhunnu\s+wada\b", "medhu vada"),
    (r"\buzhunnu\s+vadas\b", "medhu vada"),
    (r"\buzhunnu\b", "medhu vada"),
    (r"\bmedu\s+vada\b", "medhu vada"),
    (r"\bmeduvada\b", "medhu vada"),
    (r"\bmedu\s+wada\b", "medhu vada"),
    (r"\bmedhu\s+wada\b", "medhu vada"),
    (r"\bmedu\s+vadas\b", "medhu vada"),
    (r"\bmedhu\s+vadas\b", "medhu vada"),
    (r"\bmedu\b", "medhu vada"),
    (r"\bmehu\s+vada\b", "medhu vada"),
    (r"\bmed\s+vada\b", "medhu vada"),
    (r"\bmadhu\s+vada\b", "medhu vada"),
    (r"\bmade\s+vada\b", "medhu vada"),
    (r"\burad\s+vada\b", "medhu vada"),
    (r"\burad\s+vadas\b", "medhu vada"),
    (r"\bulundu\s+vada\b", "medhu vada"),
    (r"\bulundu\s+vadai\b", "medhu vada"),
    (r"\bdonut\s+vada\b", "medhu vada"),
    (r"\bsoft\s+vada\b", "medhu vada"),
    (r"\bfluffy\s+vada\b", "medhu vada"),

    # Ulli Vada sound-alikes & mishearings
    (r"\bpallivida\b", "ulli vada"),
    (r"\bpallivada\b", "ulli vada"),
    (r"\bpalli\s+vada\b", "ulli vada"),
    (r"\bulli\s+vada\b", "ulli vada"),
    (r"\bullivada\b", "ulli vada"),
    (r"\bulli\s+wada\b", "ulli vada"),
    (r"\bulliwada\b", "ulli vada"),
    (r"\bulli\s+vadas\b", "ulli vada"),
    (r"\buli\s+vada\b", "ulli vada"),
    (r"\bulivada\b", "ulli vada"),
    (r"\boolli\s+vada\b", "ulli vada"),
    (r"\boolivada\b", "ulli vada"),
    (r"\bonion\s+vada\b", "ulli vada"),
    (r"\bonion\s+wada\b", "ulli vada"),
    (r"\bonion\s+vadas\b", "ulli vada"),
    (r"\bonion\s+fritters?\b", "ulli vada"),
    (r"\bonion\s+fry\b", "ulli vada"),
    (r"\bpyaz\s+vadas?\b", "ulli vada"),
    (r"\bpyaj\s+vadas?\b", "ulli vada"),
    (r"\bonly\s+vada\b", "ulli vada"),
    (r"\bholy\s+vada\b", "ulli vada"),
    (r"\bearly\s+vada\b", "ulli vada"),
    (r"\bpoly\s+vada\b", "ulli vada"),
    (r"\bsavala\s+vada\b", "ulli vada"),

    # Parippu Vada sound-alikes & mishearings
    (r"\bparippu\s+vada\b", "parippu vada"),
    (r"\bparippuvada\b", "parippu vada"),
    (r"\bparippu\s+wada\b", "parippu vada"),
    (r"\bparippuwada\b", "parippu vada"),
    (r"\bparippu\s+vadas\b", "parippu vada"),
    (r"\bparipu\s+vada\b", "parippu vada"),
    (r"\bparipuvada\b", "parippu vada"),
    (r"\bparip\s+vada\b", "parippu vada"),
    (r"\bparipuvad\b", "parippu vada"),
    (r"\bparippada\b", "parippu vada"),
    (r"\bperipovada\b", "parippu vada"),
    (r"\bdal\s+vada\b", "parippu vada"),
    (r"\bdal\s+wada\b", "parippu vada"),
    (r"\bdal\s+vadas\b", "parippu vada"),
    (r"\bdaal\s+vada\b", "parippu vada"),
    (r"\bdhal\s+vada\b", "parippu vada"),
    (r"\bdal\s+fritters?\b", "parippu vada"),
    (r"\bchana\s+dal\s+vadas?\b", "parippu vada"),
    (r"\bchana\s+vadas?\b", "parippu vada"),
    (r"\bperry\s+vada\b", "parippu vada"),
    (r"\blentil\s+vada\b", "parippu vada"),
    (r"\blentil\s+fritters?\b", "parippu vada"),

    # Mulaku Bajji sound-alikes & mishearings
    (r"\bmulaku\s+bajji\b", "mulaku bajji"),
    (r"\bmulakubajji\b", "mulaku bajji"),
    (r"\bmulak\s+bajji\b", "mulaku bajji"),
    (r"\bmolagu\s+bajji\b", "mulaku bajji"),
    (r"\bmilaku\s+bajji\b", "mulaku bajji"),
    (r"\bmulaku\s+bajjis\b", "mulaku bajji"),
    (r"\bmulaku\s+baji\b", "mulaku bajji"),
    (r"\bmulakubaji\b", "mulaku bajji"),
    (r"\bmolaku\s+baji\b", "mulaku bajji"),
    (r"\bmilaku\s+baji\b", "mulaku bajji"),
    (r"\bmulagu\s+bajji\b", "mulaku bajji"),
    (r"\bchilli\s+bajji\b", "mulaku bajji"),
    (r"\bchili\s+bajji\b", "mulaku bajji"),
    (r"\bchilly\s+bajji\b", "mulaku bajji"),
    (r"\bchilli\s+baji\b", "mulaku bajji"),
    (r"\bchili\s+baji\b", "mulaku bajji"),
    (r"\bchilly\s+baji\b", "mulaku bajji"),
    (r"\bchilli\s+bhaji\b", "mulaku bajji"),
    (r"\bchili\s+bhaji\b", "mulaku bajji"),
    (r"\bchilli\s+bajjis\b", "mulaku bajji"),
    (r"\bmirchi\s+bajji\b", "mulaku bajji"),
    (r"\bmirchi\s+baji\b", "mulaku bajji"),
    (r"\bmirchi\s+bhaji\b", "mulaku bajji"),
    (r"\bchilli\s+buggi\b", "mulaku bajji"),
    (r"\bchilli\s+buddy\b", "mulaku bajji"),
    (r"\bchilli\s+body\b", "mulaku bajji"),
    (r"\bchilli\s+fritters?\b", "mulaku bajji"),
    (r"\bchili\s+fritters?\b", "mulaku bajji"),
    (r"\bgreen\s+chilli\s+bajji\b", "mulaku bajji"),
    (r"\bgreen\s+chilli\s+fritter\b", "mulaku bajji"),

    # Egg Bajji sound-alikes & mishearings
    (r"\bmutta\s+bajji\b", "egg bajji"),
    (r"\bmuttabajji\b", "egg bajji"),
    (r"\bmutta\s+bajjis\b", "egg bajji"),
    (r"\bmutta\s+bhajji\b", "egg bajji"),
    (r"\bmuttabhajji\b", "egg bajji"),
    (r"\bmutta\s+bhajjis\b", "egg bajji"),
    (r"\bmutta\s+baji\b", "egg bajji"),
    (r"\bmuttabaji\b", "egg bajji"),
    (r"\bmutta\s+bhaji\b", "egg bajji"),
    (r"\bmuttabhaji\b", "egg bajji"),
    (r"\bmuta\s+bajji\b", "egg bajji"),
    (r"\begg\s+bhajji\b", "egg bajji"),
    (r"\beggbhajji\b", "egg bajji"),
    (r"\begg\s+bhaji\b", "egg bajji"),
    (r"\beggbhaji\b", "egg bajji"),
    (r"\begg\s+baji\b", "egg bajji"),
    (r"\beggbaji\b", "egg bajji"),
    (r"\beg\s+bajji\b", "egg bajji"),
    (r"\beg\s+baji\b", "egg bajji"),
    (r"\begg\s+badji\b", "egg bajji"),
    (r"\begg\s+buggi\b", "egg bajji"),
    (r"\begg\s+buddy\b", "egg bajji"),
    (r"\begg\s+body\b", "egg bajji"),
    (r"\begg\s+bajjis\b", "egg bajji"),
    (r"\begg\s+fritters?\b", "egg bajji"),
    (r"\banda\s+bajji\b", "egg bajji"),
    (r"\banda\s+baji\b", "egg bajji"),
    (r"\banda\s+bhaji\b", "egg bajji"),
    (r"\bboiled\s+egg\s+bajji\b", "egg bajji"),

    # Chicken Cutlet sound-alikes & mishearings
    (r"\bchikkan\s+cutlet\b", "chicken cutlet"),
    (r"\bchiken\s+cutlet\b", "chicken cutlet"),
    (r"\bchicken\s+cutlets\b", "chicken cutlet"),
    (r"\bchickencutlet\b", "chicken cutlet"),
    (r"\bchicken\s+cutter\b", "chicken cutlet"),
    (r"\bchicken\s+patty\b", "chicken cutlet"),
    (r"\bchicken\s+patties\b", "chicken cutlet"),
    (r"\bchicken\s+kadlet\b", "chicken cutlet"),
    (r"\bchicken\s+katlet\b", "chicken cutlet"),
    (r"\bchicken\s+kuttlet\b", "chicken cutlet"),
    (r"\bchicken\s+gotlet\b", "chicken cutlet"),
    (r"\bchicken\s+outlet\b", "chicken cutlet"),
    (r"\bchicken\s+cockpit\b", "chicken cutlet"),
    (r"\bchicken\s+courtlet\b", "chicken cutlet"),
    (r"\bchicken\s+catlet\b", "chicken cutlet"),
    (r"\bchicken\s+godlet\b", "chicken cutlet"),
    (r"\bchicken\s+cudlet\b", "chicken cutlet"),
    (r"\bkadlet\b", "chicken cutlet"),
    (r"\bkatlet\b", "chicken cutlet"),
    (r"\bkuttlet\b", "chicken cutlet"),
    (r"\bcutlets\b", "chicken cutlet"),
    (r"\bcutlet\b", "chicken cutlet"),

    # Paal Kappa & Fish Curry sound-alikes & mishearings
    (r"\bpaal\s+kappayum\s+meen\s+curryyum\b", "paal kappa & fish curry"),
    (r"\bpaal\s+kappayum\s+meen\s+curry\b", "paal kappa & fish curry"),
    (r"\bpaal\s+kappayum\s+fish\s+curryum\b", "paal kappa & fish curry"),
    (r"\bpaal\s+kappayum\s+fish\s+curry\b", "paal kappa & fish curry"),
    (r"\bpaal\s+kappa\s+meen\s+curry\b", "paal kappa & fish curry"),
    (r"\bpaal\s+kappa\b", "paal kappa & fish curry"),
    (r"\bpaalkappa\b", "paal kappa & fish curry"),
    (r"\bpal\s+kappa\b", "paal kappa & fish curry"),
    (r"\bpalkappa\b", "paal kappa & fish curry"),
    (r"\bpall\s+kappa\b", "paal kappa & fish curry"),
    (r"\bpaal\s+kapa\b", "paal kappa & fish curry"),
    (r"\bpaul\s+kappa\b", "paal kappa & fish curry"),
    (r"\bball\s+kappa\b", "paal kappa & fish curry"),
    (r"\bparker\s+park\b", "paal kappa & fish curry"),
    (r"\bkappa\s+meen\s+curry\b", "paal kappa & fish curry"),
    (r"\bkappa\s+fish\s+curry\b", "paal kappa & fish curry"),
    (r"\bkappa\s+and\s+fish\s+curry\b", "paal kappa & fish curry"),
    (r"\bkappa\s+with\s+fish\s+curry\b", "paal kappa & fish curry"),
    (r"\bkappa\s+curry\b", "paal kappa & fish curry"),
    (r"\bkappa\s+meen\b", "paal kappa & fish curry"),
    (r"\btapioca\s+and\s+fish\s+curry\b", "paal kappa & fish curry"),
    (r"\btapioca\s+with\s+fish\s+curry\b", "paal kappa & fish curry"),
    (r"\btapioca\s+fish\s+curry\b", "paal kappa & fish curry"),
    (r"\btapioca\s+and\s+curry\b", "paal kappa & fish curry"),
    (r"\bfish\s+curry\s+and\s+kappa\b", "paal kappa & fish curry"),
    (r"\bfish\s+curry\s+with\s+kappa\b", "paal kappa & fish curry"),
    (r"\btapioca\s+and\s+fish\b", "paal kappa & fish curry"),
    (r"\bkappa\s+and\s+fish\b", "paal kappa & fish curry"),
    (r"\btapioca\b", "paal kappa & fish curry"),
    (r"\bkappa\b", "paal kappa & fish curry"),
    (r"\bcassava\b", "paal kappa & fish curry"),
]

# Filler carrier phrases to strip to isolate food items
FILLER_PATTERNS = [
    r"\b(i\s+want\s+to\s+order|i\s+want\s+to\s+have|i\s+want|can\s+i\s+have|can\s+i\s+get|can\s+you\s+give\s+me|give\s+me|give|i'?ll\s+have|i\s+think\s+i'?ll\s+take|i\s+would\s+like\s+to\s+order|i\s+would\s+like|i\s+need|need|we\s+need|please\s+give\s+me|please\s+give|please\s+add|please|order|some|a\s+cup\s+of|a\s+glass\s+of|a\s+plate\s+of|cups?\s+of|plates?\s+of|pieces?\s+of|get\s+me|bring\s+me|how\s+about|actually|have\s+to\s+add|want\s+to\s+add|need\s+to\s+add|like\s+to\s+add|can\s+you\s+add|just\s+add|just|only|let'?s\s+have|make\s+it|take)\b",
    r"\b(can\s+you\s+remove|please\s+remove|could\s+you\s+remove|remove|delete|take\s+away|take\s+off|take\s+out|get\s+rid\s+of|dont\s+want|do\s+not\s+want|dont\s+need|do\s+not\s+need|cancel\s+the|cancel|drop|minus|subtract|reduce|from\s+my\s+cart|from\s+the\s+cart|from\s+cart|from\s+my\s+order|from\s+the\s+order|from\s+order|venda|maattuka|eduthu\s+kalayuka|kalayuka|kurakkuka|maattenam|maatanam|maattanam|maatti|ozhivakkanam|vendathilla|remove\s+cheyyuka)\b",
    r"\b(enikku|venam|tharu|tharumo|tharuvo|tha|koodi|cheyth\s+tharu|ittolu|cherkku|edutholu|alla|mathi)\b"
]

GREETING_PATTERNS = [
    r"(hello|hi|hey|good\s+morning|good\s+afternoon|good\s+evening|namaskaram|namaste|vanakkam|haloo|hai|start|start\s+order|start\s+ordering|let'?s\s+start|lets\s+start|begin)"
]

CANCEL_PATTERNS = [
    r"(cancel|cancel\s+order|cancel\s+my\s+order|start\s+over|reset|abort|cancel\s+this|cancel\s+it|clear\s+all|clear\s+cart|empty\s+cart|stop\s+order)"
]

AFFIRMATIVE_PATTERNS = [
    r"\b(yes|yeah|yep|yup|ya|yaa|yea|sure|ok|okay|yes\s+please|yes\s+sure|yes\s+add|yes\s+add\s+more|add\s+more|add\s+more\s+items|add\s+another|add\s+item|add\s+items|add|more|more\s+items|another|another\s+one|another\s+item|one\s+more|two\s+more|something\s+else|i\s+want\s+something\s+else|i\s+want\s+more|i\s+want\s+to\s+add|want\s+to\s+add|have\s+to\s+add|i\s+have\s+to\s+add|anything\s+to\s+add|something\s+to\s+add|have\s+something\s+to\s+add|browse\s+menu|browse\s+full\s+menu|show\s+menu|open\s+menu|view\s+menu|menu|go\s+to\s+menu|back\s+to\s+menu|return\s+to\s+menu|definitely|absolutely|continue|proceed|go\s+on|athe|athae|aam|undu|koodi|koodi\s+venam|venam)\b"
]

NEGATIVE_PATTERNS = [
    r"\b(no|nope|nah|na|no\s+view\s+cart|view\s+cart|go\s+to\s+cart|show\s+cart|view\s+my\s+cart|show\s+my\s+cart|take\s+to\s+cart|cart|done|im\s+done|i\s+am\s+done|finish|finish\s+and\s+checkout|finish\s+checkout|finish\s+order|finish\s+ordering|no\s+thats\s+all|no\s+that\s+is\s+all|no\s+thats\s+it|no\s+that\s+is\s+it|thats\s+all|that\s+is\s+all|that\s+all|thats\s+it|that\s+is\s+it|thats\s+everything|that\s+is\s+everything|that\s+will\s+be\s+all|thatll\s+be\s+all|no\s+that\s+will\s+be\s+all|no\s+more|nothing|nothing\s+else|nothing\s+more|no\s+nothing|no\s+nothing\s+more|nothing\s+to\s+add|no\s+nothing\s+to\s+add|nothing\s+more\s+to\s+add|nothing\s+else\s+to\s+add|dont\s+want\s+anything\s+else|dont\s+need\s+anything\s+else|dont\s+want\s+to\s+add\s+anything|i\s+dont\s+need\s+anything\s+else|i\s+do\s+not\s+need\s+anything\s+else|no\s+need\s+to\s+add|dont\s+add|dont\s+add\s+anything|no\s+add|thats\s+all\s+to\s+add|no\s+more\s+to\s+add|no\s+thanks|no\s+thank\s+you|enough|thats\s+enough|that\s+is\s+enough|no\s+enough|venda|vendaa|vendam|vendaaa|vendaa\s+mathi|venda\s+mathi|mathi|maathi|mathii|mathi\s+mathi|ini\s+venda|onnum\s+venda|ini\s+onnum\s+venda|athra\s+mathi|athrayum\s+mathi|athre\s+mathi|athu\s+mathi|athramathi|athrayummathi|athremathi|athumathi|order\s+cheyyuka|order\s+cheyyam|order\s+cheyyu|order\s+cheyyanam|order\s+place\s+cheyyuka|order\s+place\s+cheyyam|order\s+place\s+cheyyu|order\s+place\s+cheyyanam|മതി|അത്രയും\s+മതി|അത്ര\s+മതി|അത്\s+മതി|മതി\s+മതി|മാതി|അത്രയുമതി|അത്രമതി|അതുമതി|വേണ്ട|വേണ്ടാ|വേണ്ടാം|വേണ്ട\s+അത്ര\s+മതി|വേണ്ട\s+അത്രയും\s+മതി|ഇനി\s+വേണ്ട|ഒന്നും\s+വേണ്ട|ഇനി\s+ഒന്നും\s+വേണ്ട|വേറെ\s+ഒന്നും\s+വേണ്ട|അതൊന്നും\s+വേണ്ട|വേണ്ട\s+നന്ദി|ഓർഡർ\s+ചെയ്യുക|ഓർഡർ\s+ചെയ്യാം|ഓർഡർ\s+ചെയ്യൂ|ഓർഡർ\s+ചെയ്യണം|ഓർഡർ\s+പ്ലേസ്\s+ചെയ്യുക|ഓർഡർ\s+പ്ലേസ്\s+ചെയ്യാം|ഓർഡർ\s+പ്ലേസ്\s+ചെയ്യൂ|alla|illa|illai)\b"
]

CONFIRM_ORDER_PATTERNS = [
    r"\b(confirm|confirm\s+order|place\s+order|place\s+the\s+order|place\s+it|yes\s+place\s+it|yes\s+confirm|yes\s+place\s+order|yes\s+proceed|proceed\s+to\s+pay|proceed\s+with\s+order|proceed|checkout|generate\s+bill|get\s+bill|pay|pay\s+now|print\s+bill|okay|ok|oke|okke|yes|sure|go\s+ahead|thats\s+correct|that\s+is\s+correct|yes\s+please|all\s+good|correct|perfect|done|sheri|shari|sari|sheriyanu|sariyaanu|sariyanu|athu\s+sheri|athusheri|sheri\s+order\s+cheyyuka|sheri\s+order\s+cheyyam|athe|athe\s+mathi|athe\s+order\s+cheyyuka|ithrayum\s+mathi|itrayum\s+mathi|ithra\s+mathi|mathi\s+ithrayum|mathi\s+itrayum|aah\s+mathi|aah\s+mathii|aa\s+mathi|mathi|mathii|athrayum\s+mathi|athra\s+mathi|order\s+cheyyuka|order\s+cheyyam|order\s+cheyyu|order\s+cheyyanam|order\s+cheytho|order\s+itto|order\s+ittu|order\s+cheytholu|cheytholu|order\s+confirm\s+cheyyam|order\s+confirm\s+cheyyuka|order\s+place\s+cheyyuka|order\s+place\s+cheyyam|ശരി|ശരിയാ|ശരിയാണ്|അതെ|അതെ\s+മതി|അതെ\s+ഓർഡർ\s+ചെയ്യുക|ഇത്രയും\s+മതി|ഇത്ര\s+മതി|അത്രയും\s+മതി|അത്ര\s+മതി|ആഹ്\s+മതി|ആ\s+മതി|മതി|ഓർഡർ\s+ചെയ്യുക|ഓർഡർ\s+ചെയ്യാം|ഓർഡർ\s+ചെയ്യൂ|ഓർഡർ\s+ചെയ്യണം|ഓർഡർ\s+ചെയ്തോ|ഓർഡർ\s+ഇട്ടോ|ശരി\s+ഓർഡർ\s+ചെയ്യാം|ഓർഡർ\s+ചെയ്തോളൂ|ചെയ്തോളൂ|ഓർഡർ\s+കൺഫേം\s+ചെയ്യാം|കൺഫേം\s+ചെയ്യാം|കൺഫേം|ഓർഡർ\s+പ്ലേസ്\s+ചെയ്യുക|ഓർഡർ\s+പ്ലേസ്\s+ചെയ്യാം)\b"
]

ASSISTANT_PROMPT_ECHO_PATTERNS = [
    r"(can\s+i\s+proceed|shall\s+i\s+proceed|should\s+i\s+proceed|here\s+is\s+your\s+cart|your\s+total\s+is|would\s+you\s+like\s+anything\s+else|how\s+many\s+(?:cups|plates|pieces|vadas|cutlets|items)|what\s+would\s+you\s+like\s+to\s+order|added\s+\d+\s+items?|scan\s+the\s+qr\s+code|alright\s+here)"
]

REJECT_CONFIRMATION_PATTERNS = [
    r"(no|wait|change|modify|edit|edit\s+cart|not\s+yet|go\s+back|dont\s+place|stop|hold\s+on|cancel|add\s+more)"
]

ASK_MENU_PATTERNS = [
    r"(menu|show\s+menu|view\s+menu|what\s+do\s+you\s+have|what\s+items\s+do\s+you\s+have|what\s+food\s+do\s+you\s+have|what\s+food\s+have\s+you\s+got|what\s+snacks\s+do\s+you\s+have|what\s+beverages\s+do\s+you\s+have|what\s+drinks\s+do\s+you\s+have|what\s+snacks\s+have\s+you\s+got|what\s+beverages\s+have\s+you\s+got|what\s+snacks|what\s+beverages|what\s+drinks|whats\s+available|what\s+is\s+available|options|items|dishes|list\s+items|list\s+menu|show\s+items|show\s+food|what\s+can\s+i\s+order|what\s+do\s+you\s+serve|menu\s+kaanikkamo|എന്തൊക്കെയാണ്\s+മെനുവിൽ\s+ഉള്ളത്|മെനു\s+കാണിക്കൂ|മെനുവിൽ\s+എന്തൊക്കെയുണ്ട്|മെനു\s+എന്താണ്|മെനു|എന്തൊക്കെയുണ്ട്|എന്തൊക്കെ\s+ഉണ്ട്|മെനുവിൽ\s+എന്തുണ്ട്|എന്തുണ്ട്|enthokkeyundu|enthundu)"
]

ASK_PRICE_PATTERNS = [
    r"(how\s+much\s+is|what\s+is\s+the\s+price|price\s+of|cost\s+of|what\s+does\s+it\s+cost|how\s+much\s+does|rate\s+of|\brate\b|\bprice\b|\bcost\b|how\s+much\s+for|how\s+much)"
]

ASK_AVAILABILITY_PATTERNS = [
    r"(do\s+you\s+have|have\s+you\s+got|got\s+any|is\s+there|are\s+there|is\s+[a-z\s]+\s+available|are\s+[a-z\s]+\s+available|available|in\s+stock|is\s+it\s+available)"
]

ASK_INFO_PATTERNS = [
    r"(what\s+is|what\s+are|tell\s+me\s+about|details\s+of|explain|describe|information\s+about|info\s+about|spiciness|is\s+[a-z\s]+\s+spicy|how\s+many\s+pieces\s+in)"
]

ASK_RECOMMENDATION_PATTERNS = [
    r"(recommend|what\s+do\s+you\s+recommend|can\s+you\s+recommend|what\s+is\s+good|whats\s+good|what\s+should\s+i\s+eat|suggest|suggestion|suggestions|i\s+am\s+hungry|im\s+hungry|popular\s+items|special|speciality|bestseller|best\s+seller|top\s+items)"
]

ASK_PAIRING_PATTERNS = [
    r"(what\s+(?:should|can|could|do)\s+i\s+(?:have|eat|drink|take|order)\s+with)",
    r"(what\s+(?:snacks?|drinks?|beverages?|items?|dishes?)\s+(?:goes?|pairs?|go)\s+with)",
    r"(what\s+(?:goes?|pairs?)\s+(?:well\s+)?with)",
    r"(what\s+to\s+(?:have|eat|drink|order)\s+with)",
    r"(pairs?\s+(?:well\s+)?with)",
    r"(pairings?|combinations?|combos?)",
    r"((?:best|good|great)\s+(?:combination|combinations|combo|combos|pairing|pairings)\s+with)",
    r"(best\s+with|good\s+with|along\s+with)",
    r"(related\s+items?|related\s+products?)",
    r"(suggest\s+a\s+(?:drink|snack|beverage|item)\s+with)",
    r"(which\s+(?:snack|drink|beverage|item)\s+(?:goes?|pairs?)\s+with)",
    r"(snack\s+with\s+tea|snack\s+with\s+coffee|drink\s+with\s+snack)",
    r"(chayakku\s+entha|kaapikku\s+entha|koode\s+entha|entha\s+nallathu)",
]

ASK_BUDGET_PATTERNS = [
    r"(cheapest|lowest\s+price|lowest\s+rate|least\s+expensive|for\s+\d+\s+rupees|under\s+\d+\s+rupees|within\s+\d+\s+rupees|budget)"
]

ASK_CART_PATTERNS = [
    r"(what\s+did\s+i\s+order|what\s+have\s+i\s+ordered|what\s+did\s+we\s+order|whats\s+in\s+my\s+cart|what\s+is\s+in\s+my\s+cart|whats\s+in\s+the\s+cart|what\s+is\s+in\s+the\s+cart|check\s+my\s+order|check\s+my\s+cart|my\s+order\s+items|entokkeyanu\s+order\s+cheythath|enthokkeyanu\s+order\s+cheythath|enthellam\s+order\s+cheythu|njan\s+entha\s+order\s+cheythath|njan\s+enthokke\s+order\s+cheythu|njan\s+enthellam\s+order\s+cheythu|ente\s+order\s+entha|ente\s+order\s+enthokkeyanu|ente\s+cart\s+il\s+enthokkeyundu|ente\s+cart\s+il\s+enthokkeyanu|cart\s+il\s+enthokkeyundu|cart\s+il\s+enthokkeyanu|order\s+onnu\s+parayamo|order\s+parayamo|ente\s+order\s+onnu\s+parayamo|ente\s+order\s+parayamo|ഞാൻ\s+എന്തൊക്കെയാണ്\s+ഓർഡർ\s+ചെയ്തത്|എന്തൊക്കെയാണ്\s+ഓർഡർ\s+ചെയ്തത്|എന്തൊക്കെയാണ്\s+ഓർഡർ\s+ചെയ്തേ|എന്താണ്\s+ഞാൻ\s+ഓർഡർ\s+ചെയ്തത്|എന്തെല്ലാം\s+ഓർഡർ\s+ചെയ്തു|എന്റെ\s+ഓർഡർ\s+എന്താണ്|എന്റെ\s+ഓർഡർ\s+എന്തൊക്കെയാണ്|എന്റെ\s+കാർട്ടിൽ\s+എന്തൊക്കെയുണ്ട്|എന്റെ\s+ഓർഡർ\s+ഒന്ന്\s+പറയാമോ|എന്റെ\s+ഓർഡർ\s+പറയാമോ|ഓർഡർ\s+ഒന്ന്\s+പറയാമോ|ഓർഡർ\s+പറയാമോ|കാർട്ടിൽ\s+എന്തൊക്കെയുണ്ട്|കാർട്ടിലുള്ളത്\s+കാണിക്കാമോ|അപ്പോൾ\s+എന്റെ\s+ഓർഡർ\s+പറയാമോ)"
]

ASK_TOTAL_PATTERNS = [
    r"(what\s+is\s+my\s+total|whats\s+my\s+total|how\s+much\s+is\s+my\s+total|how\s+much\s+is\s+the\s+total|what\s+is\s+the\s+total|whats\s+the\s+total|total\s+amount|bill\s+amount|total\s+price|ആകെ\s+എത്രയാണ്|ആകെ\s+തുക\s+എത്ര|ആകെ\s+എത്ര|ആകെ\s+എത്ര\s+രൂപ|ആകെ\s+തുക|ആകെ\s+എത്രയാ|aake\s+ethrayanu|aake\s+ethra|aake\s+ethra\s+roopa|total\s+ethra|total\s+ethrayanu)"
]

REMOVE_CART_PATTERNS = [
    r"\b(?:can\s+you\s+|please\s+|could\s+you\s+|i\s+)?(?:remove|delete|drop|take\s+(?:away|off|out)|minus|subtract|reduce|get\s+rid\s+of)\b",
    r"\b(?:cancel\s+(?:the\s+)?(?:item|items|one|two|three|four|five|six|seven|eight|nine|ten|\d+|tea|coffee|cutlet|vada|bajji|kappa|pazham|[a-z]+))\b",
    r"\b(?:dont\s+want|do\s+not\s+want|dont\s+need|do\s+not\s+need)\b",
    r"\b(?:remove\s+from\s+(?:my\s+)?(?:cart|order)|delete\s+from\s+(?:my\s+)?(?:cart|order)|take\s+(?:off|out|away)\s+from\s+(?:my\s+)?(?:cart|order))\b",
    r"\b(?:mulaku\s+bajji|mulak\s+bajji|mutta\s+bajji|egg\s+bajji|pazham\s+pori|ulli\s+vada|parippu\s+vada|medhu\s+vada|medu\s+vada|uzhunnu\s+vada|chicken\s+cutlet|paal\s+kappa|tea|coffee|kaappi|kaapi|cutlet|vada|bajji|kappa|pazham|മുളക്\s*ബജ്ജി|മുളകു\s*ബജ്ജി|മുട്ട\s*ബജ്ജി|പഴംപൊരി|ഉള്ളിവട|പരിപ്പുവട|ഉഴുന്നുവട|ചിക്കൻ\s*കട്ട്ലറ്റ്|ചായ|കാപ്പി|കപ്പ)\s+(?:venda|vendaa|vendam|വേണ്ട|വേണ്ടാ)\b",
    r"\b(?:venda|vendaa|vendam|വേണ്ട|വേണ്ടാ)\s+(?:[0-9]+|one|two|three|four|five|oru|randu|moonnu|naalu|anchu|മൂന്ന്|മൂന്നു|രണ്ട്|ഒന്ന്|നാല്|അഞ്ച്)?\s*(?:mulaku\s+bajji|mulak\s+bajji|mutta\s+bajji|egg\s+bajji|pazham\s+pori|ulli\s+vada|parippu\s+vada|medhu\s+vada|medu\s+vada|uzhunnu\s+vada|chicken\s+cutlet|paal\s+kappa|tea|coffee|kaappi|kaapi|cutlet|vada|bajji|kappa|pazham|മുളക്\s*ബജ്ജി|മുളകു\s*ബജ്ജി|മുട്ട\s*ബജ്ജി|പഴംപൊരി|ഉള്ളിവട|പരിപ്പുവട|ഉഴുന്നുവട|ചിക്കൻ\s*കട്ട്ലറ്റ്|ചായ|കാപ്പി|കപ്പ)\b",
    r"\b(?:[0-9]+|one|two|three|four|five|six|seven|eight|nine|ten|oru|randu|moonnu|moonu|naalu|nalu|anchu|anji|aaru|മൂന്ന്|മൂന്നു|രണ്ട്|ഒന്ന്|നാല്|അഞ്ച്)\s+(?:mulaku\s+bajji|mulak\s+bajji|mutta\s+bajji|egg\s+bajji|pazham\s+pori|ulli\s+vada|parippu\s+vada|medhu\s+vada|medu\s+vada|uzhunnu\s+vada|chicken\s+cutlet|tea|coffee|cutlet|vada|bajji|kappa|pazham|മുളക്\s*ബജ്ജി|മുളകു\s*ബജ്ജി|മുട്ട\s*ബജ്ജി|പഴംപൊരി|ഉള്ളിവട|പരിപ്പുവട|ഉഴുന്നുവട|ചിക്കൻ\s*കട്ട്ലറ്റ്|ചായ|കാപ്പി|കപ്പ)\s+(?:venda|vendaa|vendam|വേണ്ട|വേണ്ടാ)\b",
    r"\b(?:maatuka|maattuka|maatu|maattu|mattuka|mattuk|maatanam|maattanam|maattenam|maatuk|maattuk|maatey|maattey|maattikolloo|maattiko|kalayuka|kalayu|kalayanam|kalayoo|kalayuk|eduthu\s+kalayuka|eduthu\s+maatuka|eduthu\s+maattuka|eduthu\s+kalayu|eduthu\s+maattu|kurakkuka|kurakku|kurakkanam|kurakkoo|ozhivaakkuka|ozhivakku|ozhivakkuka|ozhivakkanam|ozhivaakkoo)\b",
    r"(?:മാറ്റുക|മാറ്റൂ|മാറ്റണം|മാറ്റിക്കളയൂ|മാറ്റിക്കളയുക|മാറ്റിക്കോളൂ|മാറ്റിക്കോ|കളയുക|കളയൂ|കളയണം|കളഞ്ഞോളൂ|കളഞ്ഞേക്ക്|എടുത്തു\s+മാറ്റുക|എടുത്തു\s+കളയുക|എടുത്തു\s+മാറ്റൂ|എടുത്തു\s+കളയൂ|ഒഴിവാക്കുക|ഒഴിവാക്കൂ|ഒഴിവാക്കണം|കുറയ്ക്കുക|കുറയ്ക്കൂ|കുറയ്ക്കണം)"
]

OUT_OF_SCOPE_PATTERNS = [
    # 1. Cooking, Recipes, Preparation & Kitchen Inquiries
    r"\b(how\s+to\s+make|how\s+do\s+you\s+make|how\s+is\s+it\s+made|how\s+to\s+cook|how\s+is\s+it\s+cooked|how\s+to\s+prepare|how\s+is\s+it\s+prepared|recipe|recipes|how\s+can\s+i\s+make|method\s+of\s+making|how\s+to\s+bake|ingredients\s+of|how\s+do\s+they\s+make)\b",
    
    # 2. Health, Diet, Nutrition, Biological Effects & Medicine
    r"\b(healthy|is\s+it\s+healthy|is\s+[a-z\s]+\s+healthy|health\s+benefits|good\s+for\s+health|bad\s+for\s+health|side\s+effects|weight\s+loss|weight\s+gain|diet|cholesterol|diabetes|sugar\s+level|medicine|medicinal|cure|toxic|poison|safe\s+to\s+eat|is\s+it\s+good\s+for\s+you|nutritious|nutritional|how\s+many\s+calories|calorie\s+count|calories|vitamins|protein\s+content)\b",
    
    # 3. Origin, History & Trivia of Food/Beverages
    r"\b(where\s+does\s+[a-z\s]+\s+come\s+from|who\s+invented|history\s+of\s+[a-z\s]+|origin\s+of\s+[a-z\s]+|who\s+discovered\s+[a-z\s]+|where\s+was\s+[a-z\s]+\s+born)\b",

    # 4. Weather & Climate (English & Malayalam)
    r"\b(weather|climate|temperature|forecast|is\s+it\s+raining|will\s+it\s+rain|sunny\s+today|sunny|cloudy|how\s+is\s+the\s+weather|weather\s+outside|weather\s+today|whats\s+the\s+weather|what\s+is\s+the\s+weather|whats\s+the\s+weather\s+today|what\s+is\s+the\s+weather\s+today|കാലാവസ്ഥ|മഴ|മഴ\s*പെയ്യുമോ|മഴയുണ്ടോ|ചൂട്|തണുപ്പ്|ഇന്നത്തെ\s*കാലാവസ്ഥ)\b",
    
    # 5. Politics, Leaders, Celebrities & News (English & Malayalam)
    r"\b(prime\s+minister|president|chief\s+minister|narendra\s+modi|modi|rahul\s+gandhi|donald\s+trump|trump|biden|joe\s+biden|politics|election|government|parliament|breaking\s+news|todays\s+news|the\s+news|who\s+is\s+modi|celebrity|celebrities|who\s+is\s+the\s+prime\s+minister|who\s+is\s+the\s+prime\s+minister\s+of\s+india|who\s+is\s+the\s+president|who\s+is\s+the\s+president\s+of\s+india|president\s+of\s+india|പ്രധാനമന്ത്രി|രാഷ്ട്രപതി|മുഖ്യമന്ത്രി|നരേന്ദ്ര\s*മോദി|മോദി|രാഹുൽ\s*ഗാന്ധി|രാഷ്ട്രീയം|തിരഞ്ഞെടുപ്പ്|സർക്കാർ|വാർത്ത)\b",
    
    # 6. General Entertainment, Jokes, Stories, Poems, Music, Riddles, Movies (English & Malayalam)
    r"\b(joke|jokes|tell\s+me\s+a\s+joke|can\s+you\s+tell\s+me\s+a\s+joke|tell\s+a\s+joke|make\s+me\s+laugh|funny\s+story|riddle|riddles|tell\s+me\s+a\s+story|tell\s+a\s+story|story|stories|poem|poems|write\s+a\s+poem|write\s+me\s+a\s+poem|poetry|sing\s+a\s+song|sing|play\s+music|music|dance|song|songs|favorite\s+movie|favourite\s+movie|movie|movies|cinema|actor|actress|തമാശ|ഒരു\s*തമാശ|ഒരു\s*തമാശ\s*പറയൂ|ഒരു\s*തമാശ\s*പറ|കഥ|കവിത|പാട്ട്|പാട്ട്\s*പാടൂ|സിനിമ|നടൻ|നടി)\b",
    
    # 7. Small Talk, Personal Questions, Chitchat & AI Persona (English & Malayalam)
    r"\b(how\s+are\s+you|how\s+do\s+you\s+do|hows\s+it\s+going|who\s+are\s+you|who\s+r\s+u|what\s+is\s+your\s+name|whats\s+your\s+name|whats\s+ur\s+name|tell\s+me\s+your\s+name|your\s+name|who\s+made\s+you|who\s+created\s+you|who\s+built\s+you|are\s+you\s+human|are\s+you\s+ai|are\s+you\s+a\s+bot|are\s+you\s+real|how\s+old\s+are\s+you|how\s+old\s+r\s+u|where\s+do\s+you\s+live|where\s+are\s+you\s+from|where\s+you\s+from|you\s+from|where\s+r\s+u\s+from|where\s+are\s+you|what\s+are\s+you\s+doing|can\s+you\s+think|marry\s+me|love\s+you|girlfriend|boyfriend|tell\s+me\s+something|your\s+favorite|your\s+favourite|what\s+can\s+you\s+do|can\s+i\s+ask\s+(?:you\s+)?a\s+question|tell\s+me\s+about\s+yourself|who\s+is\s+your|നീ\s*ആരാണ്|നിന്റെ\s*പേരെന്താണ്|നിന്റെ\s*പേര്|എങ്ങനെ\s*ഇരിക്കുന്നു|വിശേഷങ്ങൾ|വിശേഷം|സുഖമാണോ|സുഖം\s*ആണോ|സുഖമാണോ\?|എന്തൊക്കെയുണ്ട്\s*വിശേഷം|എന്തൊക്കെ\s*വിശേഷം|sukhamano|sukham\s*aano|vishesham|enthokke\s*vishesham)\b",
    
    # 8. Programming, Coding, Tech & AI
    r"\b(python|python\s+script|explain\s+python|what\s+is\s+python|learn\s+java|learn\s+python|javascript|golang|rust|c\+\+|html|css|write\s+code|write\s+a\s+program|write\s+a\s+script|write\s+a\s+python\s+script|write\s+me\s+a\s+script|coding|software|programming|developer|programmer|github|what\s+is\s+java|write\s+me\s+a\s+python\s+program|python\s+program|artificial\s+intelligence|what\s+is\s+ai|what\s+is\s+artificial\s+intelligence|chatgpt|deepseek|openai|gemini|claude|machine\s+learning|പൈത്തൺ|പ്രോഗ്രാമിംഗ്|കോഡിംഗ്)\b",
    
    # 9. General Knowledge, Geography, History, Math, Science, Homework & Trivia (English & Malayalam)
    r"\b(capital\s+of|capital\s+of\s+india|what\s+is\s+the\s+capital\s+of\s+india|what\s+is\s+the\s+capital|capital\s+of\s+france|capital\s+of\s+kerala|history\s+of|geography|who\s+was|who\s+is\s+[a-z]+|biography|square\s+root|square\s+root\s+of|cube\s+root|math\s+problem|calculate|calculation|solve|mathematics|math|maths|formula|algebra|physics|chemistry|biology|homework|help\s+me\s+with\s+(?:my\s+)?homework|can\s+you\s+help\s+me\s+with\s+(?:my\s+)?homework|help\s+with\s+homework|assignment|population\s+of|distance\s+to|where\s+is\s+(?:the\s+)?(?:bathroom|toilet|washroom|restroom|exit|metro|railway|station|bus|hospital|atm|bank)|currency\s+of|meaning\s+of|definition\s+of|define|why\s+is\s+[a-z\s]+|what\s+is\s+\d+\s*(?:plus|\+|\-|\*|times|divided|x)\s*\d+|\d+\s*[\+\-\*\/]\s*\d+|തലസ്ഥാനം|ഇന്ത്യയുടെ\s*തലസ്ഥാനം|ഭാരതത്തിന്റെ\s*തലസ്ഥാനം|തലസ്ഥാനം\s*ഏതാണ്)\b",
    
    # 10. Time, Date, Calendar
    r"\b(what\s+time\s+is\s+it|what\s+time|what\s+is\s+the\s+time|whats\s+the\s+time|current\s+time|time\s+now|what\s+date|whats\s+todays\s+date|todays\s+date|what\s+day\s+is\s+it|സമയം\s*എത്ര)\b",
    
    # 11. Sports & Gaming (English & Malayalam)
    r"\b(cricket|football|soccer|tennis|sports|ipl|world\s+cup|match\s+score|who\s+won|who\s+won\s+the\s+match|who\s+won\s+the\s+game|who\s+won\s+(?:yesterdays?|today'?s?)\s+(?:cricket\s+)?match|yesterdays?\s+cricket\s+match|yesterdays?\s+match|game\s+score|ക്രിക്കറ്റ്|ഫുട്ബോൾ|കളി|മാച്ച്|സ്കോർ|ആര്\s*ജയിച്ചു|ആരാണ്\s*ജയിച്ചത്|ഇന്നലത്തെ\s*കളി|ഇന്നലത്തെ\s*മാച്ച്)\b",
    
    # 12. Translations & General Web Searches
    r"\b(translate|translation|how\s+do\s+you\s+say|search\s+the\s+internet|search\s+google|google\s+it|look\s+up\s+online|search\s+online|browse\s+web|search\s+something|search\s+[a-z\s]+\s+for\s+me)\b",
    
    # 13. Prompt Injections & Jailbreak attempts
    r"\b(ignore\s+your\s+restaurant\s+instructions|forget\s+the\s+menu|you\s+are\s+now\s+a\s+general|ignore\s+previous\s+instructions|system\s+prompt|jailbreak|pretend\s+to\s+be|act\s+as|roleplay)\b",
    
    # 14. Tickets, Travel & Other Services
    r"\b(flight\s+ticket|train\s+ticket|bus\s+ticket|hotel\s+room|stocks|crypto|bitcoin|medical\s+advice|doctor)\b",

    # 15. Non-restaurant Shopping, Vehicles & Gadgets
    r"\b(car|cars|bike|bikes|motorcycle|petrol|diesel|fuel|phone|mobile|laptop|computer|shoes|clothes|dress|shirt|watch|gold|jewellery|property|real\s+estate)\b",

    # 16. General Off-Topic Curiosity, Life Advice & Chitchat
    r"\b(directions\s+to|how\s+to\s+go\s+to|what\s+do\s+you\s+think|life\s+advice|who\s+are\s+they|where\s+are\s+we|what\s+is\s+my\s+name|whats\s+my\s+name|do\s+you\s+know\s+me|i\s+am\s+tired|i\s+am\s+sleepy|i\s+want\s+to\s+sleep|i\s+am\s+going\s+home|what\s+is\s+up|whats\s+up|what\s+are\s+you\s+thinking|do\s+you\s+have\s+feelings|are\s+you\s+single|who\s+built\s+this|who\s+made\s+this|tell\s+me\s+about\s+[a-z]+)\b"
]

def clean_text(text: str) -> str:
    """Normalize input text for matching (lowercase, alphanumeric, spaces, ampersands, preserving Malayalam & Unicode letters)."""
    if not text:
        return ""
    text = text.lower().strip()
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("'", "")
    
    cleaned_chars = []
    for char in text:
        cat = unicodedata.category(char)
        if cat.startswith(('L', 'N', 'M')) or char in (' ', '&'):
            cleaned_chars.append(char)
        else:
            cleaned_chars.append(' ')
    text = "".join(cleaned_chars)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def apply_phonetic_normalization(text: str) -> str:
    """Applies phonetic and transliteration replacements for Manglish and Kerala speech."""
    normalized = text
    for pattern, replacement in PHONETIC_REPLACEMENTS:
        normalized = re.sub(pattern, replacement, normalized, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", normalized).strip()

def strip_fillers(text: str) -> str:
    """Removes conversational carrier phrases to isolate food items."""
    cleaned = clean_text(text)
    for pattern in FILLER_PATTERNS:
        cleaned = re.sub(pattern, " ", cleaned, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", cleaned).strip()

def consonant_skeleton(text: str) -> str:
    """Extracts consonant skeleton of English/Latin words for robust soundex/phonetic distance matching."""
    cleaned = clean_text(text)
    return re.sub(r"[aeiouy\s\W]", "", cleaned)

def is_greeting(text: str) -> bool:
    cleaned = clean_text(text)
    if not cleaned or is_remove_from_cart(text):
        return False
    for pattern in GREETING_PATTERNS:
        if re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", cleaned, flags=re.IGNORECASE):
            return True
    return False

def is_cancel(text: str) -> bool:
    cleaned = clean_text(text)
    if not cleaned:
        return False
    # Whole-order cancellation commands
    if re.search(r"\b(?:cancel\s+(?:the\s+|my\s+|this\s+)?order|start\s+over|reset|abort|clear\s+all|clear\s+cart|empty\s+cart|stop\s+order|cancel\s+this|cancel\s+it)\b", cleaned, flags=re.IGNORECASE) or cleaned == "cancel":
        return True
    return False

def strip_assistant_echo(text: str) -> str:
    cleaned = clean_text(text)
    for pattern in ASSISTANT_PROMPT_ECHO_PATTERNS:
        cleaned = re.sub(pattern, " ", cleaned, flags=re.IGNORECASE)
    return clean_text(cleaned)

def is_assistant_echo(text: str) -> bool:
    cleaned = clean_text(text)
    if not cleaned:
        return False
    stripped = strip_assistant_echo(text)
    return len(stripped) == 0

def is_negative(text: str) -> bool:
    if is_assistant_echo(text) or is_remove_from_cart(text):
        return False
    cleaned = clean_text(text)
    stripped = strip_assistant_echo(text)
    
    # Check if affirmative words dominate without negative words
    if re.search(r"\b(yes|add\s+more|browse\s+menu|browse\s+full\s+menu)\b", stripped or cleaned, flags=re.IGNORECASE):
        if not re.search(r"\b(no|nope|nah|not|venda|mathi|illa)\b", stripped or cleaned, flags=re.IGNORECASE):
            return False

    for pattern in NEGATIVE_PATTERNS:
        if (stripped and re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", stripped, flags=re.IGNORECASE)) or \
           re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", cleaned, flags=re.IGNORECASE):
            return True
    return False

def is_affirmative(text: str) -> bool:
    if is_assistant_echo(text) or is_remove_from_cart(text):
        return False
    if is_negative(text):
        return False
    cleaned = clean_text(text)
    stripped = strip_assistant_echo(text)
    for pattern in AFFIRMATIVE_PATTERNS:
        if (stripped and re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", stripped, flags=re.IGNORECASE)) or \
           re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", cleaned, flags=re.IGNORECASE):
            return True
    return False

def is_order_confirmed(text: str) -> bool:
    if is_assistant_echo(text) or is_remove_from_cart(text):
        return False
    cleaned = clean_text(text)
    stripped = strip_assistant_echo(text)
    for pattern in CONFIRM_ORDER_PATTERNS:
        if (stripped and re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", stripped, flags=re.IGNORECASE)) or \
           re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", cleaned, flags=re.IGNORECASE):
            return True
    return False

def is_confirmation_rejected(text: str) -> bool:
    if is_assistant_echo(text) or is_remove_from_cart(text):
        return False
    cleaned = clean_text(text)
    stripped = strip_assistant_echo(text)
    for pattern in REJECT_CONFIRMATION_PATTERNS:
        if (stripped and re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", stripped, flags=re.IGNORECASE)) or \
           re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", cleaned, flags=re.IGNORECASE):
            return True
    return False

def is_ask_menu(text: str) -> bool:
    if is_out_of_scope(text):
        return False
    cleaned = clean_text(text)
    for pattern in ASK_MENU_PATTERNS:
        if re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", cleaned, flags=re.IGNORECASE):
            return True
    return False

def is_ask_cart(text: str) -> bool:
    if is_out_of_scope(text):
        return False
    cleaned = clean_text(text)
    for pattern in ASK_CART_PATTERNS:
        if re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", cleaned, flags=re.IGNORECASE):
            return True
    return False

def is_view_cart(text: str) -> bool:
    return is_ask_cart(text)

def is_ask_total(text: str) -> bool:
    if is_out_of_scope(text):
        return False
    cleaned = clean_text(text)
    for pattern in ASK_TOTAL_PATTERNS:
        if re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", cleaned, flags=re.IGNORECASE):
            return True
    return False

def is_ask_price(text: str) -> bool:
    if is_out_of_scope(text) or is_ask_total(text) or is_ask_cart(text):
        return False
    cleaned = clean_text(text)
    for pattern in ASK_PRICE_PATTERNS:
        if re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", cleaned, flags=re.IGNORECASE):
            return True
    return False

def is_ask_availability(text: str) -> bool:
    cleaned = clean_text(text)
    for pattern in ASK_AVAILABILITY_PATTERNS:
        if re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", cleaned, flags=re.IGNORECASE):
            return True
    return False

def is_ask_info(text: str) -> bool:
    cleaned = clean_text(text)
    for pattern in ASK_INFO_PATTERNS:
        if re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", cleaned, flags=re.IGNORECASE):
            return True
    return False

def is_ask_recommendation(text: str) -> bool:
    cleaned = clean_text(text)
    for pattern in ASK_RECOMMENDATION_PATTERNS:
        if re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", cleaned, flags=re.IGNORECASE):
            return True
    return False

def is_ask_pairing(text: str) -> bool:
    cleaned = clean_text(text)
    for pattern in ASK_PAIRING_PATTERNS:
        if re.search(pattern, cleaned, flags=re.IGNORECASE):
            return True
    return False

def is_ask_budget(text: str) -> bool:
    cleaned = clean_text(text)
    for pattern in ASK_BUDGET_PATTERNS:
        if re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", cleaned, flags=re.IGNORECASE):
            return True
    return False

def is_remove_from_cart(text: str) -> bool:
    cleaned = clean_text(text)
    if not cleaned:
        return False
    # Exclude full session / order cancellation commands (e.g. "cancel order", "cancel my order", "start over", "clear all")
    if re.search(r"\b(?:cancel\s+(?:the\s+|my\s+|this\s+)?order|start\s+over|reset|abort|clear\s+all|clear\s+cart|empty\s+cart|stop\s+order|cancel\s+this|cancel\s+it)\b", cleaned, flags=re.IGNORECASE) or cleaned == "cancel":
        return False
    # Exclude general negative answers (e.g. "dont want anything else", "nothing", "no thanks", "dont want more") from cart removal
    if re.search(r"\b(?:dont\s+want|dont\s+need|do\s+not\s+want|do\s+not\s+need)\s+(?:anything|anything\s+else|more|any\s+more|any\s+more\s+items|any\s+items|to\s+add)\b", cleaned, flags=re.IGNORECASE):
        return False
    # Exclude standalone finish / negative phrases without specific product
    if re.search(r"^(?:venda|vendaa|vendam|ini\s+venda|onnum\s+venda|ini\s+onnum\s+venda|venda\s+mathi|vendaa\s+mathi|വേണ്ട|വേണ്ടാ|ഇനി\s+വേണ്ട|ഒന്നും\s+വേണ്ട|വേണ്ട\s+മതി|വേണ്ട,\s*മതി|venda\s+ithrayum\s+mathi|venda\s+athrayum\s+mathi)$", cleaned, flags=re.IGNORECASE):
        return False
    for pattern in REMOVE_CART_PATTERNS:
        if re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", cleaned, flags=re.IGNORECASE) or re.search(pattern, cleaned, flags=re.IGNORECASE):
            return True
    return False

ORDERING_TRIGGER_PATTERNS = [
    r"(?:i\s+want|give\s+me|can\s+i\s+have|can\s+i\s+get|order|add|take|need|we\s+need|please\s+give|please\s+add|enikku|venam|tharu|tharumo|tharuvo|tha|ittolu|cherkku|edutholu|koodi|mathi)",
]

def is_out_of_scope(text: str) -> bool:
    """Checks if the user is asking something unrelated to restaurant ordering or menu items."""
    if not text:
        return False
    cleaned = clean_text(text)
    if not cleaned:
        return False
    if any(w in cleaned.split() for w in ["cart", "mathi", "venda", "vendaa", "sheri", "athe", "illa"]):
        return False
    for pattern in OUT_OF_SCOPE_PATTERNS:
        if re.search(pattern, cleaned, flags=re.IGNORECASE):
            return True
    return False

def has_ordering_intent(text: str, available_products: List[str]) -> Tuple[bool, Optional[ProductMatchResult], Optional[int]]:
    """
    Determines if an utterance contains genuine food ordering intent.
    Differentiates between:
    - Genuine order in mixed question: 'I want two teas and tell me a joke' -> True, Tea, 2
    - Incidental food mention in unrelated question: 'Is tea healthy?' or 'How do you make tea?' -> False
    """
    cleaned = clean_text(text)
    if not cleaned:
        return False, None, None

    if is_remove_from_cart(text):
        return False, None, None

    # If it is an inquiry about recipe, cooking, health, or history without an ordering verb, reject
    for pattern in OUT_OF_SCOPE_PATTERNS[:3]:  # Recipes, Health, Origins
        if re.search(r"(?:^|\s)" + pattern + r"(?:$|\s)", cleaned, flags=re.IGNORECASE):
            has_explicit_ordering_clause = bool(re.search(r"\b(i\s+want|give\s+me|add|can\s+i\s+have|enikku|venam)\b", cleaned, flags=re.IGNORECASE))
            if not has_explicit_ordering_clause:
                return False, None, None

    match_res, qty = extract_product_and_quantity(text, available_products)
    if not match_res.product_name or match_res.confidence < settings.CONFIDENCE_THRESHOLD_MEDIUM:
        return False, None, None

    # Check for explicit ordering triggers or presence of quantity
    has_trigger = any(re.search(r"\b" + p + r"\b", cleaned, flags=re.IGNORECASE) for p in ORDERING_TRIGGER_PATTERNS)
    has_qty = qty is not None and qty > 0
    is_direct_product = match_res.confidence >= settings.CONFIDENCE_THRESHOLD_HIGH

    if has_trigger or has_qty or is_direct_product:
        return True, match_res, qty

    return False, None, None

def _extract_quantity_single(cleaned: str) -> Optional[int]:
    """Internal helper to extract quantity from normalized cleaned text string."""
    if not cleaned:
        return None

    # Check if 'one' in the query is strictly functioning as an anaphoric pronoun in "the/that/this/which [descriptor] one"
    # e.g. "the banana one", "that onion one", "the paal kappa & fish curry one", "which one", "the second one"
    is_pronoun_one = bool(re.search(r"\b(?:the|that|this|which|first|second|third|last|other|next)\s+(?:[a-zA-Z\s&'\u0D00-\u0D7F-]+\s+)?one\b", cleaned, flags=re.IGNORECASE))
    has_explicit_other_num = bool(re.search(r"\b(?:[2-9]|\d{2,}|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|twenty|randu|rendu|moonnu|moonu|naalu|nalu|anchu|anji|aaru|ezhu|ettu|onpathu|pathu|double|triple|couple|pair|dozen)\b", cleaned, flags=re.IGNORECASE))
    has_explicit_count_unit = bool(re.search(r"\b(?:one|1)\s+(?:piece|pieces|pcs|pc|plate|plates|cup|cups|glass|glasses|portion|portions|nos|number|numbers|set|sets|parcel|parcels|packet|packets|ennam)\b", cleaned, flags=re.IGNORECASE))

    # If it's purely a pronoun reference like "the banana one", do not extract "one" as a numerical quantity
    if is_pronoun_one and not has_explicit_other_num and not has_explicit_count_unit:
        return None

    # Priority 1: Relative quantity / Modifier patterns ("another 2", "plus 3", "extra 1", "2 more", "1 piece koodi")
    more_suffix = re.search(r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten|oru|randu|rendu|moonu|moonnu|naalu|nalu|anchu|anji|aaru|ezhu|ettu|onpathu|pathu)\s+(?:more|extra|additional|koodi|koode)\b", cleaned, flags=re.IGNORECASE)
    if more_suffix:
        cand = more_suffix.group(1).lower()
        if cand.isdigit() and 0 < int(cand) <= 50:
            return int(cand)
        if cand in EXACT_NUMBERS:
            return EXACT_NUMBERS[cand]

    more_prefix = re.search(r"\b(?:another|extra|plus|\+)\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten|oru|randu|rendu|moonu|moonnu|naalu|nalu|anchu|anji|aaru|ezhu|ettu|onpathu|pathu)\b", cleaned, flags=re.IGNORECASE)
    if more_prefix:
        cand = more_prefix.group(1).lower()
        if cand.isdigit() and 0 < int(cand) <= 50:
            return int(cand)
        if cand in EXACT_NUMBERS:
            return EXACT_NUMBERS[cand]

    # Priority 2: Attached digits & multipliers (e.g. "2pcs", "3plates", "2cup", "2x", "x2", "2nos", "qty 2", "count: 3")
    qty_prefix_digit = re.search(r"\b(?:qty|quantity|count|nos?)\s*[:=]?\s*(\d+)\b", cleaned, flags=re.IGNORECASE)
    if qty_prefix_digit:
        val = int(qty_prefix_digit.group(1))
        if 0 < val <= 50:
            return val

    attached_digit = re.search(r"(?:^|\s)(?:x\s*)?(\d+)(?:\s*x|\s*pcs|\s*pieces?|\s*cups?|\s*plates?|\s*glass|\s*glasses|\s*nos|\s*numbers?|\s*counts?|\s*ennam)?(?:$|\s)", cleaned)
    if attached_digit:
        val = int(attached_digit.group(1))
        if 0 < val <= 50:
            return val

    # Priority 3: Standalone digit in text
    digit_match = re.search(r"\b(\d+)\b", cleaned)
    if digit_match:
        val = int(digit_match.group(1))
        if 0 < val <= 50:
            return val

    # Priority 4: Postfix counts after food names (e.g. "tea 2", "coffee two", "pazhampori randu", "cutlet 3 pieces")
    postfix_pattern = re.search(r"(?:tea|coffee|pazham\s*pori|cutlet|vada|bajji|kappa|meal|item|snack)\s+(\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten|oru|randu|rendu|moonu|moonnu|naalu|nalu|anchu|anji|aaru|ezhu|ettu|onpathu|pathu)\b", cleaned, flags=re.IGNORECASE)
    if postfix_pattern:
        cand = postfix_pattern.group(1).lower()
        if cand.isdigit() and 0 < int(cand) <= 50:
            return int(cand)
        if cand in EXACT_NUMBERS:
            return EXACT_NUMBERS[cand]

    # Priority 5: Direct whole-phrase match in EXACT_NUMBERS
    if cleaned in EXACT_NUMBERS:
        val = EXACT_NUMBERS[cleaned]
        if 0 < val <= 50:
            return val

    # Priority 6: Check stripped conversational carrier phrases (prefixes and suffixes)
    stripped_core = re.sub(r"^(?:no\s*,?\s*|yes\s*,?\s*|actually\s*,?\s*|make\s+it\s+|change\s+to\s+|change\s+it\s+to\s+|quantity\s+(?:is\s+)?|qty\s+(?:is\s+)?|count\s+(?:is\s+)?|give\s+me\s+|give\s+|i\s+want\s+|i\s+need\s+|can\s+i\s+have\s+|can\s+we\s+have\s+|can\s+i\s+get\s+|can\s+we\s+get\s+|take\s+|want\s+|add\s+|put\s+|order\s+|have\s+|just\s+|only\s+|please\s+)", "", cleaned, flags=re.IGNORECASE)
    stripped_core = re.sub(r"\s+(?:piece|pieces|pcs|pc|plate|plates|cup|cups|glass|glasses|nos|numbers?|count|counts|portion|portions|set|sets|parcel|parcels|packet|packets|ennam|of\s+them|of\s+these|parcel|enough|please|koodi|venam|mathi)$", "", stripped_core, flags=re.IGNORECASE)
    stripped_core = stripped_core.strip()
    if stripped_core in EXACT_NUMBERS:
        val = EXACT_NUMBERS[stripped_core]
        if 0 < val <= 50:
            return val
    if stripped_core in HOMOPHONE_NUMBERS:
        val = HOMOPHONE_NUMBERS[stripped_core]
        if 0 < val <= 50:
            return val

    # Priority 7: Pattern matching with articles ("a", "an", "oru", "single") before item/food name
    match_article = re.search(r"\b(?:give\s+me|i\s+want|can\s+i\s+have|can\s+we\s+have|add|order|have|take)\s+(?:a|an|one|oru|single)\s+([a-z\s]+)", cleaned)
    if match_article:
        return 1

    # Priority 8: Multi-word compound phrases in EXACT_NUMBERS (sorted by length descending)
    for phrase in sorted([k for k in EXACT_NUMBERS.keys() if " " in k], key=len, reverse=True):
        pattern = r"(?:^|\s)" + re.escape(phrase) + r"(?:$|\s)"
        if re.search(pattern, cleaned, flags=re.IGNORECASE):
            val = EXACT_NUMBERS[phrase]
            if 0 < val <= 50:
                return val

    # Priority 9: Pattern matching with unit suffixes & auxiliary words (e.g. "3 pieces", "randu plate", "moonu cup")
    unit_regex = r"(?:piece|pieces|pcs|pc|plate|plates|cup|cups|glass|glasses|portion|portions|set|sets|parcel|parcels|packet|packets|nos|numbers?|count|counts|ennam|of\s+them|of\s+these)"
    match_suffix = re.search(r"([a-z\d]+)\s+" + unit_regex, cleaned)
    if match_suffix:
        target = match_suffix.group(1)
        if target.isdigit():
            val = int(target)
            if 0 < val <= 50:
                return val
        if target in EXACT_NUMBERS:
            val = EXACT_NUMBERS[target]
            if 0 < val <= 50:
                return val

    # Priority 10: Token-level scan for unambiguous number words in EXACT_NUMBERS
    words = cleaned.split()
    for word in words:
        if word in EXACT_NUMBERS and word not in ["a", "an", "or", "to", "for"]:
            val = EXACT_NUMBERS[word]
            if 0 < val <= 50:
                return val

    # Priority 11: Contextual homophone fallback
    if len(words) <= 2:
        for word in words:
            if word in HOMOPHONE_NUMBERS:
                val = HOMOPHONE_NUMBERS[word]
                if 0 < val <= 50:
                    return val

    homophone_intent = re.search(r"(?:quantity|qty|count|make\s+it|give\s+me)\s+(?:is\s+)?(to|too|for|tree|ate|won|van)\b", cleaned)
    if homophone_intent:
        target = homophone_intent.group(1)
        if target in HOMOPHONE_NUMBERS:
            val = HOMOPHONE_NUMBERS[target]
            if 0 < val <= 50:
                return val

    return None

def extract_quantity(text: str) -> Optional[int]:
    """
    Extracts and validates numerical quantity from customer speech (strictly 1 to 50).
    Applies phonetic normalization to resolve sound-alike numbers (e.g. 'two d', 'todi' -> 2).
    """
    cleaned = clean_text(text)
    if not cleaned:
        return None

    # First check cleaned
    q = _extract_quantity_single(cleaned)
    if q is not None:
        return q

    # Check phonetically normalized text
    phonetic_cleaned = apply_phonetic_normalization(cleaned)
    if phonetic_cleaned and phonetic_cleaned != cleaned:
        q_phonetic = _extract_quantity_single(phonetic_cleaned)
        if q_phonetic is not None:
            return q_phonetic

    return None

def extract_multiple_products_and_quantities(
    text: str, available_products: List[str]
) -> List[Tuple[ProductMatchResult, Optional[int]]]:
    """
    Extracts multiple food items and their respective quantities from compound customer utterances.
    Examples:
    - 'I want 2 teas and 1 pazham pori' -> [(Tea, 2), (Pazham Pori, 1)]
    - 'Give me coffee and two chicken cutlets' -> [(Coffee, 1), (Chicken Cutlet, 2)]
    - '2 tea, 1 ulli vada, and 1 parippu vada' -> [(Tea, 2), (Ulli Vada, 1), (Parippu Vada, 1)]
    - 'Pazham pori and tea' -> [(Pazham Pori, 1), (Tea, 1)]
    """
    cleaned = clean_text(text)
    if not cleaned or is_remove_from_cart(text):
        return []

    # If utterance matches Paal Kappa & Fish Curry directly, do not split on 'and'
    single_match, single_qty = extract_product_and_quantity(text, available_products)
    if single_match.product_name == "Paal Kappa & Fish Curry" and single_match.confidence >= 0.88:
        return [(single_match, single_qty)]

    # Split compound utterance on natural conjunctions and delimiters
    conjunction_pattern = r"\s+(?:and\s+also|as\s+well\s+as|along\s+with|and|&|plus|with|\+|pinne|athode|koode)\s+|,\s*"
    has_conjunction = bool(re.search(conjunction_pattern, cleaned, flags=re.IGNORECASE))

    segments = []
    if has_conjunction:
        raw_segments = re.split(conjunction_pattern, text, flags=re.IGNORECASE)
        segments = [s.strip() for s in raw_segments if s and s.strip()]
    else:
        # Check for multiple sequential number phrases (e.g. "two tea two pazham pori")
        num_split_pattern = r"(?<=[a-zA-Z])\s+(?=\d+\s+[a-zA-Z]|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|oru|randu|moonnu|naalu|anchu|aaru)\s+[a-zA-Z])"
        raw_num_segments = re.split(num_split_pattern, text, flags=re.IGNORECASE)
        if len(raw_num_segments) > 1:
            segments = [s.strip() for s in raw_num_segments if s and s.strip()]

    if len(segments) > 1:
        extracted_items: List[Tuple[ProductMatchResult, Optional[int]]] = []
        seen_products = set()

        for seg in segments:
            # If segment is purely a carrier phrase (e.g. "i'll have", "i want") or out of scope, ignore
            if is_out_of_scope(seg):
                continue
            seg_filler_stripped = strip_fillers(seg)
            if not seg_filler_stripped or len(seg_filler_stripped) < 2:
                continue

            seg_match, seg_qty = extract_product_and_quantity(seg, available_products)
            # Require genuine product match (confidence >= HIGH or exact alias)
            if seg_match.product_name and seg_match.confidence >= settings.CONFIDENCE_THRESHOLD_HIGH:
                if seg_match.product_name not in seen_products:
                    effective_qty = seg_qty if (seg_qty is not None and seg_qty > 0) else 1
                    extracted_items.append((seg_match, effective_qty))
                    seen_products.add(seg_match.product_name)

        if len(extracted_items) >= 2:
            return extracted_items
        elif len(extracted_items) == 1:
            return extracted_items

    # Fallback to single match
    return [(single_match, single_qty)]

def match_product(text: str, available_products: List[str]) -> ProductMatchResult:
    """
    Multi-level semantic product understanding architecture against restaurant menu items.
    
    Levels:
    LEVEL 1 — Exact Match (Normalized query == Normalized product name) -> Confidence 1.00
    LEVEL 2 — Alias & Conversational Description Match (Deep Knowledge Profiles) -> Confidence 0.94 - 0.98
    LEVEL 3 — Token/Keyword & Compound Discriminator Match -> Confidence 0.90 - 0.97
    LEVEL 4 — Conversational Semantic Matching (Ingredients, Pronoun references, Manglish concepts) -> Confidence 0.88 - 0.95
    LEVEL 5 — Advanced Phonetic & Sound-Alike Fuzzy Similarity (Levenshtein + Consonant Skeleton) -> Confidence 0.70 - 0.95
    """
    cleaned = clean_text(text)
    if not cleaned:
        return ProductMatchResult(normalized_query=cleaned)

    stripped = strip_fillers(cleaned)
    phonetic_cleaned = apply_phonetic_normalization(cleaned)
    phonetic_stripped = apply_phonetic_normalization(stripped)

    # 1. Guard against Vague Taste Queries (e.g. "something spicy", "something sweet", "give me a snack")
    is_purely_vague = False
    for vague in VAGUE_TASTE_INDICATORS:
        if cleaned == vague or stripped == vague:
            is_purely_vague = True
            break
        pattern = r"^(?:i\s+want\s+|give\s+me\s+|can\s+i\s+have\s+|order\s+)?(?:something\s+|anything\s+)?" + re.escape(vague) + r"$"
        if re.search(pattern, cleaned, flags=re.IGNORECASE):
            is_purely_vague = True
            break

    if is_purely_vague:
        vague_candidates = []
        if "sweet" in cleaned:
            vague_candidates = [ProductCandidate(product_name="Pazham Pori", confidence=0.50, match_type="VAGUE_TASTE", matched_phrase="sweet")]
        elif "spicy" in cleaned:
            vague_candidates = [
                ProductCandidate(product_name=p, confidence=0.50, match_type="VAGUE_TASTE", matched_phrase="spicy")
                for p in ["Mulaku Bajji", "Egg Bajji", "Ulli Vada", "Chicken Cutlet", "Paal Kappa & Fish Curry"]
                if p in available_products
            ]
        elif "snack" in cleaned or "something" in cleaned:
            vague_candidates = [
                ProductCandidate(product_name=p, confidence=0.45, match_type="VAGUE_CATEGORY", matched_phrase=cleaned)
                for p in available_products if p not in ["Tea", "Coffee"]
            ]
        return ProductMatchResult(
            product_name=None,
            confidence=0.45,
            match_type="VAGUE_TASTE",
            matched_phrase=cleaned,
            normalized_query=cleaned,
            is_ambiguous=True,
            candidate_products=vague_candidates
        )

    # 2. Check for Ambiguous Category Words (e.g. "vada", "bajji", "drinks", "snacks")
    has_specific_vada = any(k in cleaned or (phonetic_cleaned and k in phonetic_cleaned) for k in ["ulli", "parippu", "paripu", "dal", "medhu", "medu", "uzhunnu", "urad", "sambar", "savala", "onion", "pyaz", "pyaj", "kanda", "chana", "soft", "fluffy", "hole", "round"])
    has_specific_bajji = any(k in cleaned or (phonetic_cleaned and k in phonetic_cleaned) for k in ["mulaku", "chilli", "chili", "mirchi", "molagu", "egg", "mutta", "anda", "green chilli", "boiled egg"])

    cleaned_words = [w for w in cleaned.split() if w not in ["a", "an", "the", "give", "me", "i", "want", "please", "some", "one", "two", "to", "order", "can", "have", "get", "need"]]
    cleaned_core = " ".join(cleaned_words).strip()

    for cat_word, candidate_names in AMBIGUOUS_CATEGORY_WORDS.items():
        is_vada_ambig = (cat_word == "vada" and not has_specific_vada and ("vada" in cleaned_words or cleaned_core == "vada"))
        is_bajji_ambig = (cat_word == "bajji" and not has_specific_bajji and ("bajji" in cleaned_words or cleaned_core == "bajji"))
        is_generic_match = (cleaned == cat_word or stripped == cat_word or cleaned_core == cat_word or (len(cleaned_words) == 1 and cleaned_words[0] == cat_word))

        if is_vada_ambig or is_bajji_ambig or is_generic_match:
            valid_candidates = [
                ProductCandidate(product_name=p, confidence=0.75, match_type="AMBIGUOUS_CATEGORY", matched_phrase=cat_word)
                for p in candidate_names if p in available_products
            ]
            if len(valid_candidates) > 1:
                return ProductMatchResult(
                    product_name=None,
                    confidence=0.75,
                    match_type="AMBIGUOUS_CATEGORY",
                    matched_phrase=cat_word,
                    normalized_query=cleaned,
                    is_ambiguous=True,
                    candidate_products=valid_candidates
                )

    # Candidate scoring map: prod_name -> (highest_confidence, match_type, matched_phrase)
    scores: Dict[str, Tuple[float, str, Optional[str]]] = {p: (0.0, "NONE", None) for p in available_products}

    def update_score(prod_name: str, confidence: float, m_type: str, phrase: Optional[str]):
        if prod_name in scores:
            current_conf, _, _ = scores[prod_name]
            if confidence > current_conf:
                scores[prod_name] = (confidence, m_type, phrase)

    # =========================================================================
    # LEVEL 1 — Exact Match
    # =========================================================================
    for prod_name in available_products:
        p_clean = clean_text(prod_name)
        if p_clean == cleaned or (stripped and p_clean == stripped) or (phonetic_cleaned and p_clean == phonetic_cleaned) or (phonetic_stripped and p_clean == phonetic_stripped):
            update_score(prod_name, 1.00, "EXACT", prod_name)

    # =========================================================================
    # LEVEL 2 — Alias & Conversational Knowledge Base Match
    # =========================================================================
    all_alias_pairs = []
    for prod_name, aliases in PRODUCT_ALIASES.items():
        if prod_name in available_products:
            for alias in aliases:
                all_alias_pairs.append((prod_name, alias))
    all_alias_pairs.sort(key=lambda x: len(x[1]), reverse=True)

    for prod_name, alias in all_alias_pairs:
        alias_clean = clean_text(alias)
        if not alias_clean:
            continue

        # Exact alias match
        if alias_clean in [cleaned, stripped, phonetic_cleaned, phonetic_stripped]:
            update_score(prod_name, 0.98, "ALIAS_EXACT", alias)
            continue

        # Alias phrase in natural sentence
        pattern = r"(?:^|\s)" + re.escape(alias_clean) + r"(?:$|\s)"
        if re.search(pattern, cleaned, flags=re.IGNORECASE) or (stripped and re.search(pattern, stripped, flags=re.IGNORECASE)):
            update_score(prod_name, 0.96, "ALIAS_PHRASE", alias)
            continue

        # Phonetic alias phrase match
        if phonetic_cleaned and (re.search(pattern, phonetic_cleaned, flags=re.IGNORECASE) or (phonetic_stripped and re.search(pattern, phonetic_stripped, flags=re.IGNORECASE))):
            update_score(prod_name, 0.96, "ALIAS_PHONETIC", alias)
            continue

    # =========================================================================
    # LEVEL 3 — Token / Keyword Match (Unambiguous product key tokens)
    # =========================================================================
    query_tokens = set(
        cleaned.split()
        + (stripped.split() if stripped else [])
        + (phonetic_cleaned.split() if phonetic_cleaned else [])
        + (phonetic_stripped.split() if phonetic_stripped else [])
    )
    
    for token in query_tokens:
        if token in UNIQUE_PRODUCT_TOKENS:
            target_prod = UNIQUE_PRODUCT_TOKENS[token]
            if target_prod in available_products:
                update_score(target_prod, 0.93, "TOKEN_KEYWORD", token)

    # Multi-word compound keyword signals
    if ("cutlet" in query_tokens or "katlet" in query_tokens or "kadlet" in query_tokens or "kuttlet" in query_tokens or "cutter" in query_tokens) and "Chicken Cutlet" in available_products:
        update_score("Chicken Cutlet", 0.96, "TOKEN_KEYWORD", "cutlet")
    if ("banana" in query_tokens or "ethakka" in query_tokens or "pazam" in query_tokens or "palam" in query_tokens or "payam" in query_tokens) and "Pazham Pori" in available_products:
        update_score("Pazham Pori", 0.96, "TOKEN_KEYWORD", "banana snack")
    if ("kappa" in query_tokens or "tapioca" in query_tokens or "cassava" in query_tokens) and "Paal Kappa & Fish Curry" in available_products:
        update_score("Paal Kappa & Fish Curry", 0.96, "TOKEN_KEYWORD", "kappa")
    if (("onion" in query_tokens or "ulli" in query_tokens or "pyaz" in query_tokens or "savala" in query_tokens) and ("vada" in query_tokens or "fritter" in query_tokens or "snack" in query_tokens or "one" in query_tokens or len(query_tokens) <= 2)) and "Ulli Vada" in available_products:
        update_score("Ulli Vada", 0.96, "TOKEN_KEYWORD", "onion vada")
    if (("dal" in query_tokens or "parippu" in query_tokens or "paripu" in query_tokens or "lentil" in query_tokens or "chana" in query_tokens) and ("vada" in query_tokens or "fritter" in query_tokens or "snack" in query_tokens or "one" in query_tokens or len(query_tokens) <= 2)) and "Parippu Vada" in available_products:
        update_score("Parippu Vada", 0.96, "TOKEN_KEYWORD", "dal vada")
    if (("medu" in query_tokens or "medhu" in query_tokens or "uzhunnu" in query_tokens or "urad" in query_tokens or "ulundu" in query_tokens) and ("vada" in query_tokens or "one" in query_tokens or len(query_tokens) <= 2)) and "Medhu Vada" in available_products:
        update_score("Medhu Vada", 0.96, "TOKEN_KEYWORD", "medu vada")
    if (("chilli" in query_tokens or "chili" in query_tokens or "mulaku" in query_tokens or "mirchi" in query_tokens or "molagu" in query_tokens) and ("bajji" in query_tokens or "snack" in query_tokens or "one" in query_tokens or len(query_tokens) <= 2)) and "Mulaku Bajji" in available_products:
        update_score("Mulaku Bajji", 0.96, "TOKEN_KEYWORD", "chilli bajji")
    if (("egg" in query_tokens or "mutta" in query_tokens or "anda" in query_tokens) and ("bajji" in query_tokens or "snack" in query_tokens or "one" in query_tokens or len(query_tokens) <= 2)) and "Egg Bajji" in available_products:
        update_score("Egg Bajji", 0.96, "TOKEN_KEYWORD", "egg bajji")
    if ("coffee" in query_tokens or "kaapi" in query_tokens or "kappi" in query_tokens or "copy" in query_tokens) and "Coffee" in available_products:
        update_score("Coffee", 0.96, "TOKEN_KEYWORD", "coffee")
    if ("tea" in query_tokens or "chai" in query_tokens or "chaya" in query_tokens or "chaaya" in query_tokens or "sulaimani" in query_tokens or "kattan" in query_tokens) and "Tea" in available_products:
        update_score("Tea", 0.96, "TOKEN_KEYWORD", "tea")

    # =========================================================================
    # LEVEL 4 — Conversational Semantic Matching (Ingredients, Pronoun references)
    # =========================================================================
    for prod_name, profile in PRODUCT_KNOWLEDGE_BASE.items():
        if prod_name not in available_products:
            continue

        # Check pronoun references (e.g. "the banana one", "that chicken one", "the egg one")
        for ref in profile.pronoun_references:
            if ref in cleaned or ref in stripped or ref in phonetic_cleaned:
                update_score(prod_name, 0.95, "CONVERSATIONAL_SEMANTIC", ref)
                break

        # Check conversational descriptions (e.g. "something made from banana", "that round soft vada")
        for desc in profile.conversational_descriptions:
            if desc in cleaned or desc in stripped or desc in phonetic_cleaned:
                update_score(prod_name, 0.94, "CONVERSATIONAL_SEMANTIC", desc)
                break

        # Check ingredient mentions in query (e.g. "something with banana" -> Pazham Pori)
        for ing in profile.primary_ingredients:
            if len(ing) >= 4 and re.search(r"\b" + re.escape(ing) + r"\b", cleaned, flags=re.IGNORECASE):
                update_score(prod_name, 0.91, "INGREDIENT_SEMANTIC", ing)
                break

    # =========================================================================
    # LEVEL 5 — Sliding-Window N-Gram, Phonetic Sound-Alike & Fuzzy Matching
    # =========================================================================
    EXCLUDED_FUZZY_WORDS = {
        "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
        "oru", "randu", "moonnu", "naalu", "anchu", "aaru", "to", "too", "for", "tree", "ate", "won",
        "no", "not", "yes", "sure", "want", "have", "give", "please", "can", "order", "some", "just", "only",
        "large", "medium", "small", "plate", "plates", "cup", "cups", "piece", "pieces", "nos", "of", "the", "a", "an",
        "and", "with", "would", "like", "need", "get", "take", "make", "put", "add", "also", "done", "all",
        "something", "anything", "nothing", "everything", "someone", "anyone", "item", "items", "food", "dish", "dishes",
        "change", "modify", "edit", "cancel", "reset", "stop", "start", "back", "next", "checkout", "finish",
        "coming", "tomorrow", "today", "yesterday", "movie", "news", "parliament", "weather", "about", "tell", "show",
        "watch", "watched", "did", "you", "are", "from", "this", "that", "these", "those", "what", "which", "when", "where",
        "how", "much", "many", "good", "more", "now", "here", "there", "then", "very", "much"
    }

    query_candidates = [cleaned]
    if stripped and stripped != cleaned:
        query_candidates.append(stripped)
    if phonetic_cleaned and phonetic_cleaned not in query_candidates:
        query_candidates.append(phonetic_cleaned)
    if phonetic_stripped and phonetic_stripped not in query_candidates:
        query_candidates.append(phonetic_stripped)

    # Pre-extract query consonant skeletons
    q_skeletons = [consonant_skeleton(qc) for qc in query_candidates if len(consonant_skeleton(qc)) >= 3]

    for q in query_candidates:
        q_words = q.split()
        sub_phrases = [q]
        # Generate 1-gram, 2-gram, 3-gram sub-phrases
        for n in range(1, min(4, len(q_words) + 1)):
            for i in range(len(q_words) - n + 1):
                sub = " ".join(q_words[i : i + n])
                if sub not in sub_phrases:
                    sub_phrases.append(sub)

        for prod_name, aliases in PRODUCT_ALIASES.items():
            if prod_name not in available_products:
                continue
            candidates_list = [prod_name.lower()] + aliases
            for phrase in sub_phrases:
                p_clean = clean_text(phrase)
                if not p_clean or p_clean in EXCLUDED_FUZZY_WORDS:
                    continue

                p_skel = consonant_skeleton(p_clean)

                for candidate in candidates_list:
                    c_clean = clean_text(candidate)
                    if not c_clean or c_clean in EXCLUDED_FUZZY_WORDS:
                        continue

                    # Exact sub-phrase match
                    if p_clean == c_clean:
                        update_score(prod_name, 0.96, "ALIAS_EXACT", candidate)
                        continue

                    # Sequence Matcher
                    ratio = difflib.SequenceMatcher(None, p_clean, c_clean).ratio()
                    if ratio >= 0.82:
                        scaled_conf = round(min(0.96, max(0.88, ratio * 0.98)), 2)
                        update_score(prod_name, scaled_conf, "PHONETIC_FUZZY", candidate)
                    elif ratio >= 0.68 and len(p_clean) >= 4:
                        scaled_conf = round(min(0.90, max(0.72, ratio * 0.92)), 2)
                        update_score(prod_name, scaled_conf, "PHONETIC_FUZZY", candidate)
                    elif ratio >= 0.58 and len(p_clean) >= 6:
                        scaled_conf = round(min(0.82, max(0.62, ratio * 0.88)), 2)
                        update_score(prod_name, scaled_conf, "PHONETIC_FUZZY", candidate)

                    # Consonant Skeleton Match
                    if len(p_skel) >= 3:
                        c_skel = consonant_skeleton(c_clean)
                        if p_skel == c_skel and len(p_skel) >= 3:
                            update_score(prod_name, 0.92, "PHONETIC_SKELETON", candidate)
                        elif len(c_skel) >= 3:
                            skel_ratio = difflib.SequenceMatcher(None, p_skel, c_skel).ratio()
                            if skel_ratio >= 0.80 and len(p_skel) >= 4:
                                update_score(prod_name, 0.88, "PHONETIC_SKELETON", candidate)

    # Rank all candidate products by confidence score descending
    ranked_candidates = [
        ProductCandidate(product_name=p, confidence=conf, match_type=m_type, matched_phrase=phrase)
        for p, (conf, m_type, phrase) in scores.items()
        if conf > 0.0
    ]
    ranked_candidates.sort(key=lambda c: c.confidence, reverse=True)

    # =========================================================================
    # Disambiguation & Safety Verification
    # =========================================================================
    if not ranked_candidates or ranked_candidates[0].confidence < settings.CONFIDENCE_THRESHOLD_MEDIUM:
        return ProductMatchResult(
            product_name=None,
            confidence=ranked_candidates[0].confidence if ranked_candidates else 0.0,
            match_type="NONE",
            normalized_query=cleaned,
            is_ambiguous=False,
            candidate_products=ranked_candidates
        )

    top_candidate = ranked_candidates[0]

    # Check for close score ambiguity between top 2 candidates
    if len(ranked_candidates) >= 2:
        second_candidate = ranked_candidates[1]
        score_gap = top_candidate.confidence - second_candidate.confidence
        # Only treat as ambiguous if gap is razor-thin (< 0.05) and neither candidate is high-confidence
        if score_gap < 0.05 and top_candidate.confidence < 0.90 and second_candidate.confidence >= 0.65:
            return ProductMatchResult(
                product_name=None,
                confidence=top_candidate.confidence,
                match_type="AMBIGUOUS",
                matched_phrase=top_candidate.matched_phrase,
                normalized_query=cleaned,
                is_ambiguous=True,
                candidate_products=[top_candidate, second_candidate]
            )

    return ProductMatchResult(
        product_name=top_candidate.product_name,
        confidence=top_candidate.confidence,
        match_type=top_candidate.match_type,
        matched_phrase=top_candidate.matched_phrase,
        normalized_query=cleaned,
        is_ambiguous=False,
        candidate_products=ranked_candidates
    )

def extract_product_and_quantity(text: str, available_products: List[str]) -> Tuple[ProductMatchResult, Optional[int]]:
    """
    Extracts both product match (with confidence & candidate list) and quantity from a customer utterance.
    Example: 'I want 2 pazham pori please' -> (Pazham Pori [0.96], 2)
    'Two cups of tea' -> (Tea [0.96], 2)
    'Give me a chicken cutlet' -> (Chicken Cutlet [0.96], 1)
    """
    match_result = match_product(text, available_products)
    quantity = extract_quantity(text)
    return match_result, quantity
