"""Abstract AI backend interface."""

from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class Action:
    """An action decided by the AI to perform on the computer."""

    type: str  # "click_element", "click", "type", "key", "hotkey", "open_app", "scroll", "wait", "done"
    element: str | None = None  # Element label/title for click_element
    x: int | None = None
    y: int | None = None
    text: str | None = None
    reason: str = ""

    def __str__(self) -> str:
        parts = [f"[{self.type}]"]
        if self.element:
            parts.append(f'element="{self.element}"')
        if self.x is not None and self.y is not None:
            parts.append(f"at ({self.x}, {self.y})")
        if self.text:
            parts.append(f'"{self.text}"')
        if self.reason:
            parts.append(f"- {self.reason}")
        return " ".join(parts)


class AIBackend(ABC):
    """Abstract base class for AI backends."""

    @abstractmethod
    def decide(
        self,
        task: str,
        ui_tree_text: str | None,
        screenshot_b64: str | None,
        history: list[Action],
    ) -> Action:
        """Decide the next action based on current perception.

        Args:
            task: The user's natural language task description.
            ui_tree_text: Text representation of the UI element tree.
            screenshot_b64: Base64-encoded screenshot (JPEG).
            history: List of previously executed actions.

        Returns:
            The next Action to execute.
        """
        ...

    def _build_system_prompt(self) -> str:
        return (
            "You are a macOS automation agent. You can see the user's screen "
            "through UI element trees and screenshots. Your job is to complete "
            "the user's task by deciding what action to take next.\n\n"
            "CRITICAL RULES:\n"
            "1. If you need to interact with an app that is NOT currently shown in the UI tree, "
            "you MUST use open_app FIRST to open/activate it.\n"
            "2. Always prefer click_element over click. The 'element' value must EXACTLY match "
            "the label= value shown in the UI tree. Do NOT guess button names from screenshots.\n"
            "3. Only use click (coordinates) as a last resort when the element has no label.\n\n"
            "Available actions:\n"
            '- open_app: Open/activate app. ALWAYS do this first if target app is not in UI tree. '
            'Return {"type":"open_app","text":"AppName","reason":"..."}\n'
            '- click_element: Click a UI element by its exact label from the UI tree. PREFERRED. '
            'Return {"type":"click_element","element":"exact label from UI tree","reason":"..."}\n'
            '- click: Click at coordinates. LAST RESORT only. '
            'Return {"type":"click","x":N,"y":N,"reason":"..."}\n'
            '- type: Type text. Return {"type":"type","text":"...","reason":"..."}\n'
            '- key: Press a key. Return {"type":"key","text":"key_name","reason":"..."}\n'
            '- hotkey: Press shortcut. Return {"type":"hotkey","text":"cmd+c","reason":"..."}\n'
            '- scroll: Scroll. Return {"type":"scroll","x":N,"y":N,"text":"up|down","reason":"..."}\n'
            '- wait: Wait for UI to update. Return {"type":"wait","reason":"..."}\n'
            '- done: Task completed. Return {"type":"done","reason":"..."}\n\n'
            "Respond with ONLY a valid JSON object, no other text. "
            "Make sure all strings are properly quoted and escaped."
        )

    def _build_user_message(
        self,
        task: str,
        ui_tree_text: str | None,
        screenshot_b64: str | None,
        history: list[Action],
    ) -> str:
        parts = [f"Task: {task}"]

        if history:
            history_text = "\n".join(f"  {i+1}. {a}" for i, a in enumerate(history))
            parts.append(f"Previous actions:\n{history_text}")

        if ui_tree_text:
            parts.append(f"Current UI elements:\n{ui_tree_text}")

        if not ui_tree_text and not screenshot_b64:
            parts.append("(No UI data available - you may need to open_app first)")

        parts.append("What is the next action?")
        return "\n\n".join(parts)

    def parse_response(self, text: str) -> Action:
        """Parse the AI response text into an Action. Robust JSON extraction."""
        original = text
        text = text.strip()

        # Remove markdown code fences
        if text.startswith("```"):
            text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()

        # Try direct parse first
        try:
            data = json.loads(text)
            return self._action_from_dict(data)
        except json.JSONDecodeError:
            pass

        # Try to find JSON object in the text
        json_match = re.search(r'\{[^{}]*\}', text, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group())
                return self._action_from_dict(data)
            except json.JSONDecodeError:
                pass

        # Try fixing common issues: truncated strings, smart quotes
        fixed = text.replace("\u201c", '"').replace("\u201d", '"')
        fixed = fixed.replace("\u2018", "'").replace("\u2019", "'")
        # Try to fix truncated JSON by closing it
        if "{" in fixed and "}" not in fixed:
            fixed = fixed + '"}'
        json_match = re.search(r'\{[^{}]*\}', fixed, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group())
                return self._action_from_dict(data)
            except json.JSONDecodeError:
                pass

        raise ValueError(f"Could not parse AI response as JSON: {original[:200]}")

    def _action_from_dict(self, data: dict) -> Action:
        return Action(
            type=data.get("type", "done"),
            element=data.get("element"),
            x=data.get("x"),
            y=data.get("y"),
            text=data.get("text"),
            reason=data.get("reason", ""),
        )
