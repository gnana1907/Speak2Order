# ══════════════════════════════════════════════════════════════════════════════
#  Speak2Order – NLP Processor v4
#  Multilingual intent detection and entity extraction.
#  Supported: English, Hindi (Devanagari + romanised), Telugu (script + romanised),
#             Kannada (script + romanised).
#
#  v4 upgrades:
#    • Integrated with language_normalizer.normalize_text() for better multilingual
#    • Expanded intent training: 30+ new phrase variations
#    • Better homophone handling (too/to/two, for/four, etc.)
#    • Improved dish name extraction after normalization
#    • Defensive fallbacks for all edge cases
# ══════════════════════════════════════════════════════════════════════════════

import re
import logging
from modules.language_normalizer import normalize_text as _normalize_multilingual

logger = logging.getLogger(__name__)

# Optional: spaCy for deeper NLP (fallback to regex if unavailable)
try:
    import spacy
    _nlp = spacy.load("en_core_web_sm")
    logger.info("[NLP] spaCy model loaded")
except Exception:
    _nlp = None
    logger.info("[NLP] spaCy not available – using regex only")


# ══════════════════════════════════════════════════════════════════════════════
#  HOMOPHONE / WORD-CONFUSION CORRECTION
# ══════════════════════════════════════════════════════════════════════════════

_WORD_NUM_MAP = {
    # English — ONLY unambiguous number words (not 'to', 'for', 'a', 'an' which cause false positives)
    "zero": "0",  "one": "1",   "won": "1",
    "two": "2",   "too": "2",   "tew": "2",   "tu": "2",
    "three": "3", "tree": "3",  "free": "3",  "thr": "3",
    "four": "4",  "fore": "4",  "fur": "4",
    "five": "5",  "fife": "5",
    "six": "6",   "sex": "6",
    "seven": "7", "seben": "7", "sevan": "7",
    "eight": "8", "ate": "8",   "ait": "8",
    "nine": "9",  "nein": "9",  "nyne": "9",
    "ten": "10",  "tin": "10",
    "eleven": "11", "twelve": "12",
    "couple": "2",   # "a couple of biryanis"
    "dozen": "12",   # "a dozen naans"
    # Romanised Hindi numerals
    "ek": "1",    "do": "2",    "teen": "3",  "char": "4",
    "paanch": "5","paanc": "5", "chhe": "6",  "saat": "7",
    "aath": "8",  "nau": "9",   "das": "10",
    # Romanised Telugu numerals
    "okati": "1", "okka": "1",  "rendu": "2", "moodu": "3",
    "nalugu": "4","aidu": "5",  "aaru": "6",  "edu": "7",
    "enimidi": "8","tommidi": "9","padi": "10",
    # Romanised Kannada numerals
    "ondu": "1",  "eradu": "2", "mooru": "3", "nalku": "4",
    "eelu": "7",  "entu": "8",  "ombattu": "9","hattu": "10",
}

# Phrase substitutions before word-map (e.g. "a couple of" → "2")
# IMPORTANT: These are only for UNMISTAKABLE number phrase patterns.
_PHRASE_SUBS = [
    (r"\ba\s+couple\s+of\b", "2"),
    (r"\ba\s+few\b",         "3"),
    (r"\bhalf\s+a\s+dozen\b","6"),
    (r"\ba\s+dozen\b",       "12"),
    # Speech recognition error: "order too X" or "order to X" (number context only)
    # Only match 'to/too' when preceded by 'order' and followed by a non-preposition
    (r"\border\s+too\b",     "order 2"),
    # NOTE: 'to' is NOT in the word map to avoid converting 'add X to my order' incorrectly.
    # Use PHRASE_SUBS for specific known speech recognition errors.
]

def _normalize_numbers(text: str) -> str:
    """Replace word numbers and common phrases with digits."""
    t = text.lower()
    for pat, rep in _PHRASE_SUBS:
        t = re.sub(pat, rep, t)
    words = t.split()
    out = []
    for w in words:
        clean = re.sub(r"[^a-z0-9]", "", w)
        out.append(_WORD_NUM_MAP.get(clean, w))
    return " ".join(out)


# ══════════════════════════════════════════════════════════════════════════════
#  MULTILINGUAL MAPPING — Hindi / Telugu / Kannada → English intents
#  Supports BOTH romanised AND native Unicode (Devanagari / Telugu / Kannada)
# ══════════════════════════════════════════════════════════════════════════════

# ─────────────────────────── HINDI ───────────────────────────────────────────

