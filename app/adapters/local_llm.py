"""Small OpenAI-compatible client for local model servers."""

from __future__ import annotations

import json
import socket
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.moderation import LLMUnavailable


class ChatCompletionsClient(Protocol):
    def complete(self, payload: dict[str, Any], timeout: float) -> dict[str, Any]:
        """POST one chat-completions request and return its JSON response."""


class LocalChatCompletionsClient:
    def __init__(self, url: str) -> None:
        self.url = url

    def complete(self, payload: dict[str, Any], timeout: float) -> dict[str, Any]:
        request = Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=timeout) as response:
                body = response.read()
        except (HTTPError, URLError, TimeoutError, socket.timeout, OSError) as error:
            raise LLMUnavailable("Local LLM request failed.") from error
        try:
            decoded = json.loads(body)
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValueError("Local LLM returned invalid JSON.") from error
        if not isinstance(decoded, dict):
            raise ValueError("Local LLM response must be a JSON object.")
        return decoded
