"""Quick NLP unit test script."""
import sys
sys.path.insert(0, ".")
from modules.nlp_processor import process_command

tests = [
    "Create order for 2 pizzas",
    "Track order 101",
    "Update order 101 quantity to 3",
    "Cancel order 101",
    "I need 5 burgers",
    "What is the status of order 202",
]

all_passed = True
for t in tests:
    r = process_command(t)
    status = "✓" if r["intent"] != "UNKNOWN" else "✗ UNKNOWN"
    if r["intent"] == "UNKNOWN":
        all_passed = False
    print(f"{status}  {t!r}")
    print(f"     Intent: {r['intent']}  |  Entities: {r['entities']}")
    print()

print("=" * 60)
print("All tests passed!" if all_passed else "Some intents were UNKNOWN!")