# Romanised Hindi
_HINDI_MAP = [
    (r"\border\s+karo\b|\bmangao\b|\blao\b|\bde\s+do\b|\bchahiye\b|\bde\s+na\b|\bmila\s+do\b",  "CREATE_ORDER"),
    (r"\btrack\s+karo\b|\bstatus\s+batao\b|\bkahan\s+hai\b|\bkab\s+aayega\b",                   "TRACK_ORDER"),
    (r"\bcancel\s+karo\b|\bband\s+karo\b|\brokho\b|\bradde\s+karo\b|\bnahin\s+chahiye\b",       "CANCEL_ORDER"),
    (r"\bmenu\s+dikhao\b|\bkhaana\s+dikhao\b|\bdishes\s+dikhao\b|\bkya\s+hai\b",               "VIEW_MENU"),
    (r"\boffers?\s+dikhao\b|\bdiscount\s+batao\b|\bchhoot\b",                                   "VIEW_OFFERS"),
    (r"\bsuggest\s+karo\b|\brecommend\s+karo\b|\bkya\s+khaaon\b|\bkya\s+accha\s+hai\b",       "RECOMMEND"),
    (r"\bconfirm\s+karo\b|\bhaan\b|\btheek\s+hai\b|\bok\s+hai\b|\bbilkul\b|\bsahi\b",         "CONFIRM_ORDER"),
    (r"\bpehle\s+ke\s+orders?\b|\bpurani\s+orders?\b|\bhistory\b",                              "ORDER_HISTORY"),
    (r"\bcart\s+dikhao\b|\bkya\s+order\s+hai\b|\bmera\s+cart\b",                               "VIEW_CART"),
    (r"\bjodo\b|\badd\s+karo\b|\bshaamil\s+karo\b|\baur\s+dalo\b|\baur\s+chahiye\b",          "ADD_TO_CART"),
    (r"\bbadao\b|\bzyada\s+karo\b|\bwala\s+aur\b",                                              "MODIFY_ORDER"),
]

# Hindi Devanagari — dish name map
_HINDI_DISH_MAP = {
    "बिरयानी": "biryani",    "बिर्यानी": "biryani",   "बिरियानी": "biryani",
    "पनीर":     "paneer",     "चिकन":    "chicken",
    "नान":       "naan",       "रोटी":     "roti",
    "दाल":       "dal",        "चावल":    "rice",
    "पिज़्ज़ा":     "pizza",      "बर्गर":    "burger",
    "चाय":       "chai",       "कॉफ़ी":    "coffee",
    "समोसा":    "samosa",     "दाल मखनी": "dal makhani",
    "मटन":      "mutton",     "मछली":    "fish",
}

# Hindi Devanagari — number map
_HINDI_NUM_MAP = {
    "एक": "1",  "दो": "2",   "तीन": "3",
    "चार": "4", "पांच": "5", "छह": "6",
    "सात": "7", "आठ": "8",  "नौ": "9",
    "दस": "10",
}

# Hindi Devanagari — intent keywords (substring match against raw text)
_HINDI_NATIVE_INTENTS = [
    ("ऑर्डर करो|मंगाओ|लाओ|दिलाओ|चाहिए|दे दो|दे ना",  "CREATE_ORDER"),
    ("ऑर्डर जोड़ो|जोड़ना|शामिल करो|और चाहिए|और दो",   "ADD_TO_CART"),
    ("मेनू दिखाओ|खाना दिखाओ|डिशेज दिखाओ|क्या है",     "VIEW_MENU"),
    ("ऑफर दिखाओ|डिस्काउंट|छूट",                         "VIEW_OFFERS"),
    ("ट्रैक करो|ऑर्डर कहाँ है|स्टेटस बताओ",             "TRACK_ORDER"),
    ("कैंसेल करो|रद्द करो|बंद करो|नहीं चाहिए",          "CANCEL_ORDER"),
    ("हाँ|ठीक है|कन्फर्म करो|सही है|बढ़िया|बिल्कुल",   "CONFIRM_ORDER"),
    ("कार्ट दिखाओ|मेरा ऑर्डर दिखाओ|क्या ऑर्डर है",    "VIEW_CART"),
    ("सुझाव दो|क्या खाऊं|क्या अच्छा है",                "RECOMMEND"),
    ("पुराने ऑर्डर|ऑर्डर हिस्ट्री",                     "ORDER_HISTORY"),
]

# ─────────────────────────── TELUGU ──────────────────────────────────────────

