# ══════════════════════════════════════════════════════════════════════════════
#  Speak2Order – Language Normalizer Module
#  Maps multilingual speech input to canonical English intents.
#
#  Supported input languages:
#    English, Hindi (Devanagari + romanised), Telugu (script + romanised),
#    Kannada (script + romanised)
#
#  All normalization outputs English text & intent labels.
#  The UI always displays English only.
# ══════════════════════════════════════════════════════════════════════════════

import re
import unicodedata
import logging

logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════════════════════
#  CANONICAL INTENT TABLE
#  Maps every language variant to a single intent constant.
# ══════════════════════════════════════════════════════════════════════════════

INTENT_LABELS = {
    "CREATE_ORDER":       "Create Order",
    "ADD_TO_CART":        "Add to Cart",
    "VIEW_CART":          "View Cart",
    "CONFIRM_ORDER":      "Confirm Order",
    "CANCEL_ORDER":       "Cancel Order",
    "MODIFY_ORDER":       "Modify Order",
    "TRACK_ORDER":        "Track Order",
    "ORDER_HISTORY":      "Order History",
    "REPEAT_ORDER":       "Repeat Order",
    "VIEW_MENU":          "View Menu",
    "VIEW_OFFERS":        "View Offers",
    "TOP_PICKS":          "Top Picks",
    "RECOMMEND":          "Recommend",
    "CHECK_AVAILABILITY": "Check Availability",
    "UNKNOWN":            "Unknown",
}

# ── Canonical dish name aliases (spoken variations → standard name) ───────────
DISH_ALIASES = {
    # Biryani variants
    "biriyani":  "biryani",  "briyani":  "biryani",  "beryani":   "biryani",
    "biriani":   "biryani",  "byryani":  "biryani",  "byriani":   "biryani",
    "biryaani":  "biryani",  "bryaani":  "biryani",  "beriyaani": "biryani",
    # Chicken
    "chiken":    "chicken",  "chcken":   "chicken",  "chikken":   "chicken",
    "chikan":    "chicken",  "chikin":   "chicken",
    # Naan
    "naan":      "naan",     "nan":      "naan",     "naaan":     "naan",
    "naaan":     "naan",     "nana":     "naan",
    # Paneer
    "panneer":   "paneer",   "panir":    "paneer",   "paner":     "paneer",
    "panner":    "paneer",   "panear":   "paneer",
    # Roti
    "roti":      "roti",     "chapati":  "roti",     "chapatti":  "roti",
    "chapathi":  "roti",     "chapathy": "roti",
    # Dal / Dal variants
    "daal":      "dal",      "dall":     "dal",      "dal fry":   "dal fry",
    "dal tadka": "dal tadka",
    # Rice
    "rise":      "rice",     "ries":     "rice",     "rize":      "rice",
    # Dosa
    "dhosa":     "dosa",     "dossa":    "dosa",     "dosha":     "dosa",
    # Samosa
    "samusa":    "samosa",   "samoosa":  "samosa",   "samusa":    "samosa",
    # Pizza
    "piazza":    "pizza",    "pitza":    "pizza",    "pitsa":     "pizza",
    # Curry
    "kari":      "curry",    "karri":    "curry",
    # Idli
    "idly":      "idli",     "iddly":    "idli",
    # Vada
    "wada":      "vada",     "wada":     "vada",
    # Chai / Tea
    "masala chai": "masala chai", "chai":  "chai",   "chay":      "chai",
    # Lassi
    "laasi":     "lassi",    "lasee":    "lassi",
    # Burger
    "bugger":    "burger",   "burgur":   "burger",
}

# ── Romanised number words for all supported languages ────────────────────────
ROMANIZED_NUMBERS = {
    # English (including homophones and speech confusion)
    "one": 1,   "won": 1,   "a": 1,     "an": 1,
    "two": 2,   "too": 2,   "to": 2,    "tew": 2,   "tu": 2,
    "three": 3, "tree": 3,  "free": 3,  "thr": 3,
    "four": 4,  "for": 4,   "fore": 4,  "fur": 4,
    "five": 5,  "fife": 5,
    "six": 6,   "sex": 6,
    "seven": 7, "seben": 7, "sevan": 7,
    "eight": 8, "ate": 8,   "ait": 8,
    "nine": 9,  "nein": 9,  "nyne": 9,
    "ten": 10,  "tin": 10,
    "eleven": 11, "twelve": 12,
    "couple": 2, "dozen": 12,
    # Hindi romanised
    "ek": 1,    "do": 2,    "teen": 3,  "char": 4,
    "paanch": 5,"paanc": 5, "chhe": 6,  "saat": 7,
    "aath": 8,  "nau": 9,   "das": 10,
    # Telugu romanised
    "okati": 1, "okka": 1,  "rendu": 2, "moodu": 3,
    "nalugu": 4,"aidu": 5,  "aaru": 6,  "edu": 7,
    "enimidi": 8,"tommidi": 9,"padi": 10,
    # Kannada romanised
    "ondu": 1,  "eradu": 2, "mooru": 3, "nalku": 4,
    "eelu": 7,  "entu": 8,  "ombattu": 9,"hattu": 10,
    "aidu": 5,  "aaru": 6,
}

