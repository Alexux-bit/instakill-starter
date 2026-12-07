"""Environment-backed local model configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from math import isfinite
from typing import Literal, cast

SpamFilterName = Literal["classifier", "llm", "off"]


@dataclass(frozen=True)
class Settings:
    llm_url: str
    llm_model: str
    llm_timeout_seconds: float
    spam_filter: SpamFilterName

    @classmethod
    def from_env(cls) -> Settings:
        timeout_raw = os.getenv("LLM_TIMEOUT_SECONDS", "30")
        try:
            timeout = float(timeout_raw)
        except ValueError as error:
            raise ValueError("LLM_TIMEOUT_SECONDS must be a positive number.") from error
        if not isfinite(timeout) or timeout <= 0:
            raise ValueError("LLM_TIMEOUT_SECONDS must be a positive number.")

        spam_filter = os.getenv("SPAM_FILTER", "classifier").strip().lower()
        if spam_filter not in {"classifier", "llm", "off"}:
            raise ValueError("SPAM_FILTER must be classifier, llm, or off.")
        llm_url = os.getenv(
            "LLM_URL", "http://localhost:1234/v1/chat/completions"
        ).strip()
        llm_model = os.getenv("LLM_MODEL", "google/gemma-4-e2b").strip()
        if not llm_url:
            raise ValueError("LLM_URL must not be empty.")
        if not llm_model:
            raise ValueError("LLM_MODEL must not be empty.")
        return cls(
            llm_url=llm_url,
            llm_model=llm_model,
            llm_timeout_seconds=timeout,
            spam_filter=cast(SpamFilterName, spam_filter),
        )