# Romanised Telugu
_TELUGU_MAP = [
    (r"\border\s+cheyyi\b|\bbhoji\s+order\b|\bkavali\b|\bivvu\b|\bicheyyi\b|\bivvandi\b",       "CREATE_ORDER"),
    (r"\bcheyyi\s+add\b|\bjodiyinchu\b|\bkalipi\b|\bseri\s+cheyyi\b|\bkuda\s+pampinchu\b",     "ADD_TO_CART"),
    (r"\btrack\s+cheyyi\b|\bela\s+undi\b|\bstatus\s+cheppu\b|\beckada\s+undi\b",                "TRACK_ORDER"),
    (r"\bcancel\s+cheyyi\b|\bpokku\b|\braddu\s+cheyyi\b|\bvenda\b",                             "CANCEL_ORDER"),
    (r"\bmenu\s+chupinchu\b|\bdishes\s+chupinchu\b|\bchupandi\b|\bchudandi\b",                  "VIEW_MENU"),
    (r"\boffers?\s+chupinchu\b|\bdiscounts?\s+emi\b|\boffers?\s+emi\s+unnai\b",                 "VIEW_OFFERS"),
    (r"\brecommend\s+cheyyi\b|\bsuggest\s+cheyyi\b|\bemi\s+bagundi\b",                          "RECOMMEND"),
    (r"\bmodify\s+cheyyi\b|\bchange\s+cheyyi\b|\bupdate\s+cheyyi\b|\bmarchu\b",                "MODIFY_ORDER"),
    (r"\bconfirm\s+cheyyi\b|\bhau\b|\bsari\b|\bavunu\b|\bokay\b",                               "CONFIRM_ORDER"),
    (r"\bprevious\s+orders?\b|\bchestari\s+orders?\b|\bcharitr\b",                              "ORDER_HISTORY"),
]

# Telugu native script — number words
_TELUGU_NUMS = {
    "ఒక": "1",  "ఒకటి": "1",
    "రెండు": "2",  "మూడు": "3",  "నాలుగు": "4",
    "అయిదు": "5", "ఆరు": "6",   "ఏడు": "7",
    "ఎనిమిది": "8", "తొమ్మిది": "9", "పది": "10",
}

# Telugu native script — dish names (expanded)
_TELUGU_DISH_MAP = {
    "బిర్యానీ": "biryani",  "బిరియానీ": "biryani",  "బిర్యాని": "biryani",
    "చికెన్": "chicken",    "పనీర్": "paneer",
    "నాన్": "naan",          "రొట్టె": "roti",
    "అన్నం": "rice",         "పిజ్జా": "pizza",
    "చికెన్ కర్రీ": "chicken curry",
    "మటన్": "mutton",       "చేప": "fish",
    "సమోసా": "samosa",       "చాయ్": "chai",
}

# Telugu native script — intent keywords (substring match)
_TELUGU_NATIVE_INTENTS = {
    "ఆర్డర్":         "CREATE_ORDER",
    "చేయాలి":        "CREATE_ORDER",
    "చేయండి":        "CREATE_ORDER",
    "ఇవ్వండి":       "CREATE_ORDER",
    "కావాలి":         "CREATE_ORDER",
    "తీసుకు":         "CREATE_ORDER",
    "తెప్పించు":      "CREATE_ORDER",
    "మెనూ":           "VIEW_MENU",
    "చూపించు":       "VIEW_MENU",
    "చూపండి":        "VIEW_MENU",
    "ఆఫర్లు":         "VIEW_OFFERS",
    "డిస్కౌంట్":     "VIEW_OFFERS",
    "కన్ఫర్మ్":      "CONFIRM_ORDER",
    "సరే":             "CONFIRM_ORDER",
    "అవును":           "CONFIRM_ORDER",
    "చేర్చి":          "ADD_TO_CART",
    "జోడించు":        "ADD_TO_CART",
    "కూడా":            "ADD_TO_CART",
    "ట్రాక్":         "TRACK_ORDER",
    "ఎక్కడ ఉంది":    "TRACK_ORDER",
    "క్యాన్సిల్":    "CANCEL_ORDER",
    "రద్దు":           "CANCEL_ORDER",
    "కార్ట్":         "VIEW_CART",
    "సూచించు":        "RECOMMEND",
    "చరిత్ర":         "ORDER_HISTORY",
}

# ─────────────────────────── KANNADA ─────────────────────────────────────────

# Romanised Kannada
_KANNADA_MAP = [
    (r"\border\s+madi\b|\bbeku\b|\bkodi\b|\btakoli\b|\btakolri\b",                "CREATE_ORDER"),
    (r"\bseris\b|\bseri\s+madi\b|\bjodisi\b|\bserisi\b|\bserkoli\b",              "ADD_TO_CART"),
    (r"\btrack\s+madi\b|\bstatus\s+heli\b|\bellide\b|\bellide\s+ide\b",           "TRACK_ORDER"),
    (r"\bcancel\s+madi\b|\bbedam\b|\braddu\s+madi\b|\bvenda\b",                   "CANCEL_ORDER"),
    (r"\bmenu\s+thumbisi\b|\bmenu\s+tori\b|\bdishes?\s+tori\b|\btori\b",          "VIEW_MENU"),
    (r"\boffers?\s+tori\b|\bdiscounts?\s+enu\b|\briayaiti\b",                     "VIEW_OFFERS"),
    (r"\brecommend\s+madi\b|\bsuggest\s+madi\b|\benu\s+chenagi\s+ide\b",          "RECOMMEND"),
    (r"\bconfirm\s+madi\b|\bhau\b|\bsari\b|\boxtu\b|\bhdha\b",                   "CONFIRM_ORDER"),
    (r"\bhistory\s+tori\b|\bhinde\s+orders?\b",                                    "ORDER_HISTORY"),
]

