"""
Structured Restaurant Product Knowledge Profiles for Vainneram Kiosk.
Provides deep semantic metadata, ingredients, conversational descriptors,
Malayalam/Manglish variations, and STT error patterns for all 10 menu items.
"""

from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field

class ProductKnowledgeProfile(BaseModel):
    id: int
    name: str
    category: str
    price: float
    unit: str
    
    # Core semantic concepts
    primary_ingredients: List[str] = Field(default_factory=list)
    secondary_ingredients: List[str] = Field(default_factory=list)
    preparation_types: List[str] = Field(default_factory=list)
    taste_profiles: List[str] = Field(default_factory=list)
    
    # Matching phrases and aliases
    exact_aliases: List[str] = Field(default_factory=list)
    conversational_descriptions: List[str] = Field(default_factory=list)
    pronoun_references: List[str] = Field(default_factory=list)
    ingredient_references: List[str] = Field(default_factory=list)
    
    # Language variations
    malayalam_terms: List[str] = Field(default_factory=list)
    manglish_terms: List[str] = Field(default_factory=list)
    english_terms: List[str] = Field(default_factory=list)
    
    # Speech-to-text error signatures
    stt_variations: List[str] = Field(default_factory=list)
    phonetic_tokens: List[str] = Field(default_factory=list)
    
    # Discriminator keywords (strongest positive indicators)
    strong_discriminators: List[str] = Field(default_factory=list)

    # Paired / Complementary items (authentic Kerala pairings)
    paired_products: List[str] = Field(default_factory=list)


