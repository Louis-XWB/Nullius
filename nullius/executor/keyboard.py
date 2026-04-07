"""Keyboard control using macOS Quartz CGEvent API."""

import time

import Quartz

# Common key code mappings (macOS virtual key codes)
KEY_CODES: dict[str, int] = {
    "return": 0x24,
    "enter": 0x24,
    "tab": 0x30,
    "space": 0x31,
    "delete": 0x33,
    "backspace": 0x33,
    "escape": 0x35,
    "esc": 0x35,
    "command": 0x37,
    "cmd": 0x37,
    "shift": 0x38,
    "capslock": 0x39,
    "option": 0x3A,
    "alt": 0x3A,
    "control": 0x3B,
    "ctrl": 0x3B,
    "f1": 0x7A,
    "f2": 0x78,
    "f3": 0x63,
    "f4": 0x76,
    "f5": 0x60,
    "f6": 0x61,
    "f7": 0x62,
    "f8": 0x64,
    "f9": 0x65,
    "f10": 0x6D,
    "f11": 0x67,
    "f12": 0x6F,
    "up": 0x7E,
    "down": 0x7D,
    "left": 0x7B,
    "right": 0x7C,
    "home": 0x73,
    "end": 0x77,
    "pageup": 0x74,
    "pagedown": 0x79,
    # Letters
    "a": 0x00, "b": 0x0B, "c": 0x08, "d": 0x02, "e": 0x0E,
    "f": 0x03, "g": 0x05, "h": 0x04, "i": 0x22, "j": 0x26,
    "k": 0x28, "l": 0x25, "m": 0x2E, "n": 0x2D, "o": 0x1F,
    "p": 0x23, "q": 0x0C, "r": 0x0F, "s": 0x01, "t": 0x11,
    "u": 0x20, "v": 0x09, "w": 0x0D, "x": 0x07, "y": 0x10,
    "z": 0x06,
    # Numbers
    "0": 0x1D, "1": 0x12, "2": 0x13, "3": 0x14, "4": 0x15,
    "5": 0x17, "6": 0x16, "7": 0x1A, "8": 0x1C, "9": 0x19,
}

MODIFIER_FLAGS: dict[str, int] = {
    "command": Quartz.kCGEventFlagMaskCommand,
    "cmd": Quartz.kCGEventFlagMaskCommand,
    "shift": Quartz.kCGEventFlagMaskShift,
    "option": Quartz.kCGEventFlagMaskAlternate,
    "alt": Quartz.kCGEventFlagMaskAlternate,
    "control": Quartz.kCGEventFlagMaskControl,
    "ctrl": Quartz.kCGEventFlagMaskControl,
}


def press_key(key: str, modifiers: list[str] | None = None) -> None:
    """Press a single key with optional modifiers.

    Args:
        key: Key name (e.g., 'a', 'return', 'f5')
        modifiers: List of modifier names (e.g., ['cmd', 'shift'])
    """
    key_lower = key.lower()
    key_code = KEY_CODES.get(key_lower)
    if key_code is None:
        raise ValueError(f"Unknown key: {key}")

    flags = 0
    for mod in (modifiers or []):
        flag = MODIFIER_FLAGS.get(mod.lower())
        if flag is None:
            raise ValueError(f"Unknown modifier: {mod}")
        flags |= flag

    down = Quartz.CGEventCreateKeyboardEvent(None, key_code, True)
    up = Quartz.CGEventCreateKeyboardEvent(None, key_code, False)

    if flags:
        Quartz.CGEventSetFlags(down, flags)
        Quartz.CGEventSetFlags(up, flags)

    Quartz.CGEventPost(Quartz.kCGHIDEventTap, down)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, up)
    time.sleep(0.05)


def type_text(text: str, interval: float = 0.03) -> None:
    """Type a string of text character by character using CGEvent.

    Uses CGEventKeyboardSetUnicodeString for reliable Unicode input.
    """
    for char in text:
        down = Quartz.CGEventCreateKeyboardEvent(None, 0, True)
        up = Quartz.CGEventCreateKeyboardEvent(None, 0, False)
        Quartz.CGEventKeyboardSetUnicodeString(down, len(char), char)
        Quartz.CGEventKeyboardSetUnicodeString(up, len(char), char)
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, down)
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, up)
        time.sleep(interval)


def hotkey(*keys: str) -> None:
    """Press a keyboard shortcut (e.g., hotkey('cmd', 'c') for Cmd+C).

    The last key is the main key, all others are modifiers.
    """
    if len(keys) < 2:
        raise ValueError("hotkey requires at least 2 keys (modifier + key)")

    modifiers = list(keys[:-1])
    key = keys[-1]
    press_key(key, modifiers)