# Kannada native script — number words
_KANNADA_NUMS = {
    "ಒಂದು": "1",  "ಎರಡು": "2",
    "ಮೂರು": "3",  "ನಾಲಕು": "4",  "ನಾಲ್ಕು": "4",
    "ಐದು": "5",   "ಆರು": "6",
    "ಏಳು": "7",   "ಎಂಟು": "8",
    "ಒಂಭತ್ತು": "9", "ಹತ್ತು": "10",
}

# Kannada native script — dish names (expanded)
_KANNADA_DISH_MAP = {
    "ಬಿರಿಯಾನಿ": "biryani", "ಬಿರ್ಯಾನಿ": "biryani",
    "ಚಿಕನ್": "chicken",  "ಪನೀರ್": "paneer",
    "ನಾನ್": "naan",       "ರೊಟ್ಟಿ": "roti",
    "ಅನ್ನ": "rice",        "ಪಿಜ್ಜಾ": "pizza",
    "ಸಮೋಸಾ": "samosa",    "ಚಾ": "chai",
    "ಮಟನ್": "mutton",
}

# Kannada native script — intent keywords
_KANNADA_NATIVE_INTENTS = {
    "ಆರ್ಡರ್":     "CREATE_ORDER",
    "ಬೇಕು":       "CREATE_ORDER",
    "ಕೊಡಿ":       "CREATE_ORDER",
    "ತಕ್ಕೊಳ್ಳಿ":  "CREATE_ORDER",
    "ಬೇಕಾಗಿದೆ":  "CREATE_ORDER",
    "ಮೆನು":       "VIEW_MENU",
    "ತೋರಿಸಿ":     "VIEW_MENU",
    "ಆಫರ್":       "VIEW_OFFERS",
    "ರಿಯಾಯಿತಿ":  "VIEW_OFFERS",
    "ಕನ್ಫರ್ಮ್":  "CONFIRM_ORDER",
    "ಹೌದು":       "CONFIRM_ORDER",
    "ಸರಿ":         "CONFIRM_ORDER",
    "ಸೇರಿಸಿ":     "ADD_TO_CART",
    "ಕೂಡ":         "ADD_TO_CART",
    "ಜೊತೆಗೆ":    "ADD_TO_CART",
    "ಟ್ರ್ಯಾಕ್":   "TRACK_ORDER",
    "ಎಲ್ಲಿದೆ":    "TRACK_ORDER",
    "ಕ್ಯಾನ್ಸಿಲ್": "CANCEL_ORDER",
    "ರದ್ದು":       "CANCEL_ORDER",
    "ಕಾರ್ಟ್":     "VIEW_CART",
    "ಇತಿಹಾಸ":    "ORDER_HISTORY",
}


# ══════════════════════════════════════════════════════════════════════════════
#  MULTILINGUAL INTENT DETECTION  (native script + romanised)
# ══════════════════════════════════════════════════════════════════════════════

def _detect_multilingual_intent(text: str):
    """
    Detect intent from native-script or romanised Hindi/Telugu/Kannada.
    Returns an intent string or None (fall through to English NLP).
    Priority: native Devanagari → native Telugu → native Kannada → romanised.
    """
    t = text.lower()

    # 1. Native Devanagari (Hindi)
    for kw_str, intent in _HINDI_NATIVE_INTENTS:
        for kw in kw_str.split("|"):
            if kw.strip() in text:
                return intent

    # 2. Native Telugu script
    for kw, intent in _TELUGU_NATIVE_INTENTS.items():
        if kw in text:
            return intent

    # 3. Native Kannada script
    for kw, intent in _KANNADA_NATIVE_INTENTS.items():
        if kw in text:
            return intent

    # 4. Romanised Hindi
    for pat, intent in _HINDI_MAP:
        if re.search(pat, t):
            return intent

    # 5. Romanised Telugu
    for pat, intent in _TELUGU_MAP:
        if re.search(pat, t):
            return intent

    # 6. Romanised Kannada
    for pat, intent in _KANNADA_MAP:
        if re.search(pat, t):
            return intent

    return None


# ══════════════════════════════════════════════════════════════════════════════
#  TRANSLITERATION  (native script → English dish/number words)
# ══════════════════════════════════════════════════════════════════════════════

def _transliterate_native(text: str) -> str:
    """
    Replace native-script number words and dish names with English equivalents.
    Strips common plural suffixes before dish lookup.
    """
    # Replace number words (from all three scripts)
    for script_map in (_HINDI_NUM_MAP, _TELUGU_NUMS, _KANNADA_NUMS):
        for native, digit in script_map.items():
            text = text.replace(native, digit)

    # Replace dish names — strip plural suffixes first
    def _sub_dish(t, dish_map):
        for native, english in dish_map.items():
            if native in t:
                t = t.replace(native, english)
                continue
            # Telugu plural suffix: లు
            if (native + "\u0c32\u0c41") in t:
                t = t.replace(native + "\u0c32\u0c41", english)
                continue
            # Kannada plural suffix: ಗಳು
            if (native + "\u0c97\u0cb3\u0cc1") in t:
                t = t.replace(native + "\u0c97\u0cb3\u0cc1", english)
        return t

    text = _sub_dish(text, _HINDI_DISH_MAP)
    text = _sub_dish(text, _TELUGU_DISH_MAP)
    text = _sub_dish(text, _KANNADA_DISH_MAP)
    return text