# ── Native script number maps ─────────────────────────────────────────────────
NATIVE_NUMBERS = {
    # Hindi Devanagari
    "एक": 1,  "दो": 2,  "तीन": 3, "चार": 4,
    "पांच": 5,"छह": 6,  "सात": 7, "आठ": 8,
    "नौ": 9,  "दस": 10,
    # Telugu
    "ఒక": 1, "ఒకటి": 1, "రెండు": 2, "మూడు": 3, "నాలుగు": 4,
    "అయిదు": 5,"ఆరు": 6, "ఏడు": 7, "ఎనిమిది": 8,"తొమ్మిది": 9,"పది": 10,
    # Kannada
    "ಒಂದು": 1, "ಎರಡು": 2, "ಮೂರು": 3, "ನಾಲಕು": 4, "ಐದು": 5,
    "ಆರು": 6,  "ಏಳು": 7,  "ಎಂಟು": 8, "ಒಂಭತ್ತು": 9,"ಹತ್ತು": 10,
}

# ── Native dish name maps (all languages, expanded) ──────────────────────────
NATIVE_DISHES = {
    # Hindi Devanagari
    "बिरयानी": "biryani",   "बिर्यानी": "biryani",   "बिरियानी": "biryani",
    "पनीर": "paneer",       "चिकन": "chicken",       "मटन": "mutton",
    "नान": "naan",           "रोटी": "roti",           "तंदूरी रोटी": "tandoori roti",
    "दाल": "dal",           "दाल फ्राई": "dal fry",   "दाल मखनी": "dal makhani",
    "चावल": "rice",         "जीरा चावल": "jeera rice",
    "पिज़्ज़ा": "pizza",    "बर्गर": "burger",
    "चाय": "chai",          "कॉफ़ी": "coffee",         "मसाला चाय": "masala chai",
    "समोसा": "samosa",     "पालक पनीर": "palak paneer",
    "आलू गोभी": "aloo gobi", "राइता": "raita",        "मैंगो लस्सी": "mango lassi",
    # Telugu native script (expanded)
    "బిర్యానీ": "biryani",   "బిరియానీ": "biryani",   "బిర్యాని": "biryani",
    "చికెన్": "chicken",     "పనీర్": "paneer",       "మటన్": "mutton",
    "నాన్": "naan",           "రొట్టె": "roti",
    "అన్నం": "rice",          "పిజ్జా": "pizza",
    "చికెన్ కర్రీ": "chicken curry",
    "చాయ్": "chai",           "సమోసా": "samosa",
    # Kannada native script (expanded)
    "ಬಿರಿಯಾನಿ": "biryani",   "ಬಿರ್ಯಾನಿ": "biryani",
    "ಚಿಕನ್": "chicken",      "ಪನೀರ್": "paneer",      "ಮಟನ್": "mutton",
    "ನಾನ್": "naan",            "ರೊಟ್ಟಿ": "roti",
    "ಅನ್ನ": "rice",             "ಪಿಜ್ಜಾ": "pizza",
    "ಸಮೋಸಾ": "samosa",        "ಚಾ": "chai",
}


# ══════════════════════════════════════════════════════════════════════════════
#  DETECTION HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def detect_script(text: str) -> str:
    """
    Detect the primary script of the input text.
    Returns: 'devanagari', 'telugu', 'kannada', 'latin', or 'mixed'.
    """
    scripts = {"devanagari": 0, "telugu": 0, "kannada": 0, "latin": 0}
    for ch in text:
        cat = unicodedata.name(ch, "").lower()
        if "devanagari" in cat:
            scripts["devanagari"] += 1
        elif "telugu" in cat:
            scripts["telugu"] += 1
        elif "kannada" in cat:
            scripts["kannada"] += 1
        elif ch.isascii() and ch.isalpha():
            scripts["latin"] += 1

    dominant = max(scripts, key=lambda k: scripts[k])
    if scripts[dominant] == 0:
        return "latin"
    dominant_count = scripts[dominant]
    total_alpha = sum(scripts.values())
    if total_alpha > 0 and dominant_count / total_alpha > 0.5:
        return dominant
    return "mixed"


