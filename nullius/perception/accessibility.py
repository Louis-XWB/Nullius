"""macOS Accessibility API for reading UI element trees."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field

import ApplicationServices as AppSvcs
import Quartz


@dataclass
class UIElement:
    """Represents a single UI element from the Accessibility tree."""

    role: str
    title: str = ""
    value: str = ""
    description: str = ""
    position: tuple[int, int] = (0, 0)
    size: tuple[int, int] = (0, 0)
    enabled: bool = True
    focused: bool = False
    children: list[UIElement] = field(default_factory=list)

    @property
    def center(self) -> tuple[int, int]:
        """Get the center point of this element."""
        return (
            self.position[0] + self.size[0] // 2,
            self.position[1] + self.size[1] // 2,
        )

    @property
    def label(self) -> str:
        """Best available human-readable label."""
        return self.title or self.description or self.value or self.role

    def to_dict(self) -> dict:
        """Convert to dictionary for AI consumption."""
        result: dict = {"role": self.role}
        if self.title:
            result["title"] = self.title
        if self.value:
            result["value"] = str(self.value)[:200]
        if self.description:
            result["description"] = self.description
        result["position"] = list(self.position)
        result["size"] = list(self.size)
        if self.children:
            result["children"] = [c.to_dict() for c in self.children]
        return result

    def to_text(self, indent: int = 0) -> str:
        """Convert to indented text representation for AI consumption.

        The label shown is what you should pass to click_element.
        """
        prefix = "  " * indent
        parts = [self.role]
        # Show the best label prominently — this is what click_element uses
        best_label = self.title or self.description
        if best_label:
            parts.append(f'label="{best_label}"')
        if self.value:
            val = str(self.value)[:100]
            parts.append(f"value={val}")
        parts.append(f"@({self.position[0]},{self.position[1]})")
        parts.append(f"[{self.size[0]}x{self.size[1]}]")

        line = f"{prefix}{' '.join(parts)}"
        lines = [line]
        for child in self.children:
            lines.append(child.to_text(indent + 1))
        return "\n".join(lines)


def _get_attr(element, attr: str):
    """Safely get an accessibility attribute value."""
    err, value = AppSvcs.AXUIElementCopyAttributeValue(element, attr, None)
    if err == 0 and value is not None:
        return value
    return None


def _get_str_attr(element, attr: str) -> str:
    """Get a string accessibility attribute."""
    value = _get_attr(element, attr)
    if value is not None:
        return str(value)
    return ""


def _get_position(element) -> tuple[int, int]:
    """Get element position as (x, y)."""
    value = _get_attr(element, AppSvcs.kAXPositionAttribute)
    if value is not None:
        try:
            ok, result = AppSvcs.AXValueGetValue(value, AppSvcs.kAXValueCGPointType, None)
            if ok and result:
                return (int(result.x), int(result.y))
        except Exception:
            pass
    return (0, 0)


def _get_size(element) -> tuple[int, int]:
    """Get element size as (width, height)."""
    value = _get_attr(element, AppSvcs.kAXSizeAttribute)
    if value is not None:
        try:
            ok, result = AppSvcs.AXValueGetValue(value, AppSvcs.kAXValueCGSizeType, None)
            if ok and result:
                return (int(result.width), int(result.height))
        except Exception:
            pass
    return (0, 0)


def read_element(ax_element, max_depth: int = 5, current_depth: int = 0) -> UIElement | None:
    """Read a single AX element and its children recursively."""
    if current_depth > max_depth:
        return None

    role = _get_str_attr(ax_element, AppSvcs.kAXRoleAttribute)
    if not role:
        return None

    element = UIElement(
        role=role,
        title=_get_str_attr(ax_element, AppSvcs.kAXTitleAttribute),
        value=_get_str_attr(ax_element, AppSvcs.kAXValueAttribute),
        description=_get_str_attr(ax_element, AppSvcs.kAXDescriptionAttribute),
        position=_get_position(ax_element),
        size=_get_size(ax_element),
    )

    # Read children (note: pyobjc returns NSArray, not Python list)
    children = _get_attr(ax_element, AppSvcs.kAXChildrenAttribute)
    if children and hasattr(children, '__len__') and len(children) > 0:
        for child in children:
            child_elem = read_element(child, max_depth, current_depth + 1)
            if child_elem:
                element.children.append(child_elem)

    return element


def get_frontmost_app_element():
    """Get the AX element of the frontmost application."""
    system_wide = AppSvcs.AXUIElementCreateSystemWide()
    app = _get_attr(system_wide, AppSvcs.kAXFocusedApplicationAttribute)
    return app


def get_app_element_by_name(app_name: str):
    """Get the AX element of an application by its name, using PID.

    This works even when the app is not frontmost.
    """
    try:
        result = subprocess.run(
            ["pgrep", "-x", app_name],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode != 0 or not result.stdout.strip():
            return None
        pid = int(result.stdout.strip().split("\n")[0])
        return AppSvcs.AXUIElementCreateApplication(pid)
    except Exception:
        return None


def get_ui_tree(max_depth: int = 5, app_name: str | None = None) -> UIElement | None:
    """Get the UI element tree of an application.

    Args:
        max_depth: Maximum depth to traverse.
        app_name: If provided, get tree for this app by PID (works even if not frontmost).
                  If None, uses the frontmost application.

    Returns the root UIElement with children, or None if unable to read.
    """
    if app_name:
        app = get_app_element_by_name(app_name)
    else:
        app = get_frontmost_app_element()
    if app is None:
        return None
    return read_element(app, max_depth)


def find_elements_by_role(root: UIElement, role: str) -> list[UIElement]:
    """Find all elements with a specific role in the tree."""
    results = []
    if root.role == role:
        results.append(root)
    for child in root.children:
        results.extend(find_elements_by_role(child, role))
    return results


def find_element_by_title(root: UIElement, title: str) -> UIElement | None:
    """Find an element by its title (case-insensitive partial match)."""
    title_lower = title.lower()
    if title_lower in root.title.lower():
        return root
    for child in root.children:
        found = find_element_by_title(child, title)
        if found:
            return found
    return None


def check_accessibility_permission() -> bool:
    """Check if the app has accessibility permission."""
    return AppSvcs.AXIsProcessTrusted()