# ══════════════════════════════════════════════════════════════════════════════
#  ENGLISH INTENT DETECTION — expanded training phrases v4
# ══════════════════════════════════════════════════════════════════════════════

_INTENTS = [
    # ── CONFIRM ─────────────────────────────────────────────────────────────
    ("CONFIRM_ORDER", [
        r"\b(confirm|yes|place\s+it|go\s+ahead|ok\s+done|yes\s+please|proceed|"
        r"book\s+it|done|finalize|finalise|lock\s+it\s+in|submit|yep|yup|"
        r"sure|sure\s+thing|alright|sounds\s+good|place\s+my\s+order|"
        r"place\s+the\s+order|that.s\s+it|confirmed|order\s+now|"
        r"haan|ha|bilkul|theek\s+hai|sahi\s+hai|yes\s+confirm|"
        r"confirm\s+order|ok\s+confirm|okay\s+place|let.s\s+do\s+it|"
        r"go\s+for\s+it|perfect|that.?s\s+good|great|awesome|"
        r"order\s+it|place\s+order\s+now|submit\s+order|finalise\s+it)\b",
    ]),
    # ── CANCEL / DISCARD ────────────────────────────────────────────────────
    ("CANCEL_ORDER", [
        r"\b(cancel|remove|delete|stop|abort|drop|discard|"
        r"never\s*mind|don.t\s+want|no\s+thanks|scrap\s+it|"
        r"forget\s+it|clear\s+cart|empty\s+my\s+cart|start\s+over|"
        r"cancel\s+karo|band\s+karo|rokho|nahin|nahi|"
        r"cancel\s+my\s+order|remove\s+everything|clear\s+my\s+order|"
        r"clear\s+all|reset\s+cart|undo\s+all|no\s+order|not\s+now|"
        r"i\s+changed\s+my\s+mind|scratch\s+that)\b",
    ]),
    # ── REPEAT ──────────────────────────────────────────────────────────────
    ("REPEAT_ORDER", [
        r"\b(repeat|same\s+as\s+(before|yesterday|last|previous|last\s+time)|"
        r"order\s+again|reorder|re-order|same\s+thing|get\s+me\s+the\s+same|"
        r"same\s+as\s+usual|the\s+usual|my\s+usual|order\s+my\s+regular)\b",
    ]),
    # ── ORDER HISTORY ────────────────────────────────────────────────────────
    ("ORDER_HISTORY", [
        r"\b(previous\s+orders?|my\s+orders\b|order\s+history|past\s+orders?|"
        r"what\s+did\s+i\s+order|show\s+orders|recent\s+orders?|order\s+list|"
        r"order\s+log|my\s+past\s+orders?|show\s+my\s+history|prior\s+orders?)\b",
    ]),
    # ── VIEW CART ────────────────────────────────────────────────────────────
    ("VIEW_CART", [
        r"\b(view\s+cart|show\s+cart|my\s+cart|see\s+cart|cart\s+summary|"
        r"what.?s\s+in\s+my\s+cart|current\s+order|cart\s+check|"
        r"check\s+my\s+cart|show\s+my\s+order|what\s+i\s+ordered|"
        r"cart\s+items|what.?s\s+in\s+cart|show\s+basket|see\s+my\s+order)\b",
    ]),
    # ── MODIFY / EDIT / QTY CHANGE ──────────────────────────────────────────
    ("MODIFY_ORDER", [
        # Core modify verbs
        r"\b(update|modify|change|edit|increase|reduce|decrease|"
        r"replace|alter|adjust|switch|swap|set|bump\s+(up|down)|"
        r"scale\s+(up|down)|make\s+it|make\s+that)\b",
        # Specific qty patterns
        r"\bchange\s+\w+\s+quantity\s+to\b",
        r"\bmake\s+it\s+\d+\b",
        r"\bmake\s+that\s+\d+\b",
        r"\bset\s+(qty|quantity)\s+(to|as)\b",
        r"\bi\s+want\s+\d+\s+(more|less)\b",
        r"\bmore\s+(biryani|chicken|paneer|naan|curry|rice|dosa|idli|paratha|pizza|burger|dal|roti)\b",
        r"\bless\s+(biryani|chicken|paneer|naan|curry|rice|dosa|idli|paratha|pizza|burger|dal|roti)\b",
        r"\bfewer\b",
        r"\binstead\s+of\b",
        r"\b(remove|take\s+off|take\s+out|drop)\s+\w+\s+from\b",
    ]),
    # ── ADD TO CART ──────────────────────────────────────────────────────────
    ("ADD_TO_CART", [
        r"\badd\s+.{1,40}?\s+to\s+(my\s+)?(cart|order)\b",
        r"\balso\s+(want|order|add|get|take|have)\b",
        r"\band\s+(also\s+)?add\b",
        r"\binclude\s+.{1,30}?\s+(in\s+my\s+order|too|also)\b",
        r"\bthrow\s+in\s+a?\b",
        r"\bget\s+me\s+more\b",
        r"\bwant\s+(an?\s+extra|another|some\s+more|one\s+more)\b",
        r"\bcan\s+i\s+also\s+(get|have|add)\b",
        r"\bkuch\s+aur\b|\bjodo\b|\baur\s+dalo\b|\baur\s+chahiye\b",
        r"\badd\s+more\b",
        r"\badd\s+(one|1|a)\s+more\b",
        r"\bi.?d?\s+like\s+(to\s+)?add\b",
        r"\balso\s+give\s+me\b",
        r"\bpile\s+on\b",
        r"\band\s+1\s+",
        r"\bplus\s+(an?\s+|a\s+|one\s+|1\s+)?[a-z]",
    ]),
    # ── TRACK ────────────────────────────────────────────────────────────────
    ("TRACK_ORDER", [
        r"\b(track|status|where\s+is|check\s+order|order\s+(status|update)|"
        r"find\s+order|locate|how\s+far|how\s+long|when\s+will|eta|"
        r"expected|delivery\s+time|kahan\s+hai|kab\s+aayega|"
        r"is\s+my\s+order\s+(ready|done|here)|where.?s\s+my\s+order|"
        r"order\s+progress|delivery\s+status)\b",
    ]),
    # ── OFFERS ───────────────────────────────────────────────────────────────
    ("VIEW_OFFERS", [
        r"\b(offers?|discounts?|deals?|any\s+deals?|today.?s\s+offers?|"
        r"promotions?|coupon|voucher|savings?|cheap|cheaper|festive\s+offers?|"
        r"special\s+offers?|combo|combo\s+deal|weekend\s+offer|happy\s+hour)\b",
    ]),
    # ── TOP PICKS ────────────────────────────────────────────────────────────
    ("TOP_PICKS", [
        r"\b(top\s+picks?|popular|trending|best\s+dishes?|most\s+ordered|"
        r"bestseller|what.?s\s+hot|famous\s+dishes?|chef.?s\s+special|"
        r"top\s+rated|most\s+popular|today.?s\s+specials?|crowd\s+favourite)\b",
    ]),
    # ── RECOMMEND ────────────────────────────────────────────────────────────
    ("RECOMMEND", [
        r"\b(recommend|suggest|what\s+should\s+i|help\s+me\s+choose|"
        r"any\s+suggestions?|surprise\s+me|don.?t\s+know\s+what|"
        r"what.?s\s+good|what.?s\s+nice|what.?s\s+fresh|kya\s+khaaon|"
        r"i\s+can.?t\s+decide|what\s+do\s+you\s+recommend|best\s+for\s+me|"
        r"pick\s+(something|a\s+dish)\s+for\s+me)\b",
    ]),
    # ── AVAILABILITY ─────────────────────────────────────────────────────────
    ("CHECK_AVAILABILITY", [
        r"\b(is\s+.+\s+available|do\s+you\s+have|available|in\s+stock|"
        r"out\s+of\s+stock|can\s+i\s+get|do\s+you\s+serve|do\s+you\s+sell|"
        r"is\s+.+\s+on\s+the\s+menu|do\s+you\s+carry)\b",
    ]),
    # ── VIEW MENU ────────────────────────────────────────────────────────────
    ("VIEW_MENU", [
        r"\b(menu|show\s+menu|display\s+menu|what\s+dishes|"
        r"what\s+do\s+you\s+(have|serve|offer)|see\s+menu|open\s+menu|"
        r"food\s+items?|what.?s\s+on|browse\s+menu|all\s+dishes|"
        r"full\s+menu|see\s+the\s+options|khaana\s+dikhao|menu\s+dikhao|"
        r"show\s+me\s+the\s+menu|what\s+can\s+i\s+eat|what.?s\s+available|"
        r"show\s+all\s+items|list\s+dishes|list\s+menu|veg\s+menu|nonveg\s+menu)\b",
    ]),
    # ── CREATE ORDER (broadest — lowest priority) ────────────────────────────
    ("CREATE_ORDER", [
        r"\b(create|place|make|get\s+me|i\s+want|i\s+need|give\s+me|"
        r"order|i.?d\s+like|bring\s+me|add|i.?ll\s+have|i.?ll\s+take|"
        r"set\s+me\s+up\s+with|can\s+i\s+get|get\s+us|we.?d\s+like|"
        r"want\s+to\s+order|let\s+me\s+have|one\s+\w+\s+please|"
        r"mangao|lao|de\s+do|chahiye|kavali|beku|kodi|"
        r"i.?ll\s+go\s+with|i.?ll\s+start\s+with|start\s+with|"
        r"begin\s+with|let.?s\s+order|i\s+would\s+like)\b",
    ]),
]


