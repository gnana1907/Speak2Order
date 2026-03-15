"""
Speak2Order v3 – Response Generator Module
Builds user-facing response messages.
"""


def generate_response(result: dict, intent: str) -> str:
    """
    Build a friendly response string from an operation result dict.
    """
    if not result.get("success"):
        return f"\u26a0\ufe0f {result.get('message', 'Something went wrong. Please try again.')}"

    msg = result.get("message", "")

    intent_emoji = {
        "CREATE_ORDER": "\u2705",
        "TRACK_ORDER":  "\ud83d\udd0d",
        "MODIFY_ORDER": "\u270f\ufe0f",
        "CANCEL_ORDER": "\u274c",
    }.get(intent, "\u2139\ufe0f")

    return f"{intent_emoji} {msg}"


def generate_error_response(error: str) -> str:
    return f"\u26a0\ufe0f {error}"


def generate_unknown_intent_response(text: str = "") -> str:
    """
    Fix 5: Friendly error shown when speech/text cannot be understood.
    Always offers to show the menu as the primary recovery action.
    """
    return (
        "\ud83e\udd14 I couldn't understand that. Would you like to see the menu?\n\n"
        "Here are some things you can try:\n"
        "\u2022 \ud83d\udccb **\"Show menu\"** \u2014 browse all dishes\n"
        "\u2022 \ud83d\uded2 **\"Order 2 chicken biryani\"** \u2014 add items to cart\n"
        "\u2022 \ud83c\udff7\ufe0f **\"Show offers\"** \u2014 view today's deals\n"
        "\u2022 \ud83d\udd0d **\"Track order 101\"** \u2014 check order status\n"
        "\u2022 \u2705 **\"Confirm\"** \u2014 place your pending order\n\n"
        "You can also speak in **Hindi, Telugu, or Kannada**!"
    )