# 10 Official Products Knowledge Repository
PRODUCT_KNOWLEDGE_BASE: Dict[str, ProductKnowledgeProfile] = {
    "Pazham Pori": ProductKnowledgeProfile(
        id=1,
        name="Pazham Pori",
        category="Snacks",
        price=10.0,
        unit="piece",
        primary_ingredients=["banana", "plantain", "ethakka", "ethakkaya", "nendran", "nendrankaya", "ripe banana"],
        secondary_ingredients=["maida", "flour", "sugar", "turmeric", "oil"],
        preparation_types=["fritter", "batter fried", "deep fried", "fried snack", "sweet snack", "evening snack"],
        taste_profiles=["sweet", "crispy outside soft inside", "warm sweet snack"],
        exact_aliases=[
            "pazham pori", "pazhampori", "ethakka appam", "ethakkappam", "banana fritter", "banana fritters",
            "kerala banana fritter", "kerala banana fritters", "crispy banana fritters", "sweet banana fry",
            "plantain fritter", "plantain fritters", "plantain fry", "ethakkaya appam", "banana bajji", "banana baji",
            "banana fry", "banana fries", "banana fruit", "banana appam", "banana snack", "sweet banana"
        ],
        conversational_descriptions=[
            "something made from banana", "something made of banana", "something with banana",
            "that banana snack", "the banana snack", "the banana one", "the banana item",
            "fried banana snack", "fried banana pieces", "fried banana piece", "fried banana",
            "banana based snack", "banana sweet snack", "sweet snack made with banana",
            "one of those banana fritters", "the yellow sweet snack", "kerala style banana snack",
            "sweet plantain snack", "fried plantain snack", "banana one"
        ],
        pronoun_references=[
            "the banana one", "the banana one please", "that banana one", "banana one",
            "give me the banana one", "i want the banana one", "take the banana one"
        ],
        ingredient_references=[
            "banana", "plantain", "ethakka", "ethakkaya", "nendran", "ripe plantain"
        ],
        malayalam_terms=[
            "പഴംപൊരി", "പഴം പൊരി", "ഏത്തക്കാപ്പം", "ഏത്തക്ക അപ്പം", "പഴം", "നേന്ത്രപ്പഴം പൊരി"
        ],
        manglish_terms=[
            "pazham pori venam", "pazham pori tharuvo", "pazhampori undo", "ethakka appam venam",
            "enikku pazham pori venam", "oru pazham pori", "randu pazham pori", "pazham fry",
            "pazam pori", "palam pori", "payam pori", "pazham poli", "ethakka fry"
        ],
        english_terms=[
            "banana fritter", "banana fritters", "fried banana", "plantain fritter", "banana snack", "banana fry"
        ],
        stt_variations=[
            "pazham puri", "pazhampuri", "pazham poli", "pazhampoli", "pazham poori",
            "pazham porri", "pazham poree", "pazham bori", "pazhambori", "palam pori",
            "palampori", "pazam pori", "palam poli", "payam pori", "payampori",
            "banana friter", "banana fritter", "banana fry", "banana fries", "banana fruit",
            "passion fruit", "possum body", "pass on body", "person body", "passion poly",
            "passion pori", "pazam body", "palam body", "palambori", "pazambori",
            "pazam poli", "palam poli", "payam poli", "pazham boree"
        ],
        phonetic_tokens=["pazham", "pazhampori", "pazam", "palam", "payam", "ethakka", "plantain", "nendran", "banana"],
        strong_discriminators=["pazham", "pazam", "palam", "payam", "ethakka", "plantain", "banana", "nendran", "പഴംപൊരി"],
        paired_products=["Tea", "Coffee", "Chicken Cutlet"]
    ),

    "Ulli Vada": ProductKnowledgeProfile(
        id=2,
        name="Ulli Vada",
        category="Snacks",
        price=10.0,
        unit="piece",
        primary_ingredients=["onion", "shallots", "ulli", "savala", "pyaz", "kanda", "red onion"],
        secondary_ingredients=["besan", "gram flour", "curry leaves", "green chilli", "ginger", "fennel"],
        preparation_types=["vada", "fritter", "crispy snack", "deep fried", "spicy snack", "tea snack"],
        taste_profiles=["spicy and savory", "crunchy", "onion flavored"],
        exact_aliases=[
            "ulli vada", "ullivada", "onion vada", "onion vadas", "onion wada", "onion wadas",
            "onion fritter", "onion fritters", "kerala onion vada", "crispy onion vada",
            "onion pakoda", "onion pakora", "pyaz vada", "pyaj vada", "kanda vada", "kanda bhaji",
            "onion fry", "onion snack", "savala vada", "savala wada"
        ],
        conversational_descriptions=[
            "something made with onion", "something made from onion", "that onion snack", "the onion snack",
            "the onion one", "the onion item", "fried onion snack", "fried onion fritter",
            "crispy onion snack", "crunchy onion snack", "onion based snack", "onion fritters",
            "onion snack with tea", "spicy onion vada", "kerala onion snack", "the onion one please"
        ],
        pronoun_references=[
            "the onion one", "that onion one", "onion one", "the onion one please",
            "give me the onion one", "i want the onion one", "take the onion one"
        ],
        ingredient_references=[
            "onion", "shallot", "shallots", "ulli", "savala", "pyaz", "kanda"
        ],
        malayalam_terms=[
            "ഉള്ളിവട", "ഉള്ളി വട", "ഉള്ളി", "സവാള വട"
        ],
        manglish_terms=[
            "ulli vada venam", "ullivada tharuvo", "ulli vada undo", "enikku ulli vada venam",
            "oru ulli vada", "randu ulli vada", "savala vada", "uli vada"
        ],
        english_terms=[
            "onion vada", "onion fritter", "onion snack", "fried onion", "onion fry"
        ],
        stt_variations=[
            "uli vada", "ulivada", "oolli vada", "oolivada", "ulli wada", "ulliwada",
            "oli vada", "olivada", "palli vada", "pallivada", "pallivida", "onion wada", "oniyan vada",
            "only vada", "holy vada", "early vada", "poly vada", "pyaz vada", "pyaj vada"
        ],
        phonetic_tokens=["ulli", "ullivada", "uli", "onion", "shallot", "pyaz", "savala"],
        strong_discriminators=["ulli", "ullivada", "uli", "onion", "shallots", "pyaz", "kanda", "savala", "ഉള്ളിവട"],
        paired_products=["Tea", "Coffee", "Parippu Vada"]
    ),

    "Parippu Vada": ProductKnowledgeProfile(
        id=3,
        name="Parippu Vada",
        category="Snacks",
        price=10.0,
        unit="piece",
        primary_ingredients=["chana dal", "toor dal", "lentil", "lentils", "parippu", "split peas", "gram dal"],
        secondary_ingredients=["shallots", "ginger", "curry leaves", "dry red chilli", "asafoetida"],
        preparation_types=["dal vada", "lentil fritter", "crunchy vada", "deep fried", "traditional tea snack"],
        taste_profiles=["crunchy", "nutty", "savory", "hard crisp texture"],
        exact_aliases=[
            "parippu vada", "parippuvada", "dal vada", "dal vadas", "dal wada", "dal wadas",
            "lentil vada", "lentil vadas", "lentil fritter", "lentil fritters", "chana dal vada",
            "kerala dal vada", "crispy parippu vada", "paripu vada", "paripp vada", "daal vada",
            "chana vada", "chana dal snack", "dal fritter", "dal fritters"
        ],
        conversational_descriptions=[
            "something made with dal", "something made from dal", "something made of lentils",
            "that lentil snack", "the lentil snack", "the dal snack", "the dal one", "the lentil one",
            "crunchy dal vada", "crunchy lentil fritter", "lentil based snack", "dal based snack",
            "hard crunchy vada", "traditional dal vada", "chana dal snack", "crunchy tea snack made with dal"
        ],
        pronoun_references=[
            "the dal one", "the lentil one", "that dal one", "that lentil one", "dal one", "lentil one",
            "give me the dal one", "i want the lentil one", "the crunchy dal one"
        ],
        ingredient_references=[
            "dal", "lentil", "lentils", "chana dal", "toor dal", "parippu", "paripu", "gram dal"
        ],
        malayalam_terms=[
            "പരിപ്പുവട", "പരിപ്പ് വട", "പരിപ്പ്", "കടലപ്പരിപ്പ് വട"
        ],
        manglish_terms=[
            "parippu vada venam", "parippuvada tharuvo", "parippu vada undo", "enikku parippu vada venam",
            "oru parippu vada", "randu parippu vada", "paripu vada"
        ],
        english_terms=[
            "dal vada", "lentil vada", "lentil fritter", "chana dal fritter", "lentil snack"
        ],
        stt_variations=[
            "paripu vada", "paripuvada", "parippu wada", "parippuwada", "dal wada", "daal vada",
            "dhal vada", "parip vada", "paripuvad", "parippada", "chana vada", "chana dal snack",
            "perry vada", "peripovada", "chana dal vada", "parip vada"
        ],
        phonetic_tokens=["parippu", "paripu", "dal", "daal", "dhal", "lentil", "chana"],
        strong_discriminators=["parippu", "paripu", "dal", "daal", "dhal", "lentil", "lentils", "chana", "പരിപ്പുവട"],
        paired_products=["Tea", "Coffee", "Medhu Vada"]
    ),

    "Medhu Vada": ProductKnowledgeProfile(
        id=4,
        name="Medhu Vada",
        category="Snacks",
        price=10.0,
        unit="piece",
        primary_ingredients=["urad dal", "black gram", "uzhunnu", "uzhunnu parippu", "white lentil"],
        secondary_ingredients=["peppercorns", "ginger", "curry leaves", "green chilli", "asafoetida"],
        preparation_types=["donut vada", "round soft vada", "fluffy vada", "sambar vada", "deep fried"],
        taste_profiles=["crispy outside fluffy inside", "savory", "mildly spiced"],
        exact_aliases=[
            "medhu vada", "medhuvada", "medu vada", "meduvada", "uzhunnu vada", "uzhunnuvada",
            "uzhunnu wada", "uzhunnuwada", "urad dal vada", "urad vada", "sambar vada",
            "crispy medu vada", "south indian medu vada", "ulundu vadai", "vada sambar",
            "donut vada", "soft vada", "fluffy vada"
        ],
        conversational_descriptions=[
            "that round soft vada", "the soft vada", "the fluffy vada", "the round vada with hole",
            "donut shaped vada", "vada with the hole", "something made with urad dal", "something with uzhunnu",
            "the white dal vada", "the soft white vada", "soft round vada", "uzhunnu based snack",
            "the medu one", "the uzhunnu one", "fluffy savory donut", "the soft vada please"
        ],
        pronoun_references=[
            "the soft one", "the medu one", "the uzhunnu one", "that soft vada", "that round vada",
            "give me the soft vada", "i want the uzhunnu one", "the round one with hole"
        ],
        ingredient_references=[
            "uzhunnu", "urad", "urad dal", "black gram", "white gram", "ulundu"
        ],
        malayalam_terms=[
            "ഉഴുന്നുവട", "ഉഴുന്ന് വട", "ഉഴുന്നു വട", "മേദു വട", "മേദുവട", "മേടു വട", "മേടുവട",
            "മെദു വട", "മെദുവട", "മെദ് വട", "മെദ്വട", "മെധു വട", "ഉഴുന്ന്", "ഉഴുന്ന്വട", "സാമ്പാർ വട"
        ],
        manglish_terms=[
            "uzhunnu vada venam", "uzhunnuvada tharuvo", "uzhunnu vada undo", "enikku uzhunnu vada venam",
            "oru uzhunnu vada", "randu uzhunnu vada", "medu vada venam", "medhu vada venam", "medhuvada venam",
            "oru medhu vada", "moonnu medhu vada", "moonu uzhunnu vada", "uzhunnu vada", "uzhunnuvada", "uzhunnu"
        ],
        english_terms=[
            "medhu vada", "medu vada", "medhuvada", "meduvada", "uzhunnu vada", "uzhunnuvada", "urad dal fritter", "fluffy lentil donut", "savory donut"
        ],
        stt_variations=[
            "medu vada", "meduvada", "medhu wada", "medu wada", "uzhunnu wada", "uzhunn vada",
            "uzhunnuvada", "ujunnu vada", "usunnu vada", "urdu vada", "urad vada", "ulundu vada",
            "mehu vada", "med vada", "madhu vada", "made vada", "donut vada", "soft vada", "medu wada"
        ],
        phonetic_tokens=["uzhunnu", "medhu", "medu", "urad", "ulundu", "uzhunn"],
        strong_discriminators=["uzhunnu", "medhu", "medu", "urad", "ulundu", "ഉഴുന്നുവട", "മേദു", "മേടു", "മെദു"],
        paired_products=["Tea", "Coffee", "Ulli Vada"]
    ),

    "Mulaku Bajji": ProductKnowledgeProfile(
        id=5,
        name="Mulaku Bajji",
        category="Snacks",
        price=10.0,
        unit="piece",
        primary_ingredients=["chilli", "green chilli", "banana pepper", "mulaku", "mirchi", "molagu", "bajji chilli"],
        secondary_ingredients=["besan", "gram flour", "hing", "ajwain", "salt", "chilli powder"],
        preparation_types=["bajji", "chilli fritter", "batter fried chilli", "deep fried spicy snack"],
        taste_profiles=["spicy", "juicy green chilli", "crispy batter"],
        exact_aliases=[
            "mulaku bajji", "mulakubajji", "mulak bajji", "mulaku baji", "mulakubaji", "chilli bajji", "chilli baji",
            "chilli fritter", "chilli fritters", "green chilli bajji", "green chilli fritter",
            "mirchi bajji", "mirchi baji", "mirchi pakoda", "molagu bajji", "milaku bajji",
            "chilly bajji", "chili bajji", "chilli snack", "green pepper bajji"
        ],
        conversational_descriptions=[
            "something made with chilli", "something made from green chilli", "that chilli snack",
            "the chilli snack", "the chilli one", "the spicy chilli one", "fried chilli", "fried green chilli",
            "green chilli snack", "batter fried chilli", "spicy chilli bajji", "fried pepper snack",
            "the green chilli one", "that spicy green snack", "the chilli one please"
        ],
        pronoun_references=[
            "the chilli one", "that chilli one", "the spicy chilli one", "chilli one", "mirchi one",
            "give me the chilli one", "i want the green chilli one"
        ],
        ingredient_references=[
            "chilli", "green chilli", "mulaku", "mirchi", "molagu", "pepper", "chili", "chilly"
        ],
        malayalam_terms=[
            "മുളക് ബജ്ജി", "മുളക്ബജ്ജി", "മുളക്", "മുളകു ബജ്ജി", "മുളകുബജ്ജി", "പച്ചമുളക് ബജ്ജി"
        ],
        manglish_terms=[
            "mulaku bajji venam", "mulakubajji tharuvo", "mulaku bajji undo", "enikku mulaku bajji venam",
            "oru mulaku bajji", "randu mulaku bajji", "chilli bajji venam", "mulak bajji"
        ],
        english_terms=[
            "chilli bajji", "chilli fritter", "fried green chilli", "green pepper fritter"
        ],
        stt_variations=[
            "mulaku baji", "mulakubaji", "mulagu bajji", "molagu bajji", "milaku bajji",
            "molaku baji", "milaku baji", "chili baji", "chilly baji", "mirchi baji",
            "mirchi bhaji", "chilli bhaji", "chilli buggi", "chilli buddy", "chilli body",
            "chilly buddy", "green chilli", "mulak bajji"
        ],
        phonetic_tokens=["mulaku", "mulak", "mirchi", "molagu", "milaku", "chilli", "chili", "chilly"],
        strong_discriminators=["mulaku", "mulak", "mirchi", "molagu", "milaku", "chilli", "chili", "chilly", "മുളക്"],
        paired_products=["Tea", "Coffee", "Egg Bajji"]
    ),

    "Egg Bajji": ProductKnowledgeProfile(
        id=6,
        name="Egg Bajji",
        category="Snacks",
        price=15.0,
        unit="piece",
        primary_ingredients=["egg", "boiled egg", "mutta", "anda", "half egg", "whole egg"],
        secondary_ingredients=["besan", "gram flour", "salt", "chilli powder", "pepper"],
        preparation_types=["bajji", "egg fritter", "batter fried egg", "deep fried egg snack"],
        taste_profiles=["savory", "soft boiled egg inside crispy batter"],
        exact_aliases=[
            "egg bajji", "eggbajji", "egg bhajji", "eggbhajji", "egg baji", "eggbaji", "egg bhaji", "eggbhaji",
            "mutta bajji", "muttabajji", "mutta bhajji", "muttabhajji", "mutta baji", "muttabaji", "mutta bhaji", "muttabhaji",
            "egg fritter", "egg fritters", "boiled egg bajji", "anda bajji", "anda baji", "anda bhaji",
            "mutta snack", "egg snack", "fried egg snack", "egg pakoda", "egg pakora", "boiled egg snack"
        ],
        conversational_descriptions=[
            "something made with egg", "something made from egg", "that egg snack", "the egg snack",
            "the egg one", "the egg item", "fried egg snack", "boiled egg fritter", "egg based snack",
            "batter fried boiled egg", "kerala egg snack", "the egg bajji please", "egg one"
        ],
        pronoun_references=[
            "the egg one", "that egg one", "egg one", "the egg one please",
            "give me the egg one", "i want the egg one", "the mutta one"
        ],
        ingredient_references=[
            "egg", "eggs", "mutta", "anda", "boiled egg"
        ],
        malayalam_terms=[
            "മുട്ട ബജ്ജി", "മുട്ടബജ്ജി", "മുട്ട", "മുട്ട ബജി", "മുട്ടബജി", "മുട്ട ഭജി", "മുട്ടഭജി", "മുട്ട ബാജി"
        ],
        manglish_terms=[
            "mutta bajji venam", "muttabajji tharuvo", "mutta bajji undo", "enikku mutta bajji venam",
            "oru mutta bajji", "randu mutta bajji", "moonnu mutta bajji", "naalu mutta bajji",
            "egg bajji venam", "mutta baji", "mutta bhajji", "mutta bhaji", "enikk 3 mutta bajji venam"
        ],
        english_terms=[
            "egg bajji", "egg bhajji", "egg baji", "egg bhaji", "egg fritter", "fried egg snack", "boiled egg fritter"
        ],
        stt_variations=[
            "mutta baji", "muttabaji", "mutta bhaji", "muttabhaji", "mutta bhajji", "muttabhajji",
            "egg baji", "egg bhaji", "egg bhajji", "eggbhajji", "eggbaji", "eggbhaji",
            "eg bajji", "eg baji", "muta bajji", "anda baji", "anda bhaji", "anda bajji",
            "egg badji", "egg buggi", "egg buddy", "egg body", "egg pakoda"
        ],
        phonetic_tokens=["mutta", "egg", "anda", "eggbajji", "muttabajji", "bhajji", "bhaji"],
        strong_discriminators=["mutta", "egg", "anda", "boiled egg", "മുട്ട"],
        paired_products=["Tea", "Coffee", "Mulaku Bajji"]
    ),

    "Chicken Cutlet": ProductKnowledgeProfile(
        id=7,
        name="Chicken Cutlet",
        category="Snacks",
        price=25.0,
        unit="piece",
        primary_ingredients=["chicken", "minced chicken", "poultry", "meat", "shredded chicken"],
        secondary_ingredients=["potato", "mashed potato", "onion", "ginger", "garlic", "breadcrumbs", "egg wash"],
        preparation_types=["cutlet", "patty", "crumb fried", "crispy non veg snack", "evening snack"],
        taste_profiles=["savory", "spiced minced chicken", "crunchy breadcrumb crust"],
        exact_aliases=[
            "chicken cutlet", "chickencutlet", "chicken cutlets", "kerala chicken cutlet",
            "crispy chicken cutlet", "chicken patty", "chicken snack", "chicken patties",
            "chicken croquette", "chicken croquettes", "non veg cutlet", "chicken kadlet",
            "chicken katlet", "cutlet", "cutlets", "katlet", "kadlet", "kuttlet"
        ],
        conversational_descriptions=[
            "something with chicken", "something made from chicken", "that chicken snack", "the chicken snack",
            "the chicken one", "the non veg snack", "the meat snack", "crumb fried chicken snack",
            "crispy chicken patty", "chicken based snack", "spicy minced chicken snack", "the chicken one please",
            "i want the chicken snack", "give me the chicken one"
        ],
        pronoun_references=[
            "the chicken one", "that chicken one", "the meat one", "chicken one", "the non veg one",
            "give me the chicken one", "i want the chicken one", "the chicken patty"
        ],
        ingredient_references=[
            "chicken", "poultry", "meat", "minced chicken"
        ],
        malayalam_terms=[
            "ചിക്കൻ കട്ട്‌ലറ്റ്", "ചിക്കൻ കട്ട്ലറ്റ്", "ചിക്കൻ", "കോഴിയിറച്ചി കട്ട്‌ലറ്റ്"
        ],
        manglish_terms=[
            "chicken cutlet venam", "chickencutlet tharuvo", "chicken cutlet undo", "enikku chicken cutlet venam",
            "oru chicken cutlet", "randu chicken cutlet", "chicken snack venam", "cutlet venam"
        ],
        english_terms=[
            "chicken cutlet", "chicken patty", "chicken snack", "crispy chicken cutlet", "cutlet"
        ],
        stt_variations=[
            "chicken cutter", "chicken kadlet", "chicken katlet", "chicken kuttlet",
            "chikan cutlet", "chiken cutlet", "chikkan cutlet", "chicken cutlat", "chicken cudlet",
            "cutlet", "cutlets", "katlet", "kadlet", "kuttlet", "cutter", "chicken gotlet",
            "chicken outlet", "chicken cockpit", "chicken courtlet", "chicken catlet", "chicken godlet"
        ],
        phonetic_tokens=["chicken", "cutlet", "cutlets", "katlet", "kadlet", "cutter", "patty"],
        strong_discriminators=["chicken", "chickencutlet", "cutlet", "cutlets", "patty", "kadlet", "katlet", "ചിക്കൻ"],
        paired_products=["Tea", "Coffee", "Pazham Pori"]
    ),

    "Tea": ProductKnowledgeProfile(
        id=8,
        name="Tea",
        category="Beverages",
        price=10.0,
        unit="cup",
        primary_ingredients=["tea leaves", "dust tea", "chaaya", "chai", "tea powder", "black tea", "milk tea"],
        secondary_ingredients=["milk", "sugar", "cardamom", "ginger", "water"],
        preparation_types=["hot beverage", "kerala tea", "naadan chaaya", "hot drink", "brewed drink"],
        taste_profiles=["hot", "sweet", "milky", "refreshing", "cardamom spiced"],
        exact_aliases=[
            "tea", "teas", "chai", "chaaya", "chaya", "kerala tea", "hot tea", "milk tea",
            "naadan chaaya", "dhabha tea", "black tea", "sulaimani", "kadum chaaya", "ginger tea",
            "kattan", "kattan chaya", "kadum chaya", "cup of tea"
        ],
        conversational_descriptions=[
            "a cup of tea", "two cups of tea", "hot cup of tea", "something hot to drink",
            "hot tea to drink", "cup of chai", "hot chai", "kerala style milk tea", "cup of chaaya",
            "warm tea", "strong tea", "strong chai", "tea to drink"
        ],
        pronoun_references=[
            "the tea", "the chai", "the tea please", "give me tea", "i want tea"
        ],
        ingredient_references=[
            "tea", "tea leaves", "chaaya", "chai", "tea dust", "sulaimani"
        ],
        malayalam_terms=[
            "ചായ", "ഒരു ചായ", "രണ്ട് ചായ", "സുലൈമാനി", "കട്ടൻ ചായ"
        ],
        manglish_terms=[
            "tea venam", "chaaya venam", "chaya tharuvo", "chaaya undo", "enikku tea venam",
            "enikku chai venam", "oru tea", "randu tea", "oru chaaya", "randu chaaya"
        ],
        english_terms=[
            "tea", "hot tea", "cup of tea", "chai", "milk tea"
        ],
        stt_variations=[
            "chai", "chaya", "chaaya", "chaye", "chaiya", "tia", "teaa", "sulaimani",
            "kattan", "kattan chaya", "tee", "dee", "two d", "two t", "todi", "toti"
        ],
        phonetic_tokens=["tea", "chai", "chaya", "chaaya", "sulaimani", "kattan"],
        strong_discriminators=["tea", "teas", "chai", "chaya", "chaaya", "sulaimani", "kattan", "ചായ"],
        paired_products=["Pazham Pori", "Ulli Vada", "Parippu Vada", "Chicken Cutlet", "Egg Bajji", "Medhu Vada"]
    ),

    "Coffee": ProductKnowledgeProfile(
        id=9,
        name="Coffee",
        category="Beverages",
        price=10.0,
        unit="cup",
        primary_ingredients=["coffee beans", "coffee powder", "filter coffee", "kaapi", "kaappi", "kappi", "kappii", "kaaphi", "kaafi", "instant coffee"],
        secondary_ingredients=["milk", "sugar", "chicory", "water"],
        preparation_types=["hot beverage", "filter coffee", "naadan kaapi", "brewed coffee", "hot drink"],
        taste_profiles=["rich", "aromatic", "sweet", "milky", "energizing"],
        exact_aliases=[
            "coffee", "coffees", "cofee", "coffie", "koffee", "coffi", "kaapi", "kaappi", "kappi", "kappii", "kaapii", "kaapie", "kaaphi", "kaafi", "filter coffee", "filter kappi", "hot coffee", "kerala coffee",
            "naadan kaapi", "black coffee", "chukku kaapi", "chukku kaappi", "milk coffee", "nescafe", "cappuccino",
            "copy", "copies", "cup of coffee"
        ],
        conversational_descriptions=[
            "a cup of coffee", "two cups of coffee", "hot cup of coffee", "hot coffee to drink",
            "cup of kaapi", "cup of kaappi", "south indian filter coffee", "strong coffee", "warm coffee",
            "freshly brewed coffee", "coffee to drink", "the coffee one"
        ],
        pronoun_references=[
            "the coffee", "the kaapi", "the kaappi", "the coffee please", "give me coffee", "i want coffee"
        ],
        ingredient_references=[
            "coffee", "kaapi", "kaappi", "kappi", "kappii", "kaapii", "kaaphi", "kaafi", "cofee", "coffie", "coffee powder", "filter coffee", "espresso"
        ],
        malayalam_terms=[
            "കാപ്പി", "ഒരു കാപ്പി", "രണ്ട് കാപ്പി", "ഫിൽട്ടർ കാപ്പി", "ചുക്ക് കാപ്പി", "കാപ്പി വേണം", "കാപ്പി തരൂ"
        ],
        manglish_terms=[
            "coffee venam", "kaapi venam", "kaappi venam", "coffee tharuvo", "kaapi undo", "kaappi undo", "enikku coffee venam",
            "enikku kaapi venam", "enikku kaappi venam", "oru coffee", "randu coffee", "moonnu coffee", "oru kaapi", "oru kaappi"
        ],
        english_terms=[
            "coffee", "hot coffee", "cup of coffee", "filter coffee"
        ],
        stt_variations=[
            "kaappi", "kaapi", "kappi", "kappii", "kaapii", "kaapie", "kaaphi", "kaafi", "kaffee", "coffe", "cofee", "coffie", "koffee", "coffi", "cofi", "cappuccino", "kopi",
            "copy", "copies", "coppy", "cuppy", "coughing"
        ],
        phonetic_tokens=["coffee", "kaappi", "kaapi", "kappi", "kappii", "kaapii", "kaaphi", "kaafi", "kaffee", "cofee", "copy"],
        strong_discriminators=["coffee", "coffees", "kaappi", "kaapi", "kappi", "kappii", "kaaphi", "kaafi", "cofee", "filter coffee", "copy", "കാപ്പി"],
        paired_products=["Medhu Vada", "Parippu Vada", "Pazham Pori", "Ulli Vada", "Chicken Cutlet"]
    ),

    "Paal Kappa & Fish Curry": ProductKnowledgeProfile(
        id=10,
        name="Paal Kappa & Fish Curry",
        category="Meals",
        price=100.0,
        unit="plate",
        primary_ingredients=["tapioca", "kappa", "cassava", "fish", "meen", "fish curry", "coconut milk"],
        secondary_ingredients=["kudampuli", "kokum", "curry leaves", "red chilli", "shallots", "mustard seeds"],
        preparation_types=["kerala meal", "traditional combo", "tapioca and spicy fish curry", "steamed tapioca in coconut milk"],
        taste_profiles=["spicy tangy fish curry with creamy mild tapioca", "hearty savory meal"],
        exact_aliases=[
            "paal kappa & fish curry", "paal kappa and fish curry", "paal kappa with fish curry",
            "paal kappa fish curry", "paal kappayum meen curry", "paal kappayum meen curryyum",
            "paal kappa meen curry", "paal kappayum fish curry", "paal kappayum fish curryum",
            "pal kappa fish curry", "pal kappa and fish curry", "pall kappa",
            "paal kappa", "paalkappa", "pal kappa", "palkappa", "kappa and fish curry",
            "kappa with fish curry", "kappa fish curry", "kappa curry", "kappa with fish",
            "kappa meen curry", "kappa meen curryyum", "kappa meen", "tapioca and fish curry", "tapioca with fish curry",
            "tapioca fish curry", "tapioca and curry", "fish curry and kappa", "fish curry with kappa",
            "kerala fish meal", "tapioca meal", "kappa meal", "tapioca and fish", "kappa and fish",
            "tapioca", "kappa", "cassava"
        ],
        conversational_descriptions=[
            "tapioca with fish curry", "tapioca and fish", "tapioca with fish", "kappa with fish",
            "kappa and fish", "that kappa meal", "that kappa and fish dish", "something with fish",
            "something made with tapioca", "something with kappa", "the fish curry combo",
            "the tapioca and fish dish", "traditional kappa meal", "the fish and tapioca meal",
            "the meal combo", "the kappa one"
        ],
        pronoun_references=[
            "the kappa one", "the fish one", "the kappa meal", "that fish meal",
            "give me kappa and fish", "i want tapioca and fish", "the tapioca one"
        ],
        ingredient_references=[
            "tapioca", "kappa", "cassava", "fish", "meen", "fish curry", "paal kappa"
        ],
        malayalam_terms=[
            "പാൽ കപ്പയും മീൻ കറിയും", "പാൽകപ്പയും മീൻകറിയും", "പാൽ കപ്പ", "കപ്പയും മീൻ കറിയും", "കപ്പ മീൻ കറി", "കപ്പമീൻകറി", "കപ്പ", "മീൻ കറി",
            "പാൽ കപ്പയും മീൻ കറിയും മാറ്റണം"
        ],
        manglish_terms=[
            "paal kappa venam", "paal kappa fish curry venam", "paal kappayum meen curryyum", "paal kappayum meen curry",
            "paal kappayum meen curryyum maatanam", "paal kappa maatanam", "kappa meen curry tharuvo",
            "enikku paal kappa venam", "oru paal kappa", "kappa fish curry undo", "kappa venam"
        ],
        english_terms=[
            "tapioca and fish curry", "tapioca with fish curry", "tapioca fish meal", "kappa and fish", "tapioca"
        ],
        stt_variations=[
            "pal kappa", "palkappa", "pall kappa", "kappa fish", "kapa fish", "tapioca fish",
            "kappa meen", "paal kapa", "tapioca and curry", "fish and kappa",
            "paul kappa", "ball kappa", "parker park", "tapioca and fish", "kappa and fish"
        ],
        phonetic_tokens=["kappa", "tapioca", "meen", "paalkappa", "cassava", "kapa", "curryyum"],
        strong_discriminators=["kappa", "tapioca", "meen", "paal kappa", "cassava", "fish curry", "kapa", "പാൽ കപ്പ"],
        paired_products=["Tea", "Coffee"]
    )
}