def _detect_english_intent(text: str) -> str:
    t = text.lower()
    for intent, patterns in _INTENTS:
        for pat in patterns:
            if re.search(pat, t, re.IGNORECASE):
                return intent
    # Fallback: bare order_id reference → TRACK
    if re.search(r"\border(?:\s+id)?\s*\d+\b", t):
        return "TRACK_ORDER"
    return "UNKNOWN"


# ══════════════════════════════════════════════════════════════════════════════
#  ENTITY EXTRACTION
# ══════════════════════════════════════════════════════════════════════════════

_STOP_NOUNS = {
    "order", "orders", "item", "items", "dish", "dishes", "food",
    "thing", "stuff", "id", "number", "no", "something", "bit",
    "lot", "some", "please", "today", "now", "quickly",
    "my", "to", "cart", "the", "this", "that", "it", "me",
    "want", "need", "have", "get", "put", "add",
}

def _extract_order_id(text: str):
    m = re.search(r"(?:order\s+(?:id\s+|#\s*)?|#\s*)(\d+)", text, re.IGNORECASE)
    if m:
        return int(m.group(1))
    for tok in re.findall(r"\b(\d{3,})\b", text):
        return int(tok)
    return None


def _extract_single_quantity(text: str):
    """Extract the first standalone quantity (not part of an order_id)."""
    for tok in re.findall(r"\b(\d+)\b", text):
        val = int(tok)
        if val < 100:
            return val
    return None