def detect_language(text: str, lang_hint: str | None = None) -> str:
    """
    Detect the likely language of the input.
    Returns: 'en', 'hi', 'te', 'kn'.
    Uses lang_hint if provided and reliable.
    """
    if lang_hint and lang_hint in ("en", "hi", "te", "kn"):
        return lang_hint

    script = detect_script(text)
    if script == "devanagari":
        return "hi"
    elif script == "telugu":
        return "te"
    elif script == "kannada":
        return "kn"

    # Romanised language detection via keyword patterns
    t = text.lower()
    telugu_roman = r"\b(kavali|ivvandi|cheyyi|rendu|moodu|nalugu|biryani cheyyi)\b"
    hindi_roman  = r"\b(chahiye|karo|mangao|dikhao|theek hai|haan|bilkul|ek|do\s+biryani)\b"
    kannada_roman= r"\b(beku|kodi|madi|ondu|eradu|mooru|thumbisi)\b"

    if re.search(telugu_roman, t):
        return "te"
    if re.search(hindi_roman, t):
        return "hi"
    if re.search(kannada_roman, t):
        return "kn"

    return "en"


# ══════════════════════════════════════════════════════════════════════════════
#  TEXT NORMALIZATION
# ══════════════════════════════════════════════════════════════════════════════

def normalize_dishes(text: str) -> str:
    """Replace native-script dish names and romanised aliases with standard English."""
    # Native script dishes (longest first to avoid partial replacements)
    for native, english in sorted(NATIVE_DISHES.items(), key=lambda x: len(x[0]), reverse=True):
        text = text.replace(native, english)
        # Telugu plural suffix: లు
        text = text.replace(native + "లు", english)
        # Kannada plural suffix: ಗಳು
        text = text.replace(native + "ಗಳು", english)

    # Romanised dish aliases (after lower-casing)
    lower = text.lower()
    for alias, canonical in sorted(DISH_ALIASES.items(), key=lambda x: len(x[0]), reverse=True):
        if alias in lower:
            text = re.sub(r"\b" + re.escape(alias) + r"\b", canonical, text, flags=re.IGNORECASE)

    return text


def normalize_numbers(text: str) -> str:
    """Replace native and romanised number words with digits."""
    # Native script numbers
    for native, digit in sorted(NATIVE_NUMBERS.items(), key=lambda x: len(x[0]), reverse=True):
        text = text.replace(native, str(digit))

    # Romanised + English number words (word-boundary replacement)
    words = text.split()
    out = []
    for w in words:
        clean = re.sub(r"[^a-z]", "", w.lower())
        if clean in ROMANIZED_NUMBERS:
            out.append(str(ROMANIZED_NUMBERS[clean]))
        else:
            out.append(w)
    return " ".join(out)


def normalize_text(raw_text: str, lang_hint: str | None = None) -> dict:
    """
    Full normalization pipeline.

    Input:  raw multilingual text
    Output: {
        "normalized": str,    # English-only normalized text
        "language":   str,    # detected language code
        "script":     str,    # detected script
    }

    Example:
        Input:  "రెండు బిర్యానీలు ఆర్డర్ చేయండి"
        Output: {"normalized": "2 biryani order", "language": "te", "script": "telugu"}
    """
    script   = detect_script(raw_text)
    language = detect_language(raw_text, lang_hint)

    text = normalize_dishes(raw_text)
    text = normalize_numbers(text)

    # Strip remaining non-ASCII (anything not transliterated)
    text_ascii = re.sub(r"[^\x00-\x7F]+", " ", text).strip()
    text_ascii = re.sub(r"\s{2,}", " ", text_ascii)

    logger.debug(f"[LangNorm] '{raw_text}' → '{text_ascii}' (lang={language}, script={script})")

    return {
        "normalized": text_ascii,
        "language":   language,
        "script":     script,
    }


# ══════════════════════════════════════════════════════════════════════════════
#  EXAMPLE mappings (documentation)
#  All these inputs produce the same internal intent: CREATE_ORDER / biryani / 2
# ══════════════════════════════════════════════════════════════════════════════
#
#  Hindi:   दो बिरयानी ऑर्डर करो
#  Telugu:  రెండు బిర్యానీలు ఆర్డర్ చేయండి
#  Kannada: ಎರಡು ಬಿರಿಯಾನಿ ಆರ್ಡರ್ ಮಾಡಿ
#  English: order two biryanis
#  Roman-H: do biryani order karo
#  Roman-T: rendu biryani order cheyyi
#
#  After normalize_text():
#    → "2 biryani order" (all map to this normalized form)
#  NLP processor then detects:
#    → intent=CREATE_ORDER, dish=biryani, quantity=2
