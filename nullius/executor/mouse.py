"""Mouse control using macOS Quartz CGEvent API."""

import time

import Quartz


def move(x: int, y: int) -> None:
    """Move the mouse cursor to (x, y)."""
    event = Quartz.CGEventCreateMouseEvent(
        None, Quartz.kCGEventMouseMoved, (x, y), Quartz.kCGMouseButtonLeft
    )
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, event)


def click(x: int, y: int, button: str = "left") -> None:
    """Click at (x, y). button: 'left', 'right', or 'double'."""
    if button == "right":
        down_type = Quartz.kCGEventRightMouseDown
        up_type = Quartz.kCGEventRightMouseUp
        mouse_button = Quartz.kCGMouseButtonRight
    else:
        down_type = Quartz.kCGEventLeftMouseDown
        up_type = Quartz.kCGEventLeftMouseUp
        mouse_button = Quartz.kCGMouseButtonLeft

    move(x, y)
    time.sleep(0.05)

    down = Quartz.CGEventCreateMouseEvent(None, down_type, (x, y), mouse_button)
    up = Quartz.CGEventCreateMouseEvent(None, up_type, (x, y), mouse_button)

    if button == "double":
        Quartz.CGEventSetIntegerValueField(
            down, Quartz.kCGMouseEventClickState, 2
        )
        Quartz.CGEventSetIntegerValueField(
            up, Quartz.kCGMouseEventClickState, 2
        )
        # First click
        single_down = Quartz.CGEventCreateMouseEvent(
            None, down_type, (x, y), mouse_button
        )
        single_up = Quartz.CGEventCreateMouseEvent(
            None, up_type, (x, y), mouse_button
        )
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, single_down)
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, single_up)
        time.sleep(0.05)

    Quartz.CGEventPost(Quartz.kCGHIDEventTap, down)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, up)


def scroll(x: int, y: int, delta_y: int) -> None:
    """Scroll at (x, y). Positive delta_y = scroll up, negative = scroll down."""
    move(x, y)
    time.sleep(0.05)
    event = Quartz.CGEventCreateScrollWheelEvent(
        None, Quartz.kCGScrollEventUnitLine, 1, delta_y
    )
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, event)


def drag(from_x: int, from_y: int, to_x: int, to_y: int) -> None:
    """Drag from (from_x, from_y) to (to_x, to_y)."""
    move(from_x, from_y)
    time.sleep(0.05)

    down = Quartz.CGEventCreateMouseEvent(
        None, Quartz.kCGEventLeftMouseDown, (from_x, from_y),
        Quartz.kCGMouseButtonLeft,
    )
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, down)
    time.sleep(0.1)

    # Smooth drag in steps
    steps = 10
    for i in range(1, steps + 1):
        ix = from_x + (to_x - from_x) * i // steps
        iy = from_y + (to_y - from_y) * i // steps
        drag_event = Quartz.CGEventCreateMouseEvent(
            None, Quartz.kCGEventLeftMouseDragged, (ix, iy),
            Quartz.kCGMouseButtonLeft,
        )
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, drag_event)
        time.sleep(0.02)

    up = Quartz.CGEventCreateMouseEvent(
        None, Quartz.kCGEventLeftMouseUp, (to_x, to_y),
        Quartz.kCGMouseButtonLeft,
    )
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, up)
