"""
Patch nlp_processor.py _INTENTS with massively expanded training phrases.
Adds: qty changes, modify/edit/swap, confirm synonyms, cancel synonyms, add-to-cart variants.
"""
import pathlib

NLP = pathlib.Path("modules/nlp_processor.py")
c   = NLP.read_text(encoding="utf-8")

START = "_INTENTS = ["
END   = "]\n\ndef _detect_english_intent"

s = c.find(START)
e = c.find(END)
assert s != -1 and e != -1, "Markers not found"

NEW_INTENTS = '''_INTENTS = [
    # ── CONFIRM ──────────────────────────────────────────────────────────────
    ("CONFIRM_ORDER",     [
        r"\\b(confirm|yes|place\\s+it|go\\s+ahead|ok\\s+done|yes\\s+please|proceed|"
        r"book\\s+it|done|finalize|finalise|lock\\s+it\\s+in|submit|yep|yup|"
        r"sure|sure\\s+thing|alright|sounds\\s+good|place\\s+my\\s+order|"
        r"place\\s+the\\s+order|that.s\\s+it|confirmed|order\\s+now|"
        r"haan|ha|bilkul|theek\\s+hai|sahi\\s+hai|yes\\s+confirm|"
        r"confirm\\s+order|ok\\s+confirm|okay\\s+place)\\b",
    ]),
    # ── CANCEL / DISCARD ──────────────────────────────────────────────────────
    ("CANCEL_ORDER",      [
        r"\\b(cancel|remove|delete|stop|abort|drop|discard|"
        r"never\\s*mind|don.t\\s+want|no\\s+thanks|scrap\\s+it|"
        r"forget\\s+it|clear\\s+cart|empty\\s+my\\s+cart|start\\s+over|"
        r"cancel\\s+karo|band\\s+karo|rokho|nahin|nahi|"
        r"cancel\\s+my\\s+order|remove\\s+everything|clear\\s+my\\s+order)\\b",
    ]),
    # ── REPEAT ───────────────────────────────────────────────────────────────
    ("REPEAT_ORDER",      [
        r"\\b(repeat|same\\s+as\\s+(before|yesterday|last|previous|last\\s+time)|"
        r"order\\s+again|reorder|re-order|same\\s+thing|get\\s+me\\s+the\\s+same)\\b",
    ]),
    # ── ORDER HISTORY ─────────────────────────────────────────────────────────
    ("ORDER_HISTORY",     [
        r"\\b(previous\\s+orders?|my\\s+orders\\b|order\\s+history|past\\s+orders?|"
        r"what\\s+did\\s+i\\s+order|show\\s+orders|recent\\s+orders?|order\\s+list)\\b",
    ]),
    # ── VIEW CART ─────────────────────────────────────────────────────────────
    ("VIEW_CART",         [
        r"\\b(view\\s+cart|show\\s+cart|my\\s+cart|see\\s+cart|cart\\s+summary|"
        r"what.?s\\s+in\\s+my\\s+cart|current\\s+order|cart\\s+check|"
        r"check\\s+my\\s+cart|show\\s+my\\s+order|what\\s+i\\s+ordered)\\b",
    ]),
    # ── MODIFY / EDIT / QTY CHANGE ────────────────────────────────────────────
    ("MODIFY_ORDER",      [
        # Core modify verbs
        r"\\b(update|modify|change|edit|increase|reduce|decrease|"
        r"replace|alter|adjust|switch|swap|set|bump\\s+(up|down)|"
        r"scale\\s+(up|down))\\b",
        # Specific qty patterns
        r"\\bchange\\s+\\w+\\s+quantity\\s+to\\b",
        r"\\bmake\\s+it\\s+\\d+\\b",
        r"\\bmake\\s+that\\s+\\d+\\b",
        r"\\bset\\s+(qty|quantity)\\s+(to|as)\\b",
        r"\\bi\\s+want\\s+\\d+\\s+(more|less)\\b",
        r"\\bmore\\s+(biryani|chicken|paneer|naan|curry|rice|dosa|idli|paratha)\\b",
        r"\\bless\\s+(biryani|chicken|paneer|naan|curry|rice|dosa|idli|paratha)\\b",
        r"\\bfewer\\b",
        r"\\binstead\\s+of\\b",
        r"\\b(one|two|three|four|five|six|seven|eight|nine|ten)\\s+instead\\b",
        # Remove-dish patterns
        r"\\b(remove|take\\s+off|take\\s+out|drop)\\s+\\w+\\s+from\\b",
    ]),
    # ── ADD TO CART ──────────────────────────────────────────────────────────
    ("ADD_TO_CART",       [
        r"\\badd\\s+.{1,40}?\\s+to\\s+(my\\s+)?(cart|order)\\b",
        r"\\balso\\s+(want|order|add|get)\\b",
        r"\\band\\s+(also\\s+)?add\\b",
        r"\\binclude\\s+.{1,30}?\\s+(in\\s+my\\s+order|too|also)\\b",
        r"\\bthrow\\s+in\\s+a?\\b",
        r"\\bget\\s+me\\s+more\\b",
        r"\\bwant\\s+(an?\\s+extra|another)\\b",
        r"\\bcan\\s+i\\s+also\\s+(get|have|add)\\b",
        r"\\bkuch\\s+aur\\b|\\bjodo\\b|\\baur\\s+dalo\\b",  # Hindi
    ]),
    # ── TRACK ────────────────────────────────────────────────────────────────
    ("TRACK_ORDER",       [
        r"\\b(track|status|where\\s+is|check\\s+order|order\\s+(status|update)|"
        r"find\\s+order|locate|how\\s+far|how\\s+long|when\\s+will|eta|"
        r"expected|delivery\\s+time|kahan\\s+hai|kab\\s+aayega)\\b",
    ]),
    # ── OFFERS ───────────────────────────────────────────────────────────────
    ("VIEW_OFFERS",       [
        r"\\b(offers?|discounts?|deals?|any\\s+deals?|today.?s\\s+offers?|"
        r"promotions?|coupon|voucher|savings?|cheap|cheaper|festive\\s+offers?)\\b",
    ]),
    # ── TOP PICKS ─────────────────────────────────────────────────────────────
    ("TOP_PICKS",         [
        r"\\b(top\\s+picks?|popular|trending|best\\s+dishes?|most\\s+ordered|"
        r"bestseller|what.?s\\s+hot|famous\\s+dishes?|chef.?s\\s+special)\\b",
    ]),
    # ── RECOMMEND ───────────────────────────────────────────────────────────
    ("RECOMMEND",         [
        r"\\b(recommend|suggest|what\\s+should\\s+i|help\\s+me\\s+choose|"
        r"any\\s+suggestions?|surprise\\s+me|don.?t\\s+know\\s+what|"
        r"what.?s\\s+good|what.?s\\s+nice|what.?s\\s+fresh|kya\\s+khaaon)\\b",
    ]),
    # ── AVAILABILITY ─────────────────────────────────────────────────────────
    ("CHECK_AVAILABILITY",[
        r"\\b(is\\s+.+\\s+available|do\\s+you\\s+have|available|in\\s+stock|"
        r"out\\s+of\\s+stock|can\\s+i\\s+get)\\b",
    ]),
    # ── VIEW MENU ────────────────────────────────────────────────────────────
    ("VIEW_MENU",         [
        r"\\b(menu|show\\s+menu|display\\s+menu|what\\s+dishes|"
        r"what\\s+do\\s+you\\s+(have|serve|offer)|see\\s+menu|open\\s+menu|"
        r"food\\s+items?|what.?s\\s+on|browse\\s+menu|all\\s+dishes|"
        r"full\\s+menu|see\\s+the\\s+options|khaana\\s+dikhao|menu\\s+dikhao)\\b",
    ]),
    # ── CREATE ORDER (broadest — lowest priority) ────────────────────────────
    ("CREATE_ORDER",      [
        r"\\b(create|place|make|get\\s+me|i\\s+want|i\\s+need|give\\s+me|"
        r"order|i.?d\\s+like|bring\\s+me|add|i.?ll\\s+have|i.?ll\\s+take|"
        r"set\\s+me\\s+up\\s+with|can\\s+i\\s+get|get\\s+us|we.?d\\s+like|"
        r"want\\s+to\\s+order|let\\s+me\\s+have|one\\s+\\w+\\s+please|"
        r"mangao|lao|de\\s+do|chahiye|kavali|beku|kodi)\\b",
    ]),
]'''

new_c = c[:s] + NEW_INTENTS + c[e:]
NLP.write_text(new_c, encoding="utf-8")
print(f"Patched! Lines in file: {new_c.count(chr(10))}")