def _extract_dish_name(text: str, known_dishes: list[str] | None = None) -> str:
    """
    Try to extract a dish name from the input.
    1. Exact match against known_dishes (if provided)
    2. spaCy NOUN chunks (if available)
    3. Regex fallback: words after quantity words
    """
    t = text.lower().strip()

    # 1. Exact known-dish match
    if known_dishes:
        for dish in sorted(known_dishes, key=len, reverse=True):
            if dish.lower() in t:
                return dish

    # 2. spaCy noun chunks
    if _nlp:
        doc = _nlp(t)
        nouns = [chunk.text for chunk in doc.noun_chunks
                 if chunk.text not in _STOP_NOUNS and len(chunk.text) > 2]
        if nouns:
            return nouns[0]

    # 3. Regex: extract words after a digit or quantity word
    m = re.search(
        r"(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|"
        r"a|an|some)\s+([\w\s]+?)(?:\s+(?:from|to|please|for|with|and|in)\b|$)",
        t, re.IGNORECASE
    )
    if m:
        candidate = m.group(1).strip()
        # Remove stop words from the start
        words = candidate.split()
        while words and words[0].lower() in _STOP_NOUNS:
            words.pop(0)
        # Remove trailing punctuation from last word
        if words:
            words[-1] = re.sub(r"[.,!?]+$", "", words[-1])
            return " ".join(words)

    return ""


