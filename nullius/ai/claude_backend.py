"""Claude API backend implementation."""

from __future__ import annotations

import json
import os

import anthropic

from .base import AIBackend, Action


class ClaudeBackend(AIBackend):
    """AI backend using Anthropic Claude API."""

    def __init__(self, model: str = "claude-sonnet-4-20250514"):
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY environment variable is required. "
                "Set it with: export ANTHROPIC_API_KEY=your_key"
            )
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    def decide(
        self,
        task: str,
        ui_tree_text: str | None,
        screenshot_b64: str | None,
        history: list[Action],
    ) -> Action:
        messages_content: list[dict] = []

        # Add text content
        user_text = self._build_user_message(task, ui_tree_text, screenshot_b64, history)
        messages_content.append({"type": "text", "text": user_text})

        # Add screenshot if available
        if screenshot_b64:
            messages_content.append({
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/jpeg",
                    "data": screenshot_b64,
                },
            })

        response = self.client.messages.create(
            model=self.model,
            max_tokens=512,
            system=self._build_system_prompt(),
            messages=[{"role": "user", "content": messages_content}],
        )

        return self.parse_response(response.content[0].text)
