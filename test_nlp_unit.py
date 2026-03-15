# -*- coding: utf-8 -*-
"""Quick unit test for NLP native-script processing."""
import sys
sys.stdout.reconfigure(encoding="utf-8")
from modules.nlp_processor import process_command

tests = [
    ("\u0926\u094b \u092c\u093f\u0930\u092f\u093e\u0928\u0940 \u0911\u0930\u094d\u0921\u0930 \u0915\u0930\u094b", "hi", "Hindi do biryani"),
    ("\u0c30\u0c46\u0c02\u0c21\u0c41 \u0c2c\u0c3f\u0c30\u0c4d\u0c2f\u0c3e\u0c28\u0c40\u0c32\u0c41 \u0c06\u0c30\u0c4d\u0c21\u0c30\u0c4d \u0c1a\u0c47\u0c2f\u0c02\u0c21\u0c3f", "te", "Telugu 2 biryanis"),
    ("\u0c86\u0cb0\u0ccd\u0ca1\u0cb0\u0ccd \u0cae\u0cbe\u0ca1\u0cbf \u0cac\u0cbf\u0cb0\u0cbf\u0caf\u0cbe\u0ca8\u0cbf", "kn", "Kannada biryani"),
    ("menu dikhao", "hi", "Hindi romanised menu"),
]
PASS = FAIL = 0
for text, lang, label in tests:
    r = process_command(text, lang)
    items = r["entities"]["items"]
    qty = r["entities"]["quantity"]
    intent = r["intent"]
    ok = (intent in ("CREATE_ORDER", "VIEW_MENU"))
    OK = "\u2705" if ok else "\u274c"
    if ok: PASS += 1
    else: FAIL += 1
    print(f"{OK} [{label}] intent={intent} items={items} qty={qty}")

print(f"\nPassed: {PASS}  Failed: {FAIL}")
sys.exit(FAIL)
