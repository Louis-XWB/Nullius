"""Google Gemini API backend implementation."""

from __future__ import annotations

import json
import os

from google import genai
from google.genai import types

from .base import AIBackend, Action


class GeminiBackend(AIBackend):
    """AI backend using Google Gemini API."""

    def __init__(self, model: str = "gemini-2.5-flash"):
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY environment variable is required. "
                "Set it with: export GEMINI_API_KEY=your_key"
            )
        self.client = genai.Client(api_key=api_key)
        self.model = model

    def decide(
        self,
        task: str,
        ui_tree_text: str | None,
        screenshot_b64: str | None,
        history: list[Action],
    ) -> Action:
        contents: list = []

        # Add text content
        user_text = self._build_user_message(task, ui_tree_text, screenshot_b64, history)
        contents.append(types.Part.from_text(text=user_text))

        # Add screenshot if available
        if screenshot_b64:
            import base64
            image_bytes = base64.b64decode(screenshot_b64)
            contents.append(types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg"))

        response = self.client.models.generate_content(
            model=self.model,
            contents=[types.Content(role="user", parts=contents)],
            config=types.GenerateContentConfig(
                system_instruction=self._build_system_prompt(),
                max_output_tokens=512,
            ),
        )

        return self.parse_response(response.text)