# Generic category words that require disambiguation when spoken without specific ingredients
GENERIC_CATEGORY_DISAMBIGUATION = {
    "vada": ["Ulli Vada", "Parippu Vada", "Medhu Vada"],
    "wada": ["Ulli Vada", "Parippu Vada", "Medhu Vada"],
    "vadas": ["Ulli Vada", "Parippu Vada", "Medhu Vada"],
    "vadai": ["Ulli Vada", "Parippu Vada", "Medhu Vada"],
    "bajji": ["Mulaku Bajji", "Egg Bajji"],
    "baji": ["Mulaku Bajji", "Egg Bajji"],
    "bhaji": ["Mulaku Bajji", "Egg Bajji"],
    "pakoda": ["Ulli Vada", "Mulaku Bajji", "Egg Bajji"],
    "pakora": ["Ulli Vada", "Mulaku Bajji", "Egg Bajji"],
    "fritter": ["Pazham Pori", "Ulli Vada", "Parippu Vada", "Mulaku Bajji", "Egg Bajji"],
    "fritters": ["Pazham Pori", "Ulli Vada", "Parippu Vada", "Mulaku Bajji", "Egg Bajji"],
    "snack": ["Pazham Pori", "Ulli Vada", "Parippu Vada", "Medhu Vada", "Mulaku Bajji", "Egg Bajji", "Chicken Cutlet"],
    "snacks": ["Pazham Pori", "Ulli Vada", "Parippu Vada", "Medhu Vada", "Mulaku Bajji", "Egg Bajji", "Chicken Cutlet"],
    "drink": ["Tea", "Coffee"],
    "drinks": ["Tea", "Coffee"],
    "beverage": ["Tea", "Coffee"],
    "beverages": ["Tea", "Coffee"],
    "hot drink": ["Tea", "Coffee"]
}