def _extract_replacement(text: str) -> tuple[str, str]:
    """
    Extract (from_dish, to_dish) for REPLACE/SWAP-type commands.
    Handles: "replace X with Y", "swap X for Y", "change X to Y", "instead of X get Y"
    """
    patterns = [
        r"(?:replace|swap|change|switch)\s+([\w\s]+?)\s+(?:with|for|to)\s+([\w\s]+?)(?:\s+please|$)",
        r"instead\s+of\s+([\w\s]+?)\s+(?:get|give me|i want)\s+([\w\s]+?)(?:\s+please|$)",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            return m.group(1).strip(), m.group(2).strip()
    return "", ""


def _extract_qty_change(text: str) -> tuple[str, int]:
    """
    Extract (dish_name, new_qty) for qty-update commands.
    Handles: "change biryani to 3", "make it 2", "set qty to 4", etc.
    """
    # "change <dish> quantity to N" / "change <dish> to N"
    m = re.search(
        r"(?:change|update|set|make)\s+([\w\s]+?)\s+(?:quantity\s+)?(?:to|as)\s+(\d+)",
        text, re.IGNORECASE
    )
    if m:
        return m.group(1).strip(), int(m.group(2))
    # "make it N" / "make that N"
    m = re.search(r"make\s+(?:it|that)\s+(\d+)", text, re.IGNORECASE)
    if m:
        return "", int(m.group(1))
    return "", 0


# ══════════════════════════════════════════════════════════════════════════════
#  MULTI-ITEM EXTRACTION
# ══════════════════════════════════════════════════════════════════════════════

def _extract_multi_items(text: str) -> list:
    """
    Extract multiple items from commands like:
      "order biryani and naan"
      "get 2 biryanis and 1 naan"
    Returns list of {dish_name, qty} or empty list if none found.
    """
    parts = re.split(r"\band\b|,|\bplus\b|\balso\b", text, flags=re.IGNORECASE)
    if len(parts) < 2:
        return []
    items = []
    for part in parts:
        part = part.strip()
        m = re.search(
            r"(?:(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+)?([a-z][a-z\s]+?)(?:\s+(?:please|from|with|for))?$",
            part, re.IGNORECASE
        )
        if m:
            raw_qty = m.group(1)
            dish_candidate = m.group(2).strip().rstrip(".,!")
            if dish_candidate.lower() in _STOP_NOUNS:
                continue
            qty = _WORD_NUM_MAP.get(raw_qty.lower(), raw_qty) if raw_qty else "1"
            try:
                qty = int(qty)
            except (ValueError, TypeError):
                qty = 1
            if dish_candidate:
                items.append({"dish_name": dish_candidate, "qty": qty})
    return items if len(items) >= 2 else []


# ══════════════════════════════════════════════════════════════════════════════
#  MAIN ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

def process_command(raw_text: str, language: str | None = None,
                    lang: str | None = None,
                    known_dishes: list[str] | None = None) -> dict:
    """
    Process a user command (voice or text).
    Returns a dict with: intent, entities, dish, quantity, order_id,
    from_dish, to_dish, normalized text.

    v4: Integrates language_normalizer.normalize_text() for multilingual
    preprocessing BEFORE intent detection.

    language / lang: optional language hint ('en', 'hi', 'te', 'kn').
    Both param names accepted for backward compatibility.
    """
    # Accept both 'language' and 'lang' parameter names
    lang_hint = language or lang

    if not raw_text or not raw_text.strip():
        return {
            "intent": "UNKNOWN", "raw": raw_text, "normalized": "",
            "entities": {"items": [], "quantity": None, "item_name": ""},
            "confidence": 0.0,
        }

    # ── Step 1: Detect multilingual intent from RAW text (before any stripping) ──
    # This must happen first so native-script intent words are detected
    intent = _detect_multilingual_intent(raw_text)

    # ── Step 2: Run language_normalizer for full normalization pipeline ────────
    # Normalizes dish names, numbers, strips non-ASCII after transliteration
    try:
        norm_result = _normalize_multilingual(raw_text, lang_hint=lang_hint)
        text_normalized = norm_result["normalized"]
        detected_lang   = norm_result.get("language", lang_hint or "en")
    except Exception as e:
        logger.warning(f"[NLP] Language normalizer failed: {e}")
        text_normalized = raw_text
        detected_lang   = lang_hint or "en"

    # ── Step 3: Also run internal transliteration (for any missed script words) ─
    text_trans = _transliterate_native(raw_text)
    text_trans = _normalize_numbers(text_trans)
    text_ascii = re.sub(r"[^\x00-\x7F]+", " ", text_trans).strip()

    # Merge: prefer normalized result from language_normalizer if it has content
    if text_normalized and len(text_normalized) > 1:
        working_text = text_normalized
    else:
        working_text = text_ascii

    # ── Step 4: If multilingual intent wasn't found, fall back to English NLP ──
    if not intent:
        intent = _detect_english_intent(working_text if working_text else raw_text)

    # ── Step 5: Extract entities from working (normalized) text ───────────────
    order_id  = _extract_order_id(working_text)
    quantity  = _extract_single_quantity(working_text)
    dish      = _extract_dish_name(working_text, known_dishes)
    from_dish, to_dish = _extract_replacement(working_text)
    chg_dish, chg_qty  = _extract_qty_change(working_text)

    if chg_dish and not dish:
        dish = chg_dish
    if chg_qty and not quantity:
        quantity = chg_qty

    # ── Step 6: Multi-item extraction ("biryani and naan") ────────────────────
    multi_items = _extract_multi_items(working_text)
    if not multi_items and dish:
        multi_items = [{"dish_name": dish, "qty": quantity or 1}]

    # Backward-compatible items list (uses "dish" key for legacy paths)
    items_legacy = [{"dish": dish, "qty": quantity or 1}] if dish else []

    return {
        "intent":      intent,
        "dish":        dish,
        "quantity":    quantity or 1,
        "order_id":    order_id,
        "from_dish":   from_dish,
        "to_dish":     to_dish,
        "raw":         raw_text,
        "normalized":  working_text,
        "language":    detected_lang,
        "confidence":  0.9 if intent != "UNKNOWN" else 0.1,
        # Structured entities dict – used by order_executor
        "entities": {
            "items":     multi_items,   # [{dish_name, qty}, ...]
            "quantity":  quantity or 1,
            "dish":      dish,
            "item_name": dish,          # alias used by executor
            "order_id":  order_id,
            "from_dish": from_dish,
            "to_dish":   to_dish,
        },
    }
