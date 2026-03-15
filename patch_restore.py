"""
Full restore of nlp_processor.py structure.
Inserts the missing Telugu and Kannada data maps, and renames
_HINDI_NATIVE_INTENTS = [  (which was accidentally replaced by _INTENTS = [)
back to the proper structure.
"""
import pathlib, sys

NLP = pathlib.Path("modules/nlp_processor.py")
c   = NLP.read_text(encoding="utf-8")

# The patch_intents.py accidentally introduced _INTENTS where _HINDI_NATIVE_INTENTS was.
# The entire block between line ~129 (old _HINDI_NATIVE_INTENTS) and
# line ~240 (after old _INTENTS]) was consumed.
# 
# We need to INSERT: _HINDI_NATIVE_INTENTS, Telugu section, Kannada section
# and then have _INTENTS properly follow.
#
# Strategy: find the broken "_INTENTS = [" that should be _HINDI_NATIVE_INTENTS,
# and insert the full replacement.

BROKEN_MARKER = "# Hindi Devanagari — intent keywords (substring match against raw text)\r\n_INTENTS = [\r\n    # ── CONFIRM"

if BROKEN_MARKER not in c:
    # Try without \r
    BROKEN_MARKER = "# Hindi Devanagari — intent keywords (substring match against raw text)\n_INTENTS = [\n    # ── CONFIRM"

if BROKEN_MARKER not in c:
    print("ERROR: Could not find broken marker. Dumping lines 128-135:")
    lines = c.splitlines()
    for i,l in enumerate(lines[127:135], 128): print(f"  {i}: {repr(l[:80])}")
    sys.exit(1)

print("Found broken section, replacing...")

