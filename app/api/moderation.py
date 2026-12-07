"""HTTP endpoint for comparing both spam filters without saving a verdict."""

from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field

from app.moderation import SpamVerdict
from app.services.moderation import measure_check

router = APIRouter(prefix="/moderation", tags=["moderation"])


class ModerationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=5000)


class VerdictResponse(BaseModel):
    is_spam: bool
    category: Literal["none", "scam", "promotion", "engagement_bait"] | None = None
    reason: str | None = None
    probability: float | None = None


class FilterCheckResponse(BaseModel):
    verdict: VerdictResponse | None
    latency_ms: float


class ModerationResponse(BaseModel):
    classifier: FilterCheckResponse
    llm: FilterCheckResponse


def _response(verdict: SpamVerdict | None, latency_ms: float) -> FilterCheckResponse:
    return FilterCheckResponse(
        verdict=None
        if verdict is None
        else VerdictResponse(
            is_spam=verdict.is_spam,
            category=verdict.category,
            reason=verdict.reason,
            probability=verdict.probability,
        ),
        latency_ms=latency_ms,
    )


@router.post("/check", response_model=ModerationResponse)
def check_moderation(
    payload: ModerationRequest,
    request: Request,
) -> ModerationResponse:
    classifier = measure_check(request.app.state.classifier_filter, payload.text)
    llm = measure_check(request.app.state.llm_spam_filter, payload.text)
    return ModerationResponse(
        classifier=_response(classifier.verdict, classifier.latency_ms),
        llm=_response(llm.verdict, llm.latency_ms),
    )
