"""Use the configured filter for writes and both filters for comparisons."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from app.moderation import FilterUnavailable, SpamFilter, SpamVerdict

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class FilterMeasurement:
    verdict: SpamVerdict | None
    latency_ms: float


def _safe_check(spam_filter: SpamFilter, text: str) -> SpamVerdict | None:
    try:
        return spam_filter.check(text)
    except (FilterUnavailable, OSError, TimeoutError, RuntimeError, ValueError) as error:
        logger.warning("Spam filter failed: %s", error)
        return None
    except Exception:
        logger.exception("Spam filter failed unexpectedly.")
        return None


def check_one(spam_filter: SpamFilter | None, text: str) -> SpamVerdict | None:
    return None if spam_filter is None else _safe_check(spam_filter, text)


def measure_check(spam_filter: SpamFilter, text: str) -> FilterMeasurement:
    started = time.perf_counter()
    verdict = _safe_check(spam_filter, text)
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    return FilterMeasurement(verdict=verdict, latency_ms=elapsed_ms)


def status_from_verdict(verdict: SpamVerdict | None) -> str:
    if verdict is None:
        return "unchecked"
    return "spam" if verdict.is_spam else "ok"
