"""HTTP endpoint for non-persistent funny rewrite suggestions."""

from fastapi import APIRouter, HTTPException, Request

from app.moderation import InvalidLLMResponse, LLMUnavailable
from app.services.funnyfy import FunnyfyRequest, FunnyfyResponse

router = APIRouter(tags=["funnyfy"])


@router.post("/funnyfy", response_model=FunnyfyResponse)
def funnyfy(payload: FunnyfyRequest, request: Request) -> FunnyfyResponse:
    try:
        return request.app.state.funnyfy_service.rewrite(payload.text)
    except LLMUnavailable:
        raise HTTPException(
            status_code=503,
            detail="The local language model is unavailable.",
        ) from None
    except InvalidLLMResponse:
        raise HTTPException(
            status_code=502,
            detail="The local language model did not return a valid rewrite.",
        ) from None