# The HUGE replacement: restore Hindi native intents table, add Telugu + Kannada data,
# then add correct _INTENTS
INSERT = """\
# Hindi Devanagari \u2014 intent keywords (substring match against raw text)
_HINDI_NATIVE_INTENTS = [
    ("\u0911\u0930\u094d\u0921\u0930 \u0915\u0930\u094b|\u092e\u0902\u0917\u093e\u0913|\u0932\u093e\u0913|\u0926\u093f\u0932\u093e\u0913",            "CREATE_ORDER"),
    ("\u0911\u0930\u094d\u0921\u0930 \u091c\u094b\u0921\u093c\u094b|\u091c\u094b\u0921\u093c\u0928\u093e|\u0936\u093e\u092e\u093f\u0932 \u0915\u0930\u094b",         "ADD_TO_CART"),
    ("\u092e\u0947\u0928\u0942 \u0926\u093f\u0916\u093e\u0913|\u0916\u093e\u0928\u093e \u0926\u093f\u0916\u093e\u0913",                  "VIEW_MENU"),
    ("\u0911\u092b\u0930 \u0926\u093f\u0916\u093e\u0913|\u0921\u093f\u0938\u094d\u0915\u093e\u0909\u0902\u091f",                   "VIEW_OFFERS"),
    ("\u091f\u094d\u0930\u0948\u0915 \u0915\u0930\u094b|\u0911\u0930\u094d\u0921\u0930 \u0915\u0939\u093e\u0901 \u0939\u0948",               "TRACK_ORDER"),
    ("\u0915\u0948\u0902\u0938\u0947\u0932 \u0915\u0930\u094b|\u0930\u0926\u094d\u0926 \u0915\u0930\u094b",                     "CANCEL_ORDER"),
    ("\u0939\u093e\u0901|\u0920\u0940\u0915 \u0939\u0948|\u0915\u0928\u094d\u092b\u0930\u094d\u092e \u0915\u0930\u094b",                  "CONFIRM_ORDER"),
    ("\u0915\u093e\u0930\u094d\u091f \u0926\u093f\u0916\u093e\u0913|\u092e\u0947\u0930\u093e \u0911\u0930\u094d\u0921\u0930 \u0926\u093f\u0916\u093e\u0913",           "VIEW_CART"),
    ("\u0938\u0941\u091d\u093e\u0935 \u0926\u094b|\u0915\u094d\u092f\u093e \u0916\u093e\u090a\u0902",                      "RECOMMEND"),
]

# \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500 TELUGU \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500

# Romanised Telugu
_TELUGU_MAP = [
    (r"\\border\\s+cheyyi\\b|\\bbhoji\\s+order\\b|\\bkavali\\b|\\bivvu\\b",          "CREATE_ORDER"),
    (r"\\bcheyyi\\s+add\\b|\\bjodiyinchu\\b|\\bkalipi\\b",                        "ADD_TO_CART"),
    (r"\\btrack\\s+cheyyi\\b|\\bela\\s+undi\\b|\\bstatus\\s+cheppu\\b",             "TRACK_ORDER"),
    (r"\\bcancel\\s+cheyyi\\b|\\bpokku\\b",                                      "CANCEL_ORDER"),
    (r"\\bmenu\\s+chupinchu\\b|\\bdishes\\s+chupinchu\\b",                        "VIEW_MENU"),
    (r"\\boffers?\\s+chupinchu\\b|\\bdiscounts?\\s+emi\\b",                       "VIEW_OFFERS"),
    (r"\\brecommend\\s+cheyyi\\b|\\bsuggest\\s+cheyyi\\b",                        "RECOMMEND"),
    (r"\\bmodify\\s+cheyyi\\b|\\bchange\\s+cheyyi\\b|\\bupdate\\s+cheyyi\\b",        "MODIFY_ORDER"),
    (r"\\bconfirm\\s+cheyyi\\b|\\bhau\\b|\\bsari\\b",                              "CONFIRM_ORDER"),
    (r"\\bprevious\\s+orders?\\b|\\bchestari\\s+orders?\\b",                      "ORDER_HISTORY"),
]

# Telugu native script \u2014 number words
_TELUGU_NUMS = {
    "\u0c12\u0c15": "1",  "\u0c12\u0c15\u0c1f\u0c3f": "1",
    "\u0c30\u0c46\u0c02\u0c21\u0c41": "2",  "\u0c2e\u0c42\u0c21\u0c41": "3",  "\u0c28\u0c3e\u0c32\u0c41\u0c17\u0c41": "4",
    "\u0c05\u0c2f\u0c3f\u0c26\u0c41": "5", "\u0c06\u0c30\u0c41": "6",   "\u0c0f\u0c21\u0c41": "7",
    "\u0c0e\u0c28\u0c3f\u0c2e\u0c3f\u0c26\u0c3f": "8", "\u0c24\u0c4a\u0c2e\u0c4d\u0c2e\u0c3f\u0c26\u0c3f": "9", "\u0c2a\u0c26\u0c3f": "10",
}

# Telugu native script \u2014 dish names
_TELUGU_DISH_MAP = {
    "\u0c2c\u0c3f\u0c30\u0c4d\u0c2f\u0c3e\u0c28\u0c40": "biryani",  "\u0c2c\u0c3f\u0c30\u0c3f\u0c2f\u0c3e\u0c28\u0c40": "biryani",  "\u0c2c\u0c3f\u0c30\u0c4d\u0c2f\u0c3e\u0c28\u0c3f": "biryani",
    "\u0c1a\u0c3f\u0c15\u0c46\u0c28\u0c4d": "chicken",    "\u0c2a\u0c28\u0c40\u0c30\u0c4d": "paneer",
    "\u0c28\u0c3e\u0c28\u0c4d": "naan",          "\u0c30\u0c4a\u0c1f\u0c4d\u0c1f\u0c46": "roti",
    "\u0c05\u0c28\u0c4d\u0c28\u0c02": "rice",         "\u0c2a\u0c3f\u0c1c\u0c4d\u0c1c\u0c3e": "pizza",
    "\u0c1a\u0c3f\u0c15\u0c46\u0c28\u0c4d \u0c15\u0c30\u0c4d\u0c30\u0c40": "chicken curry",
}

# Telugu native script \u2014 intent keywords
_TELUGU_NATIVE_INTENTS = {
    "\u0c06\u0c30\u0c4d\u0c21\u0c30\u0c4d":      "CREATE_ORDER",
    "\u0c1a\u0c47\u0c2f\u0c3e\u0c32\u0c3f":     "CREATE_ORDER",
    "\u0c1a\u0c47\u0c2f\u0c02\u0c21\u0c3f":     "CREATE_ORDER",
    "\u0c2e\u0c46\u0c28\u0c42":        "VIEW_MENU",
    "\u0c1a\u0c42\u0c2a\u0c3f\u0c02\u0c1a\u0c41":    "VIEW_MENU",
    "\u0c06\u0c2b\u0c30\u0c4d\u0c32\u0c41":     "VIEW_OFFERS",
    "\u0c15\u0c28\u0c4d\u0c2b\u0c30\u0c4d\u0c2e\u0c4d":   "CONFIRM_ORDER",
    "\u0c1a\u0c47\u0c30\u0c4d\u0c1a\u0c3f":       "ADD_TO_CART",
    "\u0c1c\u0c4b\u0c21\u0c3f\u0c02\u0c1a\u0c41":     "ADD_TO_CART",
    "\u0c1f\u0c4d\u0c30\u0c3e\u0c15\u0c4d":      "TRACK_ORDER",
    "\u0c15\u0c4d\u0c2f\u0c3e\u0c28\u0c4d\u0c38\u0c3f\u0c32\u0c4d": "CANCEL_ORDER",
}

# \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500 KANNADA \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500

# Romanised Kannada
_KANNADA_MAP = [
    (r"\\border\\s+madi\\b|\\bbeku\\b|\\bkodi\\b",                           "CREATE_ORDER"),
    (r"\\bseris\\b|\\bseri\\s+madi\\b|\\bjodisi\\b",                         "ADD_TO_CART"),
    (r"\\btrack\\s+madi\\b|\\bstatus\\s+heli\\b",                           "TRACK_ORDER"),
    (r"\\bcancel\\s+madi\\b|\\bbedam\\b",                                   "CANCEL_ORDER"),
    (r"\\bmenu\\s+thumbisi\\b|\\bmenu\\s+tori\\b|\\bdishes?\\s+tori\\b",        "VIEW_MENU"),
    (r"\\boffers?\\s+tori\\b|\\bdiscounts?\\s+enu\\b",                       "VIEW_OFFERS"),
    (r"\\brecommend\\s+madi\\b|\\bsuggest\\s+madi\\b",                       "RECOMMEND"),
    (r"\\bconfirm\\s+madi\\b|\\bhau\\b|\\bsari\\b|\\boxtu\\b",                 "CONFIRM_ORDER"),
    (r"\\bhistory\\s+tori\\b",                                             "ORDER_HISTORY"),
]

# Kannada native script \u2014 number words
_KANNADA_NUMS = {
    "\u0c92\u0c82\u0ca6\u0cc1": "1",  "\u0c8e\u0cb0\u0ca1\u0cc1": "2",
    "\u0cae\u0cc2\u0cb0\u0cc1": "3",  "\u0ca8\u0cbe\u0cb2\u0c95\u0cc1": "4",
    "\u0c90\u0ca6\u0cc1": "5",   "\u0cbe\u0cb0\u0cc1": "6",
    "\u0c8f\u0cb3\u0cc1": "7",   "\u0cc6\u0c82\u0c9f\u0cc1": "8",
    "\u0c92\u0c82\u0cad\u0ca4\u0ccd\u0ca4\u0cc1": "9", "\u0cb9\u0ca4\u0ccd\u0ca4\u0cc1": "10",
}

# Kannada native script \u2014 dish names
_KANNADA_DISH_MAP = {
    "\u0cac\u0cbf\u0cb0\u0cbf\u0caf\u0cbe\u0ca8\u0cbf": "biryani", "\u0cac\u0cbf\u0cb0\u0cbf\u0caf\u0cbe\u0ca8\u0cbf": "biryani",
    "\u0c9a\u0cbf\u0c95\u0ca8\u0ccd": "chicken",  "\u0caa\u0ca8\u0cc0\u0cb0\u0ccd": "paneer",
    "\u0ca8\u0cbe\u0ca8\u0ccd": "naan",       "\u0cb0\u0cca\u0c9f\u0ccd\u0c9f\u0cbf": "roti",
    "\u0c85\u0ca8\u0ccd\u0ca8": "rice",        "\u0caa\u0cbf\u0c9c\u0ccd\u0c9c\u0cbe": "pizza",
}

# Kannada native script \u2014 intent keywords
_KANNADA_NATIVE_INTENTS = {
    "\u0c86\u0cb0\u0ccd\u0ca1\u0cb0\u0ccd":  "CREATE_ORDER",
    "\u0cac\u0cc7\u0c95\u0cc1":    "CREATE_ORDER",
    "\u0cae\u0cc6\u0ca8\u0cc1":    "VIEW_MENU",
    "\u0c86\u0cab\u0cb0\u0ccd":    "VIEW_OFFERS",
    "\u0c95\u0ca8\u0ccd\u0cab\u0cb0\u0ccd\u0cae\u0ccd": "CONFIRM_ORDER",
    "\u0cb8\u0cc7\u0cb0\u0cbf\u0cb8\u0cbf":  "ADD_TO_CART",
    "\u0c9f\u0ccd\u0cb0\u0ccd\u0caf\u0cbe\u0c95\u0ccd": "TRACK_ORDER",
    "\u0c95\u0ccd\u0caf\u0cbe\u0ca8\u0ccd\u0cb8\u0cbf\u0cb2\u0ccd": "CANCEL_ORDER",
}

"""

# Find the broken insertion point and do the replacement
c_new = c.replace(BROKEN_MARKER, INSERT + "# \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500 ENGLISH INTENTS \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\n_INTENTS = [\n    # \u2500\u2500 CONFIRM")
NLP.write_text(c_new, encoding="utf-8")
print(f"Done! File size: {NLP.stat().st_size} bytes")
