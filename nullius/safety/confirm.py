"""Safety confirmation for dangerous operations."""

from __future__ import annotations

from ..ai.base import Action

# Keywords that indicate potentially dangerous actions
DANGEROUS_KEYWORDS = [
    "delete", "remove", "trash", "erase",
    "send", "submit", "post", "publish",
    "pay", "purchase", "buy", "transfer",
    "format", "reset", "wipe",
    "quit", "shutdown", "restart",
    "install", "uninstall",
]


SAFE_CONTEXTS = [
    "calculator", "计算器", "clear",
]


def is_dangerous(action: Action) -> bool:
    """Check if an action might be dangerous."""
    # click_element within an app UI is generally safe (e.g., calculator buttons)
    if action.type == "click_element":
        return False

    text = (action.text or "").lower() + " " + action.reason.lower()

    # Skip if context suggests a safe operation
    if any(ctx in text for ctx in SAFE_CONTEXTS):
        return False

    return any(keyword in text for keyword in DANGEROUS_KEYWORDS)


def confirm_action(action: Action) -> bool:
    """Ask the user to confirm a dangerous action.

    Returns True if the user confirms, False otherwise.
    """
    print(f"\n⚠️  Potentially dangerous action detected:")
    print(f"   {action}")
    response = input("   Proceed? [y/N] ").strip().lower()
    return response in ("y", "yes")