# Vague taste/adjective words that MUST NOT over-match to any single product
VAGUE_TASTE_INDICATORS = [
    "spicy", "sweet", "hot", "cold", "crunchy", "crispy", "soft", "tasty",
    "something", "anything", "food", "item", "snack", "dish", "something good",
    "something spicy", "something sweet", "something hot", "something to eat",
    "i want something", "i want a snack", "give me something"
]

def get_paired_products(product_name: str, available_products: Optional[List[str]] = None) -> List[str]:
    """Returns curated authentic pairing items for a given menu product."""
    if not product_name or product_name not in PRODUCT_KNOWLEDGE_BASE:
        return ["Tea", "Pazham Pori", "Coffee", "Chicken Cutlet"]
    
    pairings = PRODUCT_KNOWLEDGE_BASE[product_name].paired_products
    if available_products:
        return [p for p in pairings if p in available_products]
    return pairings

def get_cart_paired_recommendations(cart_product_names: List[str], available_products: Optional[List[str]] = None) -> List[str]:
    """
    Computes intelligent complementary pairing recommendations based on current cart items.
    Excludes items already present in cart when possible.
    """
    if not cart_product_names:
        default_recs = ["Tea", "Pazham Pori", "Coffee", "Chicken Cutlet"]
        if available_products:
            return [p for p in default_recs if p in available_products]
        return default_recs
    
    rec_set: List[str] = []
    # Collect paired items in order of significance
    for name in reversed(cart_product_names):
        for paired in get_paired_products(name, available_products):
            if paired not in rec_set and paired not in cart_product_names:
                rec_set.append(paired)
    
    # Fallback if all paired items are already in cart
    if not rec_set:
        for p_name in (available_products or list(PRODUCT_KNOWLEDGE_BASE.keys())):
            if p_name not in rec_set and p_name not in cart_product_names:
                rec_set.append(p_name)
    
    return rec_set[:4]
