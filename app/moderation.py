"""Shared verdict and filter contracts for spam moderation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class SpamVerdict:
    is_spam: bool
    category: str | None = None
    reason: str | None = None
    probability: float | None = None


class SpamFilter(Protocol):
    def check(self, text: str) -> SpamVerdict | None:
        """Return a verdict, or None when this filter cannot produce one."""


class FilterUnavailable(RuntimeError):
    """Raised when a configured spam filter cannot run."""


class LLMUnavailable(RuntimeError):
    """The local LLM endpoint could not be reached or timed out."""


class InvalidLLMResponse(RuntimeError):
    """The local LLM did not produce the requested valid structured response."""
