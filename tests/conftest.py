import json

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.moderation import SpamVerdict
from scripts.seed_db import seed


class FakeSpamFilter:
    def __init__(self, verdict: SpamVerdict | None = None):
        self.verdict = verdict or SpamVerdict(is_spam=False)
        self.calls = []

    def check(self, text):
        self.calls.append(text)
        return self.verdict


class FakeLLMClient:
    def __init__(self):
        self.calls = []

    def complete(self, payload, timeout):
        self.calls.append((payload, timeout))
        if payload.get("tools"):
            return {
                "choices": [
                    {
                        "message": {
                            "tool_calls": [
                                {
                                    "function": {
                                        "name": "propose_rewrite",
                                        "arguments": json.dumps(
                                            {
                                                "rewritten_text": "The original, but funnier.",
                                                "style": "pun",
                                            }
                                        ),
                                    }
                                }
                            ]
                        }
                    }
                ]
            }
        return {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "is_spam": False,
                                "category": "none",
                                "reason": "No spam indicators.",
                            }
                        )
                    }
                }
            ]
        }


class FakeEncoder:
    """Deterministic bag-of-tokens encoder so tests never load MiniLM."""

    dim = 32

    def encode(self, texts):
        matrix = np.zeros((len(texts), self.dim), dtype=np.float64)
        for row, text in enumerate(texts):
            for token in text.lower().split():
                matrix[row, sum(ord(ch) for ch in token) % self.dim] += 1.0
        return matrix


@pytest.fixture
def client(tmp_path, monkeypatch) -> TestClient:
    monkeypatch.setenv("INSTAKILL_DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("SPAM_FILTER", "classifier")
    monkeypatch.setenv("LLM_URL", "http://localhost:11434/v1/chat/completions")
    monkeypatch.setenv("LLM_MODEL", "llama3.2:latest")
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "30")
    seed()
    application = create_app(
        encoder=FakeEncoder(),
        classifier_filter=FakeSpamFilter(),
        llm_client=FakeLLMClient(),
    )
    with TestClient(application) as test_client:
        yield test_client
