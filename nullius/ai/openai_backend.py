"""OpenAI API backend implementation."""

from __future__ import annotations

import json
import os

import openai

from .base import AIBackend, Action


class OpenAIBackend(AIBackend):
    """AI backend using OpenAI API."""

    def __init__(self, model: str = "gpt-4o"):
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY environment variable is required. "
                "Set it with: export OPENAI_API_KEY=your_key"
            )
        self.client = openai.OpenAI(api_key=api_key)
        self.model = model

    def decide(
        self,
        task: str,
        ui_tree_text: str | None,
        screenshot_b64: str | None,
        history: list[Action],
    ) -> Action:
        user_content: list[dict] = []

        # Add text content
        user_text = self._build_user_message(task, ui_tree_text, screenshot_b64, history)
        user_content.append({"type": "text", "text": user_text})

        # Add screenshot if available
        if screenshot_b64:
            user_content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{screenshot_b64}",
                    "detail": "low",
                },
            })

        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=512,
            messages=[
                {"role": "system", "content": self._build_system_prompt()},
                {"role": "user", "content": user_content},
            ],
        )

        return self.parse_response(response.choices[0].message.content)
